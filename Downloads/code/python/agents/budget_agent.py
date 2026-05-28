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

import json

from loguru import logger

from models.schemas import BudgetBreakdown, PlanningState, TravelPlanState
from prompts import (
    BUDGET_ADJUSTMENT_SYSTEM_PROMPT,
    BUDGET_ADJUSTMENT_USER_PROMPT,
)

from .base_agent import BaseAgent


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
        if not within_budget:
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
            logger.info(f"[{self.name}] 预算通过! 总费用 ¥{total:.0f}, 剩余 ¥{remaining:.0f}")
        elif state.adjustment_round < state.max_adjustments:
            state.state = PlanningState.ADJUSTING
            state.adjustment_round += 1
            self._apply_adjustments(state)
            logger.warning(
                f"[{self.name}] 超预算 ¥{over_amount:.0f}, "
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
        num_activities = len(state.activity_result.day_plans[0].activities) * len(state.activity_result.day_plans) if state.activity_result else 0
        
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
    def _apply_adjustments(state: TravelPlanState) -> None:
        """根据当前调整轮次，渐进式降低花费。"""
        round_num = state.adjustment_round
        over = state.budget_breakdown.over_budget_amount if state.budget_breakdown else 0

        if round_num == 1 and state.activity_result:
            cut_ratio = min(0.4, over / max(state.activity_result.total_activity_cost, 1))
            for day in state.activity_result.day_plans:
                for act in day.activities:
                    act.price *= (1 - cut_ratio)
                day.day_cost *= (1 - cut_ratio)
            state.activity_result.total_activity_cost *= (1 - cut_ratio)

        elif round_num == 2 and state.hotel_result and state.hotel_result.recommended:
            cut_ratio = min(0.35, over / max(state.hotel_result.total_hotel_cost, 1))
            state.hotel_result.recommended.price_per_night *= (1 - cut_ratio)
            state.hotel_result.total_hotel_cost *= (1 - cut_ratio)

        elif round_num >= 3 and state.flight_result:
            cut_ratio = min(0.25, over / max(state.flight_result.total_flight_cost, 1))
            if state.flight_result.recommended_outbound:
                state.flight_result.recommended_outbound.price *= (1 - cut_ratio)
            if state.flight_result.recommended_return:
                state.flight_result.recommended_return.price *= (1 - cut_ratio)
            state.flight_result.total_flight_cost *= (1 - cut_ratio)
