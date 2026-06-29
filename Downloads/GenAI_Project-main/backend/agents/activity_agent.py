"""
Activity Agent —— 活动/景点推荐 Agent（LLM增强版本）。

职责: 推荐景点/餐厅/体验，生成每日行程安排。
在并行阶段执行，与 Flight Agent / Hotel Agent 同时运行。

LLM增强:
  - 使用LLM基于用户兴趣和风格规划每日行程
  - LLM优化时间分配和地理位置聚集性
  - LLM在活动选择中权衡预算和体验
  - Few-shot提示词确保行程的多样性和实用性
"""

from __future__ import annotations

import json
import re
import random
from datetime import datetime, timedelta

from loguru import logger

from models.schemas import Activity, ActivitySearchResult, DayPlan, TravelPlanState
from prompts import (
    ACTIVITY_PLANNING_SYSTEM_PROMPT,
    ACTIVITY_PLANNING_USER_PROMPT,
)

from .base_agent import BaseAgent


def _safe_float(value, default: float, *, minimum: float | None = None,
                maximum: float | None = None) -> float:
    """Coerce LLM-provided values to float, returning ``default`` on bad input.

    The LLM occasionally emits non-numeric values (e.g. "free", "2-3"); without
    this guard a single bad field raised and discarded the entire LLM itinerary.
    Results are clamped so bogus numbers cannot skew downstream budget math.
    """
    try:
        result = float(value)
    except (TypeError, ValueError):
        return default
    if result != result:  # NaN
        return default
    if minimum is not None:
        result = max(minimum, result)
    if maximum is not None:
        result = min(maximum, result)
    return result


