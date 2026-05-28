"""
FastAPI 后端 —— 提供 REST API 接口。

端点:
  POST /api/plan    - 提交行程规划请求
  POST /api/chat    - 对话式行程规划
  GET  /api/health  - 健康检查
  GET  /            - 聊天前端页面
"""

from __future__ import annotations

from pathlib import Path

from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from config.settings import settings
from models.schemas import TravelPlanState, TravelStyle, UserPreferences
from orchestrator.pipeline import TravelPlanningPipeline

from .auth_router import router as auth_router
from .auth_router import _decode_token
from .chat_api import router as chat_router
from .storage import delete_plan, get_plan, list_plans, save_plan

app = FastAPI(
    title="多Agent智能旅游行程规划系统",
    description="6-Agent Pipeline + 并行搜索 + 预算循环",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(chat_router)

_UI_DIR = Path(__file__).resolve().parent.parent / "ui"


@app.get("/")
async def serve_chat_ui():
    """返回聊天前端页面。"""
    return FileResponse(_UI_DIR / "chat.html")


class PlanRequest(BaseModel):
    budget: float = Field(2000, gt=0, description="Total budget in EUR")
    departure_city: str = Field("London", description="Departure city")
    start_date: str = Field("2026-06-01", description="Arrival date YYYY-MM-DD")
    end_date: str = Field("2026-06-07", description="Departure date YYYY-MM-DD")
    travel_style: str = Field("comfort", description="comfort / budget / luxury / adventure / cultural / relaxation")
    num_travelers: int = Field(1, ge=1)
    interests: list[str] = Field(default_factory=list)
    notes: str = ""
    destination_city: str = Field("", description="One of: Shanghai, Chengdu, Guilin, Shenzhen")


class PlanSummary(BaseModel):
    destination: str = ""
    country: str = ""
    flight_cost: float = 0
    hotel_cost: float = 0
    activity_cost: float = 0
    total_cost: float = 0
    budget: float = 0
    within_budget: bool = True
    adjustment_rounds: int = 0
    hotel_name: str = ""
    days: int = 0
    highlights: list[str] = []
    warnings: list[str] = []


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "travel-planner", "agents": 6}


