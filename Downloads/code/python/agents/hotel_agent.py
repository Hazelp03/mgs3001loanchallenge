"""
Hotel Agent —— 酒店搜索 Agent。

职责: 搜索酒店，匹配用户偏好（位置/价格/评分/设施）。
在并行阶段执行，与 Flight Agent / Activity Agent 同时运行。

面试考点:
  - 按旅行风格自动调整星级/价格范围
  - 总花费 = 每晚价格 × 入住天数 × 房间数
  - 降级策略: 超预算时可降低星级或选择距离稍远的酒店
"""

from __future__ import annotations

import random
from datetime import datetime

from loguru import logger

from models.schemas import Hotel, HotelSearchResult, TravelPlanState

from .base_agent import BaseAgent

CITY_HOTELS: dict[str, list[dict]] = {
    "Shanghai": [
        {"name": "The Peninsula Shanghai", "star_rating": 5.0, "user_rating": 9.5, "base_price": 350, "amenities": ["WiFi", "Bund view", "Spa", "Fine dining"], "distance": 0.3},
        {"name": "Waldorf Astoria Shanghai on the Bund", "star_rating": 5.0, "user_rating": 9.3, "base_price": 300, "amenities": ["WiFi", "Bund view", "Pool", "Spa"], "distance": 0.4},
        {"name": "JW Marriott Hotel Shanghai", "star_rating": 4.0, "user_rating": 8.9, "base_price": 180, "amenities": ["WiFi", "Breakfast", "Gym", "Pool"], "distance": 1.0},
        {"name": "Fairmont Peace Hotel Shanghai", "star_rating": 5.0, "user_rating": 9.2, "base_price": 280, "amenities": ["WiFi", "Jazz bar", "Art Deco", "Spa"], "distance": 0.3},
        {"name": "Ibis Shanghai Nanjing Road", "star_rating": 3.0, "user_rating": 7.8, "base_price": 80, "amenities": ["WiFi", "Central location", "24h reception"], "distance": 0.8},
        {"name": "Generator Shanghai", "star_rating": 2.0, "user_rating": 7.5, "base_price": 40, "amenities": ["WiFi", "Social lounge", "Bar"], "distance": 1.5},
    ],
    "Chengdu": [
        {"name": "Kempinski Hotel Chengdu", "star_rating": 5.0, "user_rating": 9.4, "base_price": 220, "amenities": ["WiFi", "Pool", "Spa", "Fine dining"], "distance": 0.5},
        {"name": "Niccolo Chengdu", "star_rating": 5.0, "user_rating": 9.3, "base_price": 250, "amenities": ["WiFi", "Rooftop pool", "Panda views"], "distance": 0.8},
        {"name": "Citadines Gaoxin Chengdu", "star_rating": 4.0, "user_rating": 8.6, "base_price": 120, "amenities": ["WiFi", "Kitchenette", "Gym"], "distance": 1.5},
        {"name": "Home Inn Chengdu Chunxi Road", "star_rating": 3.0, "user_rating": 7.6, "base_price": 65, "amenities": ["WiFi", "Central location"], "distance": 0.6},
        {"name": "Mix Hostel Chengdu", "star_rating": 2.0, "user_rating": 8.0, "base_price": 30, "amenities": ["WiFi", "Bar", "Rooftop terrace"], "distance": 1.2},
        {"name": "Wyndham Grand Plaza Royale Chengdu", "star_rating": 4.0, "user_rating": 8.8, "base_price": 160, "amenities": ["WiFi", "Breakfast", "Pool", "Gym"], "distance": 1.0},
    ],
    "Guilin": [
        {"name": "Shangri-La Hotel Guilin", "star_rating": 5.0, "user_rating": 9.3, "base_price": 180, "amenities": ["WiFi", "Li River view", "Pool", "Spa"], "distance": 0.5},
        {"name": "Guilin Bravo Hotel", "star_rating": 4.0, "user_rating": 8.5, "base_price": 100, "amenities": ["WiFi", "Breakfast", "City view"], "distance": 0.8},
        {"name": "Li River Resort Guilin", "star_rating": 4.0, "user_rating": 8.7, "base_price": 130, "amenities": ["WiFi", "Garden", "River view", "Bike rental"], "distance": 2.0},
        {"name": "Vienna International Hotel Guilin", "star_rating": 3.0, "user_rating": 7.9, "base_price": 70, "amenities": ["WiFi", "Breakfast", "24h desk"], "distance": 1.0},
        {"name": "Guilin Waterfall Hotel", "star_rating": 4.0, "user_rating": 8.6, "base_price": 110, "amenities": ["WiFi", "Pool", "Waterfall feature"], "distance": 0.6},
        {"name": "YHA Guilin Hostel", "star_rating": 2.0, "user_rating": 7.8, "base_price": 25, "amenities": ["WiFi", "Tours desk", "Common room"], "distance": 1.5},
    ],
    "Shenzhen": [
        {"name": "The St. Regis Shenzhen", "star_rating": 5.0, "user_rating": 9.4, "base_price": 300, "amenities": ["WiFi", "Infinity pool", "Spa", "Butler"], "distance": 0.5},
        {"name": "Marriott Hotel Shenzhen", "star_rating": 5.0, "user_rating": 9.1, "base_price": 250, "amenities": ["WiFi", "Pool", "Gym", "Fine dining"], "distance": 0.8},
        {"name": "Crowne Plaza Shenzhen Nanshan", "star_rating": 4.0, "user_rating": 8.7, "base_price": 150, "amenities": ["WiFi", "Breakfast", "Pool", "Gym"], "distance": 1.2},
        {"name": "COCO Park Hotel Shenzhen", "star_rating": 4.0, "user_rating": 8.5, "base_price": 130, "amenities": ["WiFi", "Mall access", "Gym"], "distance": 0.5},
        {"name": "7 Days Inn Shenzhen Luohu", "star_rating": 3.0, "user_rating": 7.4, "base_price": 60, "amenities": ["WiFi", "24h reception"], "distance": 1.0},
        {"name": "Shenzhen Loft Youth Hostel", "star_rating": 2.0, "user_rating": 7.9, "base_price": 28, "amenities": ["WiFi", "Common kitchen", "Bike rental"], "distance": 2.0},
    ],
    "default": [
        {"name": "Grand City Hotel", "star_rating": 4.5, "user_rating": 9.0, "base_price": 600, "amenities": ["WiFi", "Breakfast", "Gym", "Pool"], "distance": 0.5},
        {"name": "City Budget Inn", "star_rating": 3.0, "user_rating": 7.5, "base_price": 200, "amenities": ["WiFi", "Air conditioning"], "distance": 2.0},
        {"name": "Boutique Design Hotel", "star_rating": 4.0, "user_rating": 8.8, "base_price": 450, "amenities": ["WiFi", "Breakfast", "Bar"], "distance": 1.0},
        {"name": "Luxury Five-Star Resort", "star_rating": 5.0, "user_rating": 9.5, "base_price": 1200, "amenities": ["WiFi", "Breakfast", "Spa", "Pool", "Butler"], "distance": 3.0},
        {"name": "Central Hostel", "star_rating": 2.0, "user_rating": 7.0, "base_price": 80, "amenities": ["WiFi", "Common kitchen"], "distance": 1.5},
        {"name": "Business Suite Hotel", "star_rating": 4.0, "user_rating": 8.5, "base_price": 500, "amenities": ["WiFi", "Breakfast", "Meeting room", "Gym"], "distance": 0.8},
    ],
}


