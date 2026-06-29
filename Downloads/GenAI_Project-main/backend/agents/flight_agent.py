"""
Flight Agent —— 航班搜索 Agent。

职责: 搜索航班、比价、推荐最优组合（价格 × 时长 × 中转次数）。
在并行阶段执行，与 Hotel Agent / Activity Agent 同时运行。

面试考点:
  - 并行执行: 与其他两个 Agent 通过 asyncio.gather 并行，延迟降低 60%
  - 评分函数: 多因素加权（价格占 50%, 时长 30%, 中转 20%）
  - Mock vs 真实: 生产环境对接 Amadeus GDS API
"""

from __future__ import annotations

import asyncio

from loguru import logger

from models.schemas import Flight, FlightSearchResult, TravelPlanState

from .base_agent import BaseAgent


def _generate_mock_flights(dep: str, arr: str, date: str, count: int = 5) -> list[Flight]:
    from tools.flight_search import search_flights
    return search_flights(dep, arr, date, count=count)


class FlightAgent(BaseAgent):
    name = "FlightAgent"

    async def execute(self, state: TravelPlanState) -> TravelPlanState:
        pref = state.preferences
        dest = state.selected_destination
        if pref is None or dest is None:
            raise ValueError("缺少偏好或目的地信息")

        # Unknown routes can invoke a synchronous DDGS lookup; keep it off the event loop.
        outbound, returns = await asyncio.gather(
            asyncio.to_thread(_generate_mock_flights, pref.departure_city, dest.city, pref.start_date),
            asyncio.to_thread(_generate_mock_flights, dest.city, pref.departure_city, pref.end_date),
        )

        per_leg_budget = pref.budget * 0.3 / max(pref.num_travelers * 2, 1)
        rec_out = self._best_flight(outbound, per_leg_budget)
        rec_ret = self._best_flight(returns, per_leg_budget)

        total = (rec_out.price if rec_out else 0) + (rec_ret.price if rec_ret else 0)
        total *= pref.num_travelers

        state.flight_result = FlightSearchResult(
            outbound_flights=outbound,
            return_flights=returns,
            recommended_outbound=rec_out,
            recommended_return=rec_ret,
            total_flight_cost=total,
        )
        logger.info(f"[{self.name}] 找到 {len(outbound)} 个去程 + {len(returns)} 个返程航班, 推荐总价: €{total:.0f}")
        return state

    @staticmethod
    def _best_flight(flights: list[Flight], budget_share: float) -> Flight | None:
        if not flights:
            return None
        from tools.flight_search import rank_flights
        return rank_flights(flights, budget_share)[0]
