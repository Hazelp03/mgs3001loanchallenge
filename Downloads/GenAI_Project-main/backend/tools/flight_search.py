"""
航班搜索工具 —— 模拟 Amadeus GDS API。

在生产环境中，这里会对接 Amadeus API / 携程API 等真实数据源。
Mock 模式下返回随机但合理的航班数据，保证系统可以零成本运行演示。
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from models.schemas import Flight

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "mock_flights.json"


AIRLINES = {
    "european": [
        ("Air France", "AF"), ("British Airways", "BA"), ("Lufthansa", "LH"),
        ("KLM", "KL"), ("Swiss", "LX"), ("Finnair", "AY"),
    ],
    "chinese": [
        ("Air China", "CA"), ("China Eastern", "MU"), ("China Southern", "CZ"),
        ("Hainan Airlines", "HU"), ("Shenzhen Airlines", "ZH"),
    ],
    "connecting": [
        ("Emirates", "EK"), ("Qatar Airways", "QR"), ("Singapore Airlines", "SQ"),
        ("Cathay Pacific", "CX"), ("Turkish Airlines", "TK"),
    ],
}

# European cities → Chinese cities (hours)
ROUTE_DURATIONS = {
    ("London", "Shanghai"): (11.0, 12.5),
    ("London", "Chengdu"): (11.5, 13.0),
    ("London", "Shenzhen"): (11.5, 13.0),
    ("London", "Guilin"): (12.0, 14.0),
    ("Paris", "Shanghai"): (11.0, 12.5),
    ("Paris", "Chengdu"): (11.5, 13.0),
    ("Paris", "Shenzhen"): (11.5, 13.0),
    ("Paris", "Guilin"): (12.0, 14.0),
    ("Amsterdam", "Shanghai"): (10.5, 12.0),
    ("Amsterdam", "Chengdu"): (11.0, 12.5),
    ("Amsterdam", "Shenzhen"): (11.0, 12.5),
    ("Amsterdam", "Guilin"): (11.5, 13.5),
    ("Frankfurt", "Shanghai"): (10.5, 12.0),
    ("Frankfurt", "Chengdu"): (11.0, 12.5),
    ("Frankfurt", "Shenzhen"): (11.0, 12.5),
    ("Frankfurt", "Guilin"): (11.5, 13.5),
    ("Munich", "Shanghai"): (10.5, 12.0),
    ("Munich", "Chengdu"): (11.0, 12.5),
    ("Munich", "Shenzhen"): (11.0, 12.5),
    ("Munich", "Guilin"): (11.5, 13.5),
    ("Stuttgart", "Shanghai"): (11.0, 12.5),
    ("Stuttgart", "Chengdu"): (11.5, 13.0),
    ("Stuttgart", "Shenzhen"): (11.5, 13.0),
    ("Stuttgart", "Guilin"): (12.0, 14.0),
    ("Rome", "Shanghai"): (11.0, 12.5),
    ("Rome", "Chengdu"): (11.5, 13.0),
    ("Rome", "Shenzhen"): (11.5, 13.0),
    ("Rome", "Guilin"): (12.0, 14.0),
    ("Madrid", "Shanghai"): (12.0, 14.0),
    ("Madrid", "Chengdu"): (12.5, 14.5),
    ("Madrid", "Shenzhen"): (12.5, 14.5),
    ("Madrid", "Guilin"): (13.0, 15.0),
    ("Zurich", "Shanghai"): (10.5, 12.0),
    ("Zurich", "Chengdu"): (11.0, 12.5),
    ("Zurich", "Shenzhen"): (11.0, 12.5),
    ("Zurich", "Guilin"): (11.5, 13.5),
}

CHINESE_CITIES = {"Shanghai", "Chengdu", "Guilin", "Shenzhen"}
EUROPEAN_CITIES = {"London", "Paris", "Amsterdam", "Frankfurt", "Munich", "Stuttgart", "Rome", "Madrid", "Zurich"}


def _load_mock_flights() -> list[dict[str, Any]]:
    if not DATA_FILE.exists():
        return []
    with DATA_FILE.open(encoding="utf-8") as file:
        return json.load(file)


def _to_flight(row: dict[str, Any]) -> Flight:
    return Flight(
        airline=row["airline"],
        flight_no=row["flight_no"],
        departure_city=row["departure_city"],
        arrival_city=row["arrival_city"],
        departure_time=row["departure_time"],
        arrival_time=row["arrival_time"],
        price=float(row["price"]),
        duration_hours=float(row["duration_hours"]),
        stops=int(row.get("stops", 0)),
        cabin_class=row.get("cabin_class", "economy"),
    )


def score_flight(flight: Flight, budget_share: float | None = None) -> float:
    price_score = max(0.0, 1 - flight.price / 1800)
    duration_score = max(0.0, 1 - flight.duration_hours / 24)
    stop_score = max(0.0, 1 - flight.stops / 3)
    budget_score = 1.0
    if budget_share is not None:
        budget_score = 1.0 if flight.price <= budget_share else max(0.0, budget_share / flight.price)
    return price_score * 45 + duration_score * 30 + stop_score * 15 + budget_score * 10


def rank_flights(flights: list[Flight], budget_share: float | None = None) -> list[Flight]:
    return sorted(
        flights,
        key=lambda flight: (
            score_flight(flight, budget_share),
            -flight.price,
        ),
        reverse=True,
    )


def search_flights(
    departure_city: str,
    arrival_city: str,
    date: str,
    cabin_class: str = "economy",
    count: int = 6,
    max_budget: float | None = None,
) -> list[Flight]:
    """搜索航班（Mock 实现）。"""
    rows = [
        row
        for row in _load_mock_flights()
        if row["departure_city"] == departure_city
        and row["arrival_city"] == arrival_city
        and row["departure_date"] == date
        and row.get("cabin_class", "economy") == cabin_class
        and (max_budget is None or float(row["price"]) <= max_budget)
    ]
    if rows:
        return rank_flights([_to_flight(row) for row in rows], max_budget)[:count]

    key = (departure_city, arrival_city)
    rev_key = (arrival_city, departure_city)
    dur_range = ROUTE_DURATIONS.get(key) or ROUTE_DURATIONS.get(rev_key)

    # 知识库没有该航线，尝试联网搜索
    if dur_range is None:
        try:
            from .web_search import search_flight_duration
            min_h, max_h = search_flight_duration(departure_city, arrival_city)
            dur_range = (min_h, max_h)
            from loguru import logger
            logger.info(f"[FlightSearch] 联网搜索飞行时间: {departure_city}->{arrival_city} = {min_h}-{max_h}h")
        except Exception:
            dur_range = (3.0, 8.0)

    dep_is_european = departure_city in EUROPEAN_CITIES
    arr_is_european = arrival_city in EUROPEAN_CITIES
    if dep_is_european or arr_is_european:
        airline_pool = AIRLINES["european"] + AIRLINES["connecting"] + AIRLINES["chinese"]
    else:
        airline_pool = AIRLINES["chinese"]

    cabin_multiplier = {"economy": 1.0, "business": 2.5, "first": 5.0}
    multiplier = cabin_multiplier.get(cabin_class, 1.0)

    results: list[Flight] = []
    for i in range(count):
        airline_name, airline_code = airline_pool[i % len(airline_pool)]
        duration = round(random.uniform(*dur_range), 1)
        stops = random.choices([0, 1, 2], weights=[60, 30, 10])[0]
        if dep_is_european or arr_is_european:
            base_price = 280 + duration * random.randint(18, 34) + stops * (-55)
            min_price = 320
        else:
            base_price = 80 + duration * random.randint(8, 20) + stops * (-20)
            min_price = 60
        price = max(min_price, round(base_price * multiplier))

        dep_hour = random.randint(6, 20)
        arr_offset = timedelta(hours=duration)
        dep_time = f"{date}T{dep_hour:02d}:{random.choice(['00', '30'])}:00"

        results.append(Flight(
            airline=airline_name,
            flight_no=f"{airline_code}{random.randint(100, 9999)}",
            departure_city=departure_city,
            arrival_city=arrival_city,
            departure_time=dep_time,
            arrival_time=f"(+{duration}h)",
            price=float(price),
            duration_hours=duration,
            stops=stops,
            cabin_class=cabin_class,
        ))

    if max_budget is not None:
        results = [flight for flight in results if flight.price <= max_budget]
    return rank_flights(results, max_budget)[:count]