@app.post("/api/plan", response_model=PlanSummary)
async def create_plan(req: PlanRequest):
    try:
        prefs = UserPreferences(
            budget=req.budget,
            travel_style=TravelStyle(req.travel_style),
            departure_city=req.departure_city,
            start_date=req.start_date,
            end_date=req.end_date,
            num_travelers=req.num_travelers,
            interests=req.interests,
            notes=req.notes,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    pipeline = TravelPlanningPipeline()
    state: TravelPlanState = await pipeline.run(prefs)

    dest = state.selected_destination
    bb = state.budget_breakdown

    return PlanSummary(
        destination=dest.city if dest else "",
        country=dest.country if dest else "",
        flight_cost=bb.flight_cost if bb else 0,
        hotel_cost=bb.hotel_cost if bb else 0,
        activity_cost=bb.activity_cost if bb else 0,
        total_cost=bb.total_cost if bb else 0,
        budget=bb.budget if bb else req.budget,
        within_budget=bb.is_within_budget if bb else False,
        adjustment_rounds=state.adjustment_round,
        hotel_name=state.hotel_result.recommended.name if state.hotel_result and state.hotel_result.recommended else "",
        days=len(state.activity_result.day_plans) if state.activity_result else 0,
        highlights=dest.highlights if dest else [],
        warnings=state.error_messages,
    )


@app.post("/api/plan/full")
async def create_plan_full(req: PlanRequest):
    """返回完整的 TravelPlanState（用于调试和前端渲染）。"""
    try:
        prefs = UserPreferences(
            budget=req.budget,
            travel_style=TravelStyle(req.travel_style),
            departure_city=req.departure_city,
            start_date=req.start_date,
            end_date=req.end_date,
            num_travelers=req.num_travelers,
            interests=req.interests,
            notes=req.notes,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    pipeline = TravelPlanningPipeline()
    state = await pipeline.run(prefs)
    return state.model_dump()


# ──────────────────── GoChina-compatible endpoint ────────────────────


class GoChinaPlanRequest(BaseModel):
    city: str = Field("Shanghai", description="One of: Shanghai, Chengdu, Guilin, Shenzhen")
    startDate: str = Field("2026-06-10", description="Arrival date YYYY-MM-DD")
    endDate: str = Field("2026-06-17", description="Departure date YYYY-MM-DD")
    budget: str = Field("mid", description="low / mid / high")
    pace: str = Field("moderate", description="slow / moderate / fast")
    interests: list[str] = Field(default_factory=list)
    departureCity: str = Field("London")
    notes: str = ""


class GoChinaItem(BaseModel):
    id: str
    timeBlock: str
    title: str
    type: str  # poi / meal / transport / free
    note: str
    duration: float = 1.5
    transitMinutes: Optional[int] = None
    transitMode: Optional[str] = None
    chineseName: Optional[str] = None
    pinyin: Optional[str] = None
    chineseAddress: Optional[str] = None


class GoChinaDay(BaseModel):
    id: str
    dayNumber: int
    dateLabel: str
    items: list[GoChinaItem]


class GoChinaPlanResponse(BaseModel):
    days: list[GoChinaDay]
    destination: str = ""
    country: str = ""
    flightInfo: dict = Field(default_factory=dict)
    hotelInfo: dict = Field(default_factory=dict)
    budgetSummary: dict = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


def _time_slot_to_block(time_slot: str) -> str:
    return {"morning": "09:00", "afternoon": "14:00", "evening": "19:00"}.get(time_slot, "09:00")


def _start_time(act) -> str:
    """Return start time from stored time_block if available, else fall back to slot default."""
    if act.time_block:
        return act.time_block.split("-")[0].strip()
    return _time_slot_to_block(act.time_slot)


def _category_to_type(category: str) -> str:
    return {"food": "meal", "transport": "transport"}.get(category, "poi")


def _day_label(day_number: int, total_days: int, date: str) -> str:
    if day_number == 1:
        return f"Arrival Day — {date}"
    if day_number == total_days:
        return f"Departure Day — {date}"
    return f"Day {day_number} — {date}"


@app.post("/api/planner/generate", response_model=GoChinaPlanResponse)
async def gochina_generate(req: GoChinaPlanRequest):
    """GoChina-compatible endpoint — accepts TripPreference format, returns ItineraryDay[]."""
    budget_map = {"low": 800.0, "mid": 2000.0, "high": 4500.0}
    style_map = {"slow": "relaxation", "moderate": "comfort", "fast": "adventure"}

    budget_eur = budget_map.get(req.budget, 2000.0)
    style = style_map.get(req.pace, "comfort")

    try:
        prefs = UserPreferences(
            budget=budget_eur,
            travel_style=TravelStyle(style),
            departure_city=req.departureCity,
            start_date=req.startDate,
            end_date=req.endDate,
            num_travelers=1,
            interests=req.interests,
            notes=req.notes,
            destination_city=req.city,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    pipeline = TravelPlanningPipeline()
    state: TravelPlanState = await pipeline.run(prefs)

    days: list[GoChinaDay] = []
    if state.activity_result:
        total = len(state.activity_result.day_plans)
        for i, dp in enumerate(state.activity_result.day_plans, start=1):
            items: list[GoChinaItem] = [
                GoChinaItem(
                    id=f"day-{i}-item-{j}",
                    timeBlock=_start_time(act),
                    title=act.name,
                    type=_category_to_type(act.category),
                    note=act.description or "",
                    duration=act.duration_hours,
                    transitMinutes=act.transit_minutes,
                    transitMode=act.transit_mode,
                    chineseName=act.chinese_name,
                    pinyin=act.pinyin,
                    chineseAddress=act.chinese_address,
                )
                for j, act in enumerate(dp.activities)
            ]
            days.append(GoChinaDay(
                id=f"day-{i}",
                dayNumber=i,
                dateLabel=_day_label(i, total, dp.date),
                items=items,
            ))

    dest = state.selected_destination
    bb = state.budget_breakdown
    fr = state.flight_result
    hr = state.hotel_result

    flight_info: dict = {}
    if fr:
        if fr.recommended_outbound:
            o = fr.recommended_outbound
            flight_info["outbound"] = f"{o.airline} {o.flight_no} — {o.departure_city} → {o.arrival_city}"
        if fr.recommended_return:
            r = fr.recommended_return
            flight_info["return"] = f"{r.airline} {r.flight_no} — {r.departure_city} → {r.arrival_city}"
        flight_info["totalCost"] = fr.total_flight_cost

    hotel_info: dict = {}
    if hr and hr.recommended:
        h = hr.recommended
        hotel_info["name"] = h.name
        hotel_info["stars"] = h.star_rating
        hotel_info["pricePerNight"] = h.price_per_night
        hotel_info["totalNights"] = hr.total_nights
        hotel_info["totalCost"] = hr.total_hotel_cost

    budget_summary: dict = {}
    if bb:
        budget_summary = {
            "flights": bb.flight_cost,
            "hotel": bb.hotel_cost,
            "activities": bb.activity_cost,
            "total": bb.total_cost,
            "budget": bb.budget,
            "withinBudget": bb.is_within_budget,
            "remaining": bb.remaining,
        }

    return GoChinaPlanResponse(
        days=days,
        destination=dest.city if dest else req.city,
        country=dest.country if dest else "China",
        flightInfo=flight_info,
        hotelInfo=hotel_info,
        budgetSummary=budget_summary,
        warnings=state.error_messages,
    )


# ──────────────────── Saved Plans ────────────────────


class SavePlanRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    plan: dict


@app.post("/api/plans/save", status_code=201)
async def save_plan_endpoint(req: SavePlanRequest, authorization: Optional[str] = Header(default=None)):
    user_id: Optional[str] = None
    if authorization and authorization.startswith("Bearer "):
        payload = _decode_token(authorization[7:])
        if payload:
            user_id = payload.get("sub")
    destination = req.plan.get("destination", "")
    return save_plan(req.name, destination, req.plan, user_id)


@app.get("/api/plans/saved")
async def list_saved_plans(authorization: Optional[str] = Header(default=None)):
    user_id: Optional[str] = None
    if authorization and authorization.startswith("Bearer "):
        payload = _decode_token(authorization[7:])
        if payload:
            user_id = payload.get("sub")
    return list_plans(user_id)


@app.get("/api/plans/saved/{plan_id}")
async def get_saved_plan(plan_id: str):
    plan = get_plan(plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    return plan


@app.delete("/api/plans/saved/{plan_id}", status_code=204)
async def delete_saved_plan(plan_id: str):
    if not delete_plan(plan_id):
        raise HTTPException(status_code=404, detail="Plan not found")


def start():
    import uvicorn
    uvicorn.run(app, host=settings.API_HOST, port=settings.API_PORT)


if __name__ == "__main__":
    start()
