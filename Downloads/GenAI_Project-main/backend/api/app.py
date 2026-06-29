"""
FastAPI 后端 —— 提供 REST API 接口。

端点:
  POST /api/plan    - 提交行程规划请求
  POST /api/chat    - 对话式行程规划
  GET  /api/health  - 健康检查
  GET  /            - 聊天前端页面
"""

from __future__ import annotations

from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Header, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config.settings import settings
from models.schemas import TravelPlanState, TravelStyle, UserPreferences
from orchestrator.pipeline import TravelPlanningPipeline
from tools.flight_search import search_flights
from tools.hotel_search import search_hotels

from .auth_router import router as auth_router
from .auth_router import _user_from_header
from .chat_api import router as chat_router
from .rate_limit import rate_limit
from .storage import delete_plan, get_plan, list_plans, save_plan, save_uat_response, list_uat_responses, save_event, get_funnel_summary

app = FastAPI(
    title="多Agent智能旅游行程规划系统",
    description="6-Agent Pipeline + 并行搜索 + 预算循环",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth_router)
app.include_router(chat_router)

@app.get("/")
async def api_landing():
    """Return a deployment-safe API landing payload."""
    return {
        "status": "ok",
        "service": "travel-planner",
        "docs": "/docs",
        "health": "/api/health",
    }


class PlanRequest(BaseModel):
    budget: float = Field(settings.DEFAULT_BUDGET_EUR, gt=0, description="Total budget in EUR")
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


@app.get("/api/flights/search", dependencies=[Depends(rate_limit("flights_search", limit=60))])
async def search_flights_endpoint(
    departure_city: str = Query(..., description="Departure city, e.g. London"),
    arrival_city: str = Query(..., description="Arrival city, e.g. Shanghai"),
    date: str = Query(..., description="Departure date YYYY-MM-DD"),
    cabin_class: str = Query("economy", description="economy / business / first"),
    max_budget: Optional[float] = Query(default=None, gt=0),
    count: int = Query(default=6, ge=1, le=20),
):
    flights = search_flights(
        departure_city=departure_city,
        arrival_city=arrival_city,
        date=date,
        cabin_class=cabin_class,
        max_budget=max_budget,
        count=count,
    )
    return [flight.model_dump() for flight in flights]


@app.get("/api/hotels/search", dependencies=[Depends(rate_limit("hotels_search", limit=60))])
async def search_hotels_endpoint(
    city: str = Query(..., description="Destination city, e.g. Shanghai"),
    check_in: str = Query(..., description="Check-in date YYYY-MM-DD"),
    check_out: str = Query(..., description="Check-out date YYYY-MM-DD"),
    style: str = Query("comfort", description="comfort / budget / luxury / adventure / cultural / relaxation"),
    max_nightly_budget: Optional[float] = Query(default=None, gt=0),
    min_rating: Optional[float] = Query(default=None, ge=0, le=10),
    amenities: list[str] = Query(default=[]),
):
    hotels = search_hotels(
        city=city,
        check_in=check_in,
        check_out=check_out,
        style=style,
        max_nightly_budget=max_nightly_budget,
        min_rating=min_rating,
        amenities=amenities,
    )
    return [hotel.model_dump() for hotel in hotels]


@app.post(
    "/api/plan",
    response_model=PlanSummary,
    dependencies=[Depends(rate_limit("plan", limit=20))],
)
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


@app.post("/api/plan/full", dependencies=[Depends(rate_limit("plan_full", limit=20))])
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
    budget: float = Field(2500.0, gt=0, description="Total trip budget in EUR")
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
    fixed: Optional[bool] = None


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


@app.post(
    "/api/planner/generate",
    response_model=GoChinaPlanResponse,
    dependencies=[Depends(rate_limit("planner_generate", limit=12))],
)
async def gochina_generate(req: GoChinaPlanRequest):
    """GoChina-compatible endpoint — accepts TripPreference format, returns ItineraryDay[]."""
    style_map = {"slow": "relaxation", "moderate": "comfort", "fast": "adventure"}

    budget_eur = req.budget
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
                    fixed=act.fixed or None,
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
    user = _user_from_header(authorization)
    destination = req.plan.get("destination", "")
    return save_plan(req.name, destination, req.plan, user["id"])


@app.get("/api/plans/saved")
async def list_saved_plans(authorization: Optional[str] = Header(default=None)):
    user = _user_from_header(authorization)
    return list_plans(user["id"])


@app.get("/api/plans/saved/{plan_id}")
async def get_saved_plan(plan_id: str, authorization: Optional[str] = Header(default=None)):
    user = _user_from_header(authorization)
    plan = get_plan(plan_id, user["id"])
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    return plan


@app.delete("/api/plans/saved/{plan_id}", status_code=204)
async def delete_saved_plan(plan_id: str, authorization: Optional[str] = Header(default=None)):
    user = _user_from_header(authorization)
    if not delete_plan(plan_id, user["id"]):
        raise HTTPException(status_code=404, detail="Plan not found")


class AnalyticsEventRequest(BaseModel):
    event: str = Field(..., max_length=60)
    session_id: Optional[str] = Field(None, max_length=64)
    city: Optional[str] = Field(None, max_length=80)
    properties: dict = Field(default_factory=dict)


@app.post("/api/analytics", status_code=201)
async def track_event(req: AnalyticsEventRequest):
    ALLOWED_EVENTS = {
        "planner_view", "form_submit", "generation_success", "generation_error",
        "result_view", "card_assist_open", "view_route_click",
        "export_pdf", "save_plan_success", "time_on_page",
    }
    if req.event not in ALLOWED_EVENTS:
        raise HTTPException(status_code=400, detail="Unknown event.")
    save_event(req.event, req.session_id, req.city, req.properties)
    return {"ok": True}


@app.get("/api/analytics/summary")
async def analytics_summary(authorization: Optional[str] = Header(default=None)):
    _user_from_header(authorization)
    return get_funnel_summary()


class UATRequest(BaseModel):
    city: str = Field(..., max_length=80)
    trip_days: int = Field(..., ge=1, le=60)
    budget_eur: float = Field(..., gt=0)
    satisfaction: int = Field(..., ge=1, le=5)
    usability: str = Field(..., pattern="^(yes|maybe|no)$")
    ai_quality: int = Field(..., ge=1, le=5)


@app.post("/api/uat", status_code=201)
async def submit_uat(req: UATRequest):
    return save_uat_response(
        city=req.city,
        trip_days=req.trip_days,
        budget_eur=req.budget_eur,
        satisfaction=req.satisfaction,
        usability=req.usability,
        ai_quality=req.ai_quality,
    )


@app.get("/api/uat")
async def get_uat_responses(authorization: Optional[str] = Header(default=None)):
    _user_from_header(authorization)
    return list_uat_responses()


def start():
    import uvicorn
    uvicorn.run(app, host=settings.API_HOST, port=settings.API_PORT)


if __name__ == "__main__":
    start()
