"""
Budget Agent —— 预算校验 Agent（LLM增强版本）。

职责: 实时追踪总花费，确保不超预算，超预算时生成调整建议。
在 Pipeline 最后一个节点执行，决定是否触发调整循环。

LLM增强:
  - 使用LLM生成针对性的成本调整方案，而不是固定规则
  - LLM考虑旅行体验和成本之间的平衡
  - 支持Fallback到规则引擎
  - 完整的prompt工程和JSON解析示例
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, product
import json
from typing import Any

from loguru import logger

from models.schemas import BudgetBreakdown, PlanningState, TravelPlanState
from prompts import (
    BUDGET_ADJUSTMENT_SYSTEM_PROMPT,
    BUDGET_ADJUSTMENT_USER_PROMPT,
)

from .base_agent import BaseAgent


@dataclass(frozen=True)
class _AdjustmentOption:
    category: str
    saving: float
    summary: str
    payload: Any
    disruption: int


class BudgetAgent(BaseAgent):
    name = "BudgetAgent"

    async def execute(self, state: TravelPlanState) -> TravelPlanState:
        pref = state.preferences
        if pref is None:
            raise ValueError("缺少用户偏好")

        flight_cost = state.flight_result.total_flight_cost if state.flight_result else 0
        hotel_cost = state.hotel_result.total_hotel_cost if state.hotel_result else 0
        activity_cost = state.activity_result.total_activity_cost if state.activity_result else 0

        total = flight_cost + hotel_cost + activity_cost
        remaining = pref.budget - total
        within_budget = remaining >= 0
        over_amount = max(0, -remaining)

        suggestions: list[str] = []
        quantitative_plan = self._best_quantitative_plan(state, over_amount) if not within_budget else ()
        if quantitative_plan:
            suggestions = self._format_quantitative_suggestions(over_amount, quantitative_plan)
        elif not within_budget:
            # 尝试用LLM生成建议
            try:
                logger.info(f"[{self.name}] 调用LLM生成成本调整方案...")
                suggestions = await self._generate_llm_suggestions(
                    pref, flight_cost, hotel_cost, activity_cost, 
                    over_amount, state.adjustment_round, state
                )
            except Exception as e:
                logger.warning(f"[{self.name}] LLM调用失败，使用规则方案: {e}")
                # 回退到规则方案
                suggestions = self._generate_rule_suggestions(
                    over_amount, flight_cost, hotel_cost, activity_cost, state.adjustment_round,
                )

        breakdown = BudgetBreakdown(
            flight_cost=flight_cost,
            hotel_cost=hotel_cost,
            activity_cost=activity_cost,
            total_cost=total,
            budget=pref.budget,
            remaining=remaining,
            is_within_budget=within_budget,
            over_budget_amount=over_amount,
            suggestions=suggestions,
        )
        state.budget_breakdown = breakdown

        if within_budget:
            state.state = PlanningState.COMPLETED
            logger.info(f"[{self.name}] 预算通过! 总费用 €{total:.0f}, 剩余 €{remaining:.0f}")
        elif state.adjustment_round < state.max_adjustments:
            state.state = PlanningState.ADJUSTING
            state.adjustment_round += 1
            # Reuse the plan already computed above for the suggestions instead of
            # re-running the (exponential) combination search a second time.
            self._apply_adjustments(state, quantitative_plan)
            logger.warning(
                f"[{self.name}] 超预算 €{over_amount:.0f}, "
                f"进入第 {state.adjustment_round} 轮调整"
            )
        else:
            state.state = PlanningState.COMPLETED
            state.error_messages.append(
                f"After {state.max_adjustments} adjustment rounds, the plan is still €{over_amount:.0f} over budget. Showing the best available option."
            )
            logger.warning(f"[{self.name}] 达到最大调整次数, 返回当前方案")

        return state

    async def _generate_llm_suggestions(
        self, pref, flight_cost: float, hotel_cost: float, activity_cost: float,
        over_amount: float, round_num: int, state: TravelPlanState
    ) -> list[str]:
        """使用LLM生成成本调整建议"""
        dest = state.selected_destination
        hotel_name = state.hotel_result.recommended.name if state.hotel_result and state.hotel_result.recommended else "N/A"
        hotel_star = state.hotel_result.recommended.star_rating if state.hotel_result and state.hotel_result.recommended else 0
        hotel_price = state.hotel_result.recommended.price_per_night if state.hotel_result and state.hotel_result.recommended else 0
        nights = state.hotel_result.total_nights if state.hotel_result else 0
        num_activities = sum(
            len(day.activities) for day in state.activity_result.day_plans
        ) if state.activity_result else 0
        
        over_percentage = (over_amount / pref.budget * 100) if pref.budget > 0 else 0
        target_reduction = over_amount * (1.5 if round_num == 1 else 1.2)  # 需要多降一点以便下一轮调整空间
        
        user_prompt = BUDGET_ADJUSTMENT_USER_PROMPT.format(
            budget=pref.budget,
            total_cost=flight_cost + hotel_cost + activity_cost,
            over_amount=over_amount,
            over_percentage=over_percentage,
            adjustment_round=round_num,
            destination=dest.city if dest else "未知城市",
            nights=nights,
            num_travelers=pref.num_travelers,
            flight_cost=flight_cost,
            hotel_cost=hotel_cost,
            activity_cost=activity_cost,
            current_hotel_name=hotel_name,
            star_rating=hotel_star,
            hotel_price=hotel_price,
            num_activities=num_activities,
            target_reduction=target_reduction,
        )
        
        # 调用LLM
        llm_response = await self.call_llm(user_prompt, BUDGET_ADJUSTMENT_SYSTEM_PROMPT)
        
        # 解析LLM响应
        try:
            result = json.loads(llm_response)
            # 提取建议
            suggestions = []
            for adj in result.get("adjustments", []):
                suggestion = f"{adj.get('action', '')} — saves €{adj.get('cost_saved', 0):.0f}"
                suggestions.append(suggestion)
            
            if result.get("warning"):
                suggestions.append(f"⚠️ 提示: {result['warning']}")
            
            return suggestions if suggestions else self._generate_rule_suggestions(
                over_amount, flight_cost, hotel_cost, activity_cost, round_num
            )
        except json.JSONDecodeError:
            logger.warning("LLM响应不是有效JSON，降级到规则方案")
            return self._generate_rule_suggestions(over_amount, flight_cost, hotel_cost, activity_cost, round_num)

    @staticmethod
    def _generate_rule_suggestions(
        over: float, flight: float, hotel: float, activity: float, round_num: int,
    ) -> list[str]:
        """规则引擎生成建议（Fallback）"""
        suggestions = []
        if round_num == 0:
            suggestions.append(f"Reduce activity spend by ~€{min(over, activity * 0.3):.0f} — swap paid attractions for free alternatives")
            suggestions.append("Choose well-rated local restaurants over tourist-facing venues")
        elif round_num == 1:
            suggestions.append(f"Downgrade hotel tier — saves ~€{min(over, hotel * 0.3):.0f}")
            suggestions.append("Consider hotels slightly outside the city centre for better value")
        else:
            suggestions.append(f"Switch to a connecting flight — saves ~€{min(over, flight * 0.2):.0f}")
            suggestions.append("Consider flexible dates for cheaper fares")
            suggestions.append("Shorten the trip by one day")
        return suggestions

    @staticmethod
    def _apply_round_adjustments(state: TravelPlanState) -> None:
        """Select real cheaper options; never fabricate discounts by rewriting prices."""
        round_num = state.adjustment_round
        over = state.budget_breakdown.over_budget_amount if state.budget_breakdown else 0
        travelers = state.preferences.num_travelers if state.preferences else 1

        if round_num == 1 and state.activity_result:
            # Remove the priciest optional paid activities first. The price of every
            # retained activity remains the price returned by the search/planner.
            removable = sorted(
                (
                    (activity.price * travelers, day, activity)
                    for day in state.activity_result.day_plans
                    for activity in day.activities
                    if activity.price > 0 and activity.category != "transport"
                ),
                key=lambda item: item[0],
                reverse=True,
            )
            saved = 0.0
            for saving, day, activity in removable:
                if saved >= over:
                    break
                if len(day.activities) <= 1:
                    continue
                day.activities.remove(activity)
                saved += saving

            for day in state.activity_result.day_plans:
                day.day_cost = sum(activity.price for activity in day.activities) * travelers
            state.activity_result.total_activity_cost = sum(
                day.day_cost for day in state.activity_result.day_plans
            )

        elif round_num == 2 and state.hotel_result and state.hotel_result.recommended:
            nights = state.hotel_result.total_nights
            rooms = max(1, (travelers + 1) // 2)
            options = []
            for hotel in state.hotel_result.hotels:
                total = hotel.price_per_night * nights * rooms
                saving = state.hotel_result.total_hotel_cost - total
                if saving > 0:
                    options.append((saving, hotel, total))
            if options:
                adequate = [option for option in options if option[0] >= over]
                saving, selected, total = (
                    min(adequate, key=lambda option: option[0])
                    if adequate
                    else max(options, key=lambda option: option[0])
                )
                state.hotel_result.recommended = selected
                state.hotel_result.total_hotel_cost = total
                logger.info(
                    f"[{BudgetAgent.name}] 酒店改为真实候选 {selected.name}, 节省 €{saving:.0f}"
                )

        elif round_num >= 3 and state.flight_result:
            result = state.flight_result
            options = []
            for outbound in result.outbound_flights:
                for return_flight in result.return_flights:
                    total = (outbound.price + return_flight.price) * travelers
                    saving = result.total_flight_cost - total
                    if saving > 0:
                        options.append((saving, outbound, return_flight, total))
            if options:
                adequate = [option for option in options if option[0] >= over]
                saving, outbound, return_flight, total = (
                    min(adequate, key=lambda option: option[0])
                    if adequate
                    else max(options, key=lambda option: option[0])
                )
                result.recommended_outbound = outbound
                result.recommended_return = return_flight
                result.total_flight_cost = total
                logger.info(
                    f"[{BudgetAgent.name}] 航班改为真实候选 {outbound.flight_no}/{return_flight.flight_no}, "
                    f"节省 €{saving:.0f}"
                )

    @staticmethod
    def _format_quantitative_suggestions(
        target: float,
        plan: tuple[_AdjustmentOption, ...],
    ) -> list[str]:
        saved = sum(option.saving for option in plan)
        if saved >= target:
            lead = f"Target savings: EUR {target:.0f}; selected savings: EUR {saved:.0f}."
        else:
            lead = f"Target savings: EUR {target:.0f}; best available savings: EUR {saved:.0f}."
        return [lead] + [
            f"{option.summary} - saves EUR {option.saving:.0f}"
            for option in plan
        ]

    @staticmethod
    def _best_quantitative_plan(
        state: TravelPlanState,
        target: float,
    ) -> tuple[_AdjustmentOption, ...]:
        if target <= 0:
            return ()
        groups = [
            BudgetAgent._activity_adjustment_options(state),
            BudgetAgent._hotel_adjustment_options(state),
            BudgetAgent._flight_adjustment_options(state),
        ]
        if not any(groups):
            return ()

        best_enough: tuple[tuple[float, int, int], tuple[_AdjustmentOption, ...]] | None = None
        best_partial: tuple[tuple[float, int, int], tuple[_AdjustmentOption, ...]] | None = None

        for raw_combo in product(*([None, *group] for group in groups)):
            combo = tuple(option for option in raw_combo if option is not None)
            if not combo:
                continue
            saved = sum(option.saving for option in combo)
            disruption = sum(option.disruption for option in combo)
            action_count = len(combo)

            if saved >= target:
                score = (saved - target, disruption, action_count)
                if best_enough is None or score < best_enough[0]:
                    best_enough = (score, combo)
            else:
                score = (target - saved, disruption, action_count)
                if best_partial is None or score < best_partial[0]:
                    best_partial = (score, combo)

        return (best_enough or best_partial or ((), ()))[1]

    @staticmethod
    def _activity_adjustment_options(
        state: TravelPlanState,
    ) -> list[_AdjustmentOption]:
        if not state.activity_result:
            return []
        travelers = state.preferences.num_travelers if state.preferences else 1
        activity_candidates: dict[float, tuple[float, tuple[tuple[Any, Any], ...]]] = {
            0.0: (0.0, ()),
        }

        for day in state.activity_result.day_plans:
            removable = [
                (activity.price * travelers, activity)
                for activity in day.activities
                if activity.price > 0 and activity.category != "transport"
            ]
            day_candidates: list[tuple[float, tuple[tuple[Any, Any], ...]]] = [(0.0, ())]
            for size in range(1, len(removable) + 1):
                if len(day.activities) - size < 1:
                    break
                for combo in combinations(removable, size):
                    saved = sum(item[0] for item in combo)
                    removals = tuple((day, item[1]) for item in combo)
                    day_candidates.append((saved, removals))

            next_candidates: dict[float, tuple[float, tuple[tuple[Any, Any], ...]]] = {}
            for saved_a, removals_a in activity_candidates.values():
                for saved_b, removals_b in day_candidates:
                    saved = saved_a + saved_b
                    removals = removals_a + removals_b
                    key = round(saved, 2)
                    existing = next_candidates.get(key)
                    if existing is None or len(removals) < len(existing[1]):
                        next_candidates[key] = (saved, removals)

            if len(next_candidates) > 500:
                # Keep candidates spread across the whole saving range rather than
                # only those near the full target — otherwise a small activity cut
                # that should pair with hotel / flight savings gets pruned away.
                ordered = sorted(next_candidates.values(), key=lambda item: item[0])
                step = len(ordered) / 500
                sampled = [ordered[int(i * step)] for i in range(500)]
                next_candidates = {round(saved, 2): (saved, removals) for saved, removals in sampled}

            activity_candidates = next_candidates

        options: list[_AdjustmentOption] = []
        for saved, removals in activity_candidates.values():
            if saved <= 0:
                continue
            names = ", ".join(activity.name for _, activity in removals[:3])
            if len(removals) > 3:
                names += ", ..."
            options.append(_AdjustmentOption(
                category="activities",
                saving=saved,
                summary=f"Remove {len(removals)} optional paid activities ({names})",
                payload=removals,
                disruption=len(removals),
            ))

        # Return options spanning the full saving range (smallest → largest) so the
        # combination search can pick a small activity cut to pair with hotel /
        # flight savings, not just cuts that close the gap with activities alone.
        options.sort(key=lambda option: option.saving)
        if len(options) > 100:
            step = len(options) / 100
            options = [options[int(i * step)] for i in range(100)]
        return options

    @staticmethod
    def _hotel_adjustment_options(state: TravelPlanState) -> list[_AdjustmentOption]:
        if not state.hotel_result or not state.hotel_result.recommended:
            return []
        travelers = state.preferences.num_travelers if state.preferences else 1
        nights = state.hotel_result.total_nights
        rooms = max(1, (travelers + 1) // 2)
        current_total = state.hotel_result.total_hotel_cost

        options: list[_AdjustmentOption] = []
        for hotel in state.hotel_result.hotels:
            total = hotel.price_per_night * nights * rooms
            saving = current_total - total
            if saving <= 0:
                continue
            options.append(_AdjustmentOption(
                category="hotel",
                saving=saving,
                summary=f"Switch hotel to {hotel.name}",
                payload=(hotel, total),
                disruption=2,
            ))
        return sorted(options, key=lambda option: (option.saving, option.disruption))

    @staticmethod
    def _flight_adjustment_options(state: TravelPlanState) -> list[_AdjustmentOption]:
        if not state.flight_result:
            return []
        travelers = state.preferences.num_travelers if state.preferences else 1
        result = state.flight_result
        outbound_flights = result.outbound_flights or (
            [result.recommended_outbound] if result.recommended_outbound else []
        )
        return_flights = result.return_flights or (
            [result.recommended_return] if result.recommended_return else []
        )

        options: list[_AdjustmentOption] = []
        for outbound in outbound_flights:
            if outbound is None:
                continue
            for return_flight in return_flights:
                if return_flight is None:
                    continue
                total = (outbound.price + return_flight.price) * travelers
                saving = result.total_flight_cost - total
                if saving <= 0:
                    continue
                options.append(_AdjustmentOption(
                    category="flights",
                    saving=saving,
                    summary=f"Switch flights to {outbound.flight_no}/{return_flight.flight_no}",
                    payload=(outbound, return_flight, total),
                    disruption=3,
                ))
        return sorted(options, key=lambda option: (option.saving, option.disruption))

    @staticmethod
    def _apply_adjustments(
        state: TravelPlanState,
        plan: tuple[_AdjustmentOption, ...] | None = None,
    ) -> None:
        """Apply the least-over-saving real candidate plan across all budget levers.

        ``plan`` may be supplied by the caller (e.g. ``execute`` already computed it
        for the suggestions) to avoid re-running the combination search. When it is
        ``None`` the plan is computed here.
        """
        target = state.budget_breakdown.over_budget_amount if state.budget_breakdown else 0
        if plan is None:
            plan = BudgetAgent._best_quantitative_plan(state, target)
        if not plan:
            BudgetAgent._apply_round_adjustments(state)
            return

        for option in plan:
            if option.category == "activities":
                BudgetAgent._apply_activity_option(state, option)
            elif option.category == "hotel":
                BudgetAgent._apply_hotel_option(state, option)
            elif option.category == "flights":
                BudgetAgent._apply_flight_option(state, option)

        if state.budget_breakdown:
            state.budget_breakdown.suggestions = BudgetAgent._format_quantitative_suggestions(target, plan)

        logger.info(
            f"[{BudgetAgent.name}] Applied quantitative budget plan: "
            f"saved EUR {sum(option.saving for option in plan):.0f} "
            f"against target EUR {target:.0f}"
        )

    @staticmethod
    def _apply_activity_option(state: TravelPlanState, option: _AdjustmentOption) -> None:
        if not state.activity_result:
            return
        travelers = state.preferences.num_travelers if state.preferences else 1
        removals = option.payload
        for day, activity in removals:
            day.activities = [current for current in day.activities if current is not activity]
        for day in state.activity_result.day_plans:
            day.day_cost = sum(activity.price for activity in day.activities) * travelers
        state.activity_result.total_activity_cost = sum(
            day.day_cost for day in state.activity_result.day_plans
        )

    @staticmethod
    def _apply_hotel_option(state: TravelPlanState, option: _AdjustmentOption) -> None:
        if not state.hotel_result:
            return
        selected, total = option.payload
        state.hotel_result.recommended = selected
        state.hotel_result.total_hotel_cost = total

    @staticmethod
    def _apply_flight_option(state: TravelPlanState, option: _AdjustmentOption) -> None:
        if not state.flight_result:
            return
        outbound, return_flight, total = option.payload
        state.flight_result.recommended_outbound = outbound
        state.flight_result.recommended_return = return_flight
        state.flight_result.total_flight_cost = total