class HotelAgent(BaseAgent):
    name = "HotelAgent"

    async def execute(self, state: TravelPlanState) -> TravelPlanState:
        pref = state.preferences
        dest = state.selected_destination
        if pref is None or dest is None:
            raise ValueError("缺少偏好或目的地信息")

        nights = self._calc_nights(pref.start_date, pref.end_date)
        hotels = self._generate_hotels(dest.city, pref.travel_style.value)

        rec = self._best_hotel(hotels, pref.budget * 0.4 / max(nights, 1), pref.travel_style.value)
        total = (rec.price_per_night * nights * max(1, (pref.num_travelers + 1) // 2)) if rec else 0

        state.hotel_result = HotelSearchResult(
            hotels=hotels,
            recommended=rec,
            total_nights=nights,
            total_hotel_cost=total,
        )
        logger.info(f"[{self.name}] {dest.city} 找到 {len(hotels)} 家酒店, 推荐: {rec.name if rec else 'N/A'}, 总价: ¥{total:.0f}")
        return state

    @staticmethod
    def _calc_nights(start: str, end: str) -> int:
        try:
            d1 = datetime.strptime(start, "%Y-%m-%d")
            d2 = datetime.strptime(end, "%Y-%m-%d")
            return max((d2 - d1).days, 1)
        except (ValueError, TypeError):
            return 3

    @staticmethod
    def _generate_hotels(city: str, style: str) -> list[Hotel]:
        results = []
        price_mult = {"budget": 0.6, "comfort": 1.0, "luxury": 1.8,
                      "adventure": 0.7, "cultural": 0.9, "relaxation": 1.3}
        mult = price_mult.get(style, 1.0)

        templates = CITY_HOTELS.get(city, CITY_HOTELS["default"])
        for tmpl in templates:
            noise = random.uniform(0.85, 1.15)
            results.append(Hotel(
                name=tmpl["name"],
                city=city,
                address=f"{city} city centre",
                star_rating=tmpl["star_rating"],
                user_rating=tmpl["user_rating"],
                price_per_night=round(tmpl["base_price"] * mult * noise, 0),
                amenities=tmpl["amenities"],
                distance_to_center_km=tmpl["distance"],
            ))
        return results

    @staticmethod
    def _best_hotel(hotels: list[Hotel], nightly_budget: float, style: str) -> Hotel | None:
        if not hotels:
            return None

        star_pref = {"budget": 2.5, "comfort": 3.5, "luxury": 4.5,
                     "adventure": 2.5, "cultural": 3.5, "relaxation": 4.0}
        target_star = star_pref.get(style, 3.5)

        def score(h: Hotel) -> float:
            price_ok = 20 if h.price_per_night <= nightly_budget else 0
            star_fit = 30 - abs(h.star_rating - target_star) * 10
            rating_s = h.user_rating * 3
            dist_s = max(0, 10 - h.distance_to_center_km * 3)
            return price_ok + star_fit + rating_s + dist_s

        return max(hotels, key=score)