def _safe_int(value, default=None):
    """Coerce LLM-provided values to int, returning ``default`` on bad input."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


MOCK_ACTIVITIES_DB: dict[str, list[dict]] = {
    "default": [
        {"name": "城市地标打卡", "category": "sightseeing", "duration_hours": 2.0, "price": 0, "rating": 8.5, "time_slot": "morning"},
        {"name": "当地市场探索", "category": "food", "duration_hours": 1.5, "price": 14, "rating": 8.0, "time_slot": "morning"},
        {"name": "博物馆参观", "category": "sightseeing", "duration_hours": 3.0, "price": 12, "rating": 8.8, "time_slot": "morning"},
        {"name": "特色午餐", "category": "food", "duration_hours": 1.5, "price": 20, "rating": 9.0, "time_slot": "afternoon"},
        {"name": "历史街区漫步", "category": "sightseeing", "duration_hours": 2.0, "price": 0, "rating": 7.5, "time_slot": "afternoon"},
        {"name": "手工艺体验", "category": "experience", "duration_hours": 2.0, "price": 28, "rating": 8.5, "time_slot": "afternoon"},
        {"name": "日落观景", "category": "sightseeing", "duration_hours": 1.0, "price": 7, "rating": 9.0, "time_slot": "evening"},
        {"name": "当地夜市美食", "category": "food", "duration_hours": 2.0, "price": 18, "rating": 8.5, "time_slot": "evening"},
        {"name": "文化演出", "category": "experience", "duration_hours": 2.0, "price": 40, "rating": 9.2, "time_slot": "evening"},
        {"name": "温泉/SPA体验", "category": "experience", "duration_hours": 2.0, "price": 50, "rating": 9.0, "time_slot": "afternoon"},
        {"name": "公园休闲", "category": "sightseeing", "duration_hours": 1.5, "price": 0, "rating": 7.0, "time_slot": "morning"},
        {"name": "购物街逛逛", "category": "experience", "duration_hours": 2.0, "price": 0, "rating": 7.5, "time_slot": "afternoon"},
    ],
}


class ActivityAgent(BaseAgent):
    name = "ActivityAgent"

    async def execute(self, state: TravelPlanState) -> TravelPlanState:
        pref = state.preferences
        dest = state.selected_destination
        if pref is None or dest is None:
            raise ValueError("缺少偏好或目的地信息")

        days = self._get_travel_days(pref.start_date, pref.end_date)
        daily_budget = (pref.budget * 0.25) / max(len(days), 1) / pref.num_travelers

        pool = self._get_activity_pool(dest.city)
        
        # 尝试使用LLM规划行程
        try:
            logger.info(f"[{self.name}] 调用LLM规划每日行程...")
            day_plans = await self._plan_days_with_llm(
                days, pool, daily_budget, pref, dest
            )
        except Exception as e:
            logger.warning(f"[{self.name}] LLM规划失败，使用规则引擎: {e}")
            # 回退到规则引擎
            day_plans = []
            for date_str in days:
                plan = self._plan_one_day_rule(date_str, pool, daily_budget, pref.interests)
                day_plans.append(plan)

        total_cost = 0.0
        for plan in day_plans:
            day_cost = sum(a.price for a in plan.activities) * pref.num_travelers
            plan.day_cost = day_cost
            total_cost += day_cost

        state.activity_result = ActivitySearchResult(
            day_plans=day_plans,
            total_activity_cost=total_cost,
        )
        logger.info(f"[{self.name}] 生成 {len(day_plans)} 天行程, 活动总费用: €{total_cost:.0f}")
        return state

    async def _plan_days_with_llm(self, days: list[str], pool: list[dict], 
                                  daily_budget: float, pref, dest) -> list[DayPlan]:
        """使用LLM规划每日行程"""
        user_prompt = ACTIVITY_PLANNING_USER_PROMPT.format(
            destination=dest.city,
            start_date=pref.start_date,
            end_date=pref.end_date,
            num_days=len(days),
            num_travelers=pref.num_travelers,
            interests=", ".join(pref.interests) if pref.interests else "无特殊要求",
            travel_style=pref.travel_style.value,
            daily_budget=daily_budget,
        )
        
        llm_response = await self.call_llm(user_prompt, ACTIVITY_PLANNING_SYSTEM_PROMPT)
        logger.debug(f"[{self.name}] LLM原始响应: {llm_response[:500]}")

        # 解析LLM响应
        result = self._parse_llm_itinerary(llm_response)
        logger.debug(f"[{self.name}] 解析结果keys: {list(result.keys())}")

        expected_keys = [f"day_{i + 1}" for i in range(len(days))]
        valid_days = [
            key for key in expected_keys
            if isinstance(result.get(key), dict)
            and isinstance(result[key].get("activities"), list)
            and result[key]["activities"]
        ]
        missing_days = [key for key in expected_keys if key not in valid_days]
        if missing_days:
            raise ValueError(
                "LLM response omitted usable activities for: " + ", ".join(missing_days)
            )

        # 将LLM结果转换为DayPlan对象
        day_plans = []
        for i, date_str in enumerate(days):
            day_key = f"day_{i+1}"
            day_data = result.get(day_key, {})
            plan = self._create_day_plan_from_llm(date_str, day_data, pool)
            if not plan.activities:
                raise ValueError(f"LLM response produced no valid activities for {day_key}")
            day_plans.append(plan)
        
        return day_plans

    @staticmethod
    def _format_activities(pool: list[dict]) -> str:
        """格式化活动库供LLM参考"""
        lines = []
        for act in pool:
            lines.append(
                f"- {act['name']} ({act['time_slot']}) | "
                f"类别: {act['category']} | 费用: €{act['price']} | "
                f"耗时: {act['duration_hours']}h | 评分: {act['rating']}"
            )
        return "\n".join(lines)

    @staticmethod
    def _parse_llm_itinerary(response: str) -> dict:
        """解析LLM返回的行程JSON"""
        try:
            result = json.loads(response)
            return result
        except json.JSONDecodeError:
            # 尝试提取JSON部分
            import re
            match = re.search(r'\{.*\}', response, re.DOTALL)
            if match:
                return json.loads(match.group())
            raise ValueError(f"无法解析行程规划: {response[:200]}")

    @staticmethod
    def _create_day_plan_from_llm(date: str, day_data: dict, pool: list[dict]) -> DayPlan:
        """根据LLM数据创建DayPlan对象，直接使用LLM返回内容"""
        activities: list[Activity] = []

        for act_data in day_data.get("activities", []):
            raw_name = act_data.get("name", "")
            if not raw_name:
                continue

            # strip parenthetical additions and conjunctions from the name
            name = ActivityAgent._clean_name(raw_name)

            # derive time_slot from the raw time string
            time_str = act_data.get("time", "")
            hour = 12
            try:
                hour = int(time_str.split(":")[0])
            except (ValueError, IndexError, AttributeError):
                pass
            if hour < 12:
                time_slot = "morning"
            elif hour < 18:
                time_slot = "afternoon"
            else:
                time_slot = "evening"

            transit = act_data.get("transit_from_previous")
            activities.append(Activity(
                name=name,
                category=act_data.get("category", "sightseeing"),
                location=act_data.get("location", ""),
                duration_hours=_safe_float(act_data.get("duration_hours", 2.0), 2.0, minimum=0.0, maximum=24.0),
                price=_safe_float(act_data.get("cost", act_data.get("price", 0)), 0.0, minimum=0.0, maximum=100_000.0),
                rating=_safe_float(act_data.get("rating", 8.0), 8.0, minimum=0.0, maximum=10.0),
                description=act_data.get("why", act_data.get("description", "")),
                time_slot=time_slot,
                time_block=time_str,  # store raw "HH:MM-HH:MM" for accurate display
                transit_minutes=_safe_int(transit["minutes"]) if isinstance(transit, dict) and "minutes" in transit else None,
                transit_mode=transit.get("mode") if isinstance(transit, dict) else None,
                chinese_name=act_data.get("chinese_name"),
                pinyin=act_data.get("pinyin"),
                chinese_address=act_data.get("chinese_address"),
            ))

        # fix any overlapping times before returning
        activities = ActivityAgent._fix_sequential_times(activities)
        return DayPlan(date=date, activities=activities)

    # ── post-processing helpers ───────────────────────────────────────────────

    @staticmethod
    def _clean_name(name: str) -> str:
        """Strip parenthetical additions and conjunctions from activity names.

        e.g. 'Yu Garden (Yuyuan) & City God Temple (Chenghuangmiao)' → 'Yu Garden'
        """
        # remove everything inside parentheses (including the parentheses)
        name = re.sub(r'\s*[\(（][^)）]*[\)）]', '', name)
        # remove ' & ...' or ' and ...' or ' + ...' after the first place name
        name = re.sub(r'\s+[&+/]\s+.*', '', name)
        name = re.sub(r'\s+and\s+.*', '', name, flags=re.IGNORECASE)
        return name.strip()

    @staticmethod
    def _parse_start_minutes(time_block: str) -> int | None:
        """Parse 'HH:MM-HH:MM' → start time in minutes, or None on failure."""
        try:
            start = time_block.split('-')[0].strip()
            h, m = map(int, start.split(':'))
            return h * 60 + m
        except Exception:
            return None

    @staticmethod
    def _fix_sequential_times(activities: list[Activity]) -> list[Activity]:
        """Ensure activities in a day don't overlap: each must start after the
        previous one ends (plus transit time).  Updates time_block and time_slot."""
        current_end: int | None = None

        for act in activities:
            start = ActivityAgent._parse_start_minutes(act.time_block)
            if start is None:
                # no valid time — skip but don't break the chain
                continue

            duration_min = max(int(act.duration_hours * 60), 30)
            transit_min  = act.transit_minutes or 15

            # push start forward if it overlaps
            if current_end is not None and start < current_end + transit_min:
                start = current_end + transit_min
                # round up to nearest 5 minutes for readability
                start = ((start + 4) // 5) * 5

            end = start + duration_min
            current_end = end

            # rewrite time_block
            def _fmt(m: int) -> str:
                return f"{m // 60:02d}:{m % 60:02d}"
            act.time_block = f"{_fmt(start)}-{_fmt(end)}"

            # update time_slot to match corrected start
            if start < 12 * 60:
                act.time_slot = "morning"
            elif start < 18 * 60:
                act.time_slot = "afternoon"
            else:
                act.time_slot = "evening"

        return activities

    @staticmethod
    def _get_travel_days(start: str, end: str) -> list[str]:
        try:
            d1 = datetime.strptime(start, "%Y-%m-%d")
            d2 = datetime.strptime(end, "%Y-%m-%d")
            days_count = max((d2 - d1).days, 1)
            return [(d1 + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(days_count)]
        except (ValueError, TypeError):
            return ["2026-01-01", "2026-01-02", "2026-01-03"]

    @staticmethod
    def _get_activity_pool(city: str) -> list[dict]:
        pool = MOCK_ACTIVITIES_DB.get(city, MOCK_ACTIVITIES_DB["default"])
        return [dict(a, location=city) for a in pool]

    @staticmethod
    def _plan_one_day_rule(date: str, pool: list[dict], daily_budget: float, interests: list[str]) -> DayPlan:
        """规则引擎规划一天（Fallback）"""
        slots = ["morning", "afternoon", "evening"]
        activities: list[Activity] = []

        for slot in slots:
            candidates = [a for a in pool if a["time_slot"] == slot]
            if not candidates:
                continue

            for c in candidates:
                # Require tags of length >= 2 to avoid single-char false
                # matches (e.g. interest "海" matching city name "上海").
                bonus = sum(
                    2 for tag in interests
                    if len(tag) >= 2 and (tag in c["name"] or tag in c["category"])
                )
                c["_score"] = c["rating"] + bonus + random.uniform(0, 1)

            candidates.sort(key=lambda x: x["_score"], reverse=True)
            best = candidates[0]
            activities.append(Activity(
                name=best["name"],
                category=best["category"],
                location=best.get("location", ""),
                duration_hours=best["duration_hours"],
                price=float(best["price"]),
                rating=best["rating"],
                description=f"{date} {slot} - {best['name']}",
                time_slot=slot,
            ))

        return DayPlan(date=date, activities=activities)
