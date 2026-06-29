"""
酒店搜索工具 —— 模拟 Booking.com / 携程酒店 API。

在生产环境中，这里会对接真实酒店预订 API。
Mock 模式下根据城市和旅行风格生成合理的酒店数据。
"""

from __future__ import annotations

import json
import random
from datetime import datetime
from pathlib import Path
from typing import Any

from models.schemas import Hotel

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "mock_hotels.json"


CITY_HOTEL_DATA: dict[str, list[dict]] = {
    # ── Four GoChina destinations (English) ──
    "Shanghai": [
        {"name": "The Peninsula Shanghai", "star": 5.0, "base_price": 350, "amenities": ["WiFi", "Bund view", "Spa", "Fine dining", "Butler service"]},
        {"name": "Waldorf Astoria Shanghai on the Bund", "star": 5.0, "base_price": 300, "amenities": ["WiFi", "Bund view", "Pool", "Spa"]},
        {"name": "JW Marriott Hotel Shanghai", "star": 4.0, "base_price": 180, "amenities": ["WiFi", "Breakfast", "Gym", "Pool"]},
        {"name": "Fairmont Peace Hotel", "star": 5.0, "base_price": 280, "amenities": ["WiFi", "Art Deco heritage", "Jazz bar", "Bund view"]},
        {"name": "Ibis Shanghai Nanjing Road", "star": 3.0, "base_price": 80, "amenities": ["WiFi", "Central location", "24h reception"]},
        {"name": "Generator Shanghai", "star": 2.0, "base_price": 40, "amenities": ["WiFi", "Social lounge", "Bar", "Luggage storage"]},
    ],
    "Chengdu": [
        {"name": "The Temple House", "star": 5.0, "base_price": 220, "amenities": ["WiFi", "Heritage courtyard", "Spa", "Pool", "Fine dining"]},
        {"name": "Waldorf Astoria Chengdu", "star": 5.0, "base_price": 200, "amenities": ["WiFi", "Spa", "Pool", "Gym", "Concierge"]},
        {"name": "Kempinski Hotel Chengdu", "star": 4.0, "base_price": 150, "amenities": ["WiFi", "Breakfast", "Pool", "Business centre"]},
        {"name": "Somerset Riverview Chengdu", "star": 3.0, "base_price": 90, "amenities": ["WiFi", "Kitchen", "Laundry", "River view"]},
        {"name": "Mix Hostel Chengdu", "star": 2.0, "base_price": 25, "amenities": ["WiFi", "Common kitchen", "Rooftop terrace", "Tours desk"]},
    ],
    "Guilin": [
        {"name": "Shangri-La Hotel Guilin", "star": 5.0, "base_price": 160, "amenities": ["WiFi", "Li River view", "Pool", "Spa", "Breakfast"]},
        {"name": "Guilin Bravo Hotel", "star": 4.0, "base_price": 100, "amenities": ["WiFi", "City centre", "Breakfast", "Tour bookings"]},
        {"name": "Yangshuo Mountain Retreat", "star": 4.0, "base_price": 130, "amenities": ["WiFi", "Karst view", "Outdoor pool", "Cycling"]},
        {"name": "Secret Garden Guesthouse Yangshuo", "star": 3.0, "base_price": 55, "amenities": ["WiFi", "Garden", "Breakfast", "Bike rental"]},
        {"name": "River View Hostel Guilin", "star": 2.0, "base_price": 28, "amenities": ["WiFi", "River view", "Common room", "Luggage storage"]},
    ],
    "Shenzhen": [
        {"name": "The Langham Shenzhen", "star": 5.0, "base_price": 260, "amenities": ["WiFi", "Pool", "Spa", "Fine dining", "Gym"]},
        {"name": "Four Seasons Hotel Shenzhen", "star": 5.0, "base_price": 280, "amenities": ["WiFi", "Sky pool", "Spa", "Butler service"]},
        {"name": "W Shenzhen", "star": 5.0, "base_price": 200, "amenities": ["WiFi", "WET pool", "FIT gym", "AWAY Spa", "Bar"]},
        {"name": "Marriott Hotel Shenzhen", "star": 4.0, "base_price": 160, "amenities": ["WiFi", "Pool", "Gym", "Breakfast", "Business centre"]},
        {"name": "Ibis Shenzhen Chegongmiao", "star": 3.0, "base_price": 60, "amenities": ["WiFi", "Metro access", "24h bar", "Luggage storage"]},
    ],
    # 日本
    "东京": [
        {"name": "东京帝国酒店", "star": 5.0, "base_price": 1500, "amenities": ["WiFi", "温泉", "米其林餐厅", "管家服务"]},
        {"name": "新宿华盛顿酒店", "star": 4.0, "base_price": 650, "amenities": ["WiFi", "早餐", "健身房"]},
        {"name": "涩谷精品酒店", "star": 4.5, "base_price": 900, "amenities": ["WiFi", "酒吧", "屋顶花园"]},
        {"name": "浅草背包客旅馆", "star": 2.5, "base_price": 180, "amenities": ["WiFi", "公共厨房", "洗衣房"]},
    ],
    "大阪": [
        {"name": "大阪丽思卡尔顿", "star": 5.0, "base_price": 1200, "amenities": ["WiFi", "SPA", "法式餐厅", "管家"]},
        {"name": "心斋桥格兰多酒店", "star": 4.0, "base_price": 550, "amenities": ["WiFi", "早餐", "洗衣服务"]},
        {"name": "道顿堀胶囊旅馆", "star": 2.0, "base_price": 130, "amenities": ["WiFi", "公共浴室", "桑拿"]},
    ],
    "京都": [
        {"name": "京都丽思卡尔顿", "star": 5.0, "base_price": 1600, "amenities": ["WiFi", "日式庭园", "怀石料理", "温泉"]},
        {"name": "京町家民宿", "star": 3.5, "base_price": 400, "amenities": ["WiFi", "和室", "自行车", "茶道体验"]},
        {"name": "京都站前酒店", "star": 3.0, "base_price": 300, "amenities": ["WiFi", "早餐", "交通便利"]},
    ],
    "北海道": [
        {"name": "札幌格兰大酒店", "star": 4.5, "base_price": 800, "amenities": ["WiFi", "温泉", "滑雪接送", "日式早餐"]},
        {"name": "登别温泉酒店", "star": 4.0, "base_price": 650, "amenities": ["WiFi", "露天温泉", "自助晚餐"]},
    ],
    # 韩国
    "首尔": [
        {"name": "首尔乐天酒店", "star": 5.0, "base_price": 1000, "amenities": ["WiFi", "免税店", "泳池", "韩式SPA"]},
        {"name": "明洞精品酒店", "star": 4.0, "base_price": 500, "amenities": ["WiFi", "早餐", "购物便利"]},
        {"name": "弘大青年旅舍", "star": 2.5, "base_price": 150, "amenities": ["WiFi", "公共厨房", "社交活动"]},
    ],
    "济州岛": [
        {"name": "济州新罗酒店", "star": 5.0, "base_price": 900, "amenities": ["WiFi", "海景", "泳池", "SPA"]},
        {"name": "西归浦民宿", "star": 3.0, "base_price": 200, "amenities": ["WiFi", "海景", "烧烤设施"]},
    ],
    # 台港
    "台北": [
        {"name": "台北君悦酒店", "star": 5.0, "base_price": 800, "amenities": ["WiFi", "泳池", "101景观", "SPA"]},
        {"name": "西门町旅店", "star": 3.0, "base_price": 250, "amenities": ["WiFi", "近夜市", "洗衣服务"]},
    ],
    "香港": [
        {"name": "香港半岛酒店", "star": 5.0, "base_price": 1800, "amenities": ["WiFi", "维港景观", "下午茶", "劳斯莱斯接送"]},
        {"name": "九龙香格里拉", "star": 5.0, "base_price": 1200, "amenities": ["WiFi", "海景", "米其林餐厅"]},
        {"name": "旺角经济酒店", "star": 3.0, "base_price": 350, "amenities": ["WiFi", "空调", "近地铁"]},
    ],
    # 东南亚
    "曼谷": [
        {"name": "曼谷文华东方酒店", "star": 5.0, "base_price": 800, "amenities": ["WiFi", "SPA", "泳池", "河景"]},
        {"name": "素坤逸万豪酒店", "star": 4.5, "base_price": 500, "amenities": ["WiFi", "泳池", "健身房", "早餐"]},
        {"name": "考山路精品旅舍", "star": 3.0, "base_price": 100, "amenities": ["WiFi", "酒吧", "公共区域"]},
        {"name": "暹罗经济酒店", "star": 3.0, "base_price": 150, "amenities": ["WiFi", "空调"]},
    ],
    "清迈": [
        {"name": "清迈四季酒店", "star": 5.0, "base_price": 900, "amenities": ["WiFi", "稻田景观", "SPA", "无边泳池"]},
        {"name": "古城精品民宿", "star": 3.5, "base_price": 200, "amenities": ["WiFi", "早餐", "自行车"]},
        {"name": "宁曼路旅舍", "star": 3.0, "base_price": 120, "amenities": ["WiFi", "咖啡厅", "艺术氛围"]},
    ],
    "普吉岛": [
        {"name": "普吉悦榕庄", "star": 5.0, "base_price": 1200, "amenities": ["WiFi", "私人泳池", "SPA", "海景别墅"]},
        {"name": "芭东海滩度假村", "star": 4.0, "base_price": 400, "amenities": ["WiFi", "泳池", "海滩通道"]},
        {"name": "普吉镇青年旅舍", "star": 2.5, "base_price": 100, "amenities": ["WiFi", "公共厨房", "旅游咨询"]},
    ],
    "新加坡": [
        {"name": "滨海湾金沙酒店", "star": 5.0, "base_price": 1600, "amenities": ["WiFi", "无边泳池", "赌场", "购物中心"]},
        {"name": "莱佛士酒店", "star": 5.0, "base_price": 1400, "amenities": ["WiFi", "新加坡司令", "英式管家"]},
        {"name": "牛车水胶囊旅馆", "star": 2.5, "base_price": 200, "amenities": ["WiFi", "近地铁", "美食街"]},
    ],
    "巴厘岛": [
        {"name": "巴厘阿雅娜度假村", "star": 5.0, "base_price": 1000, "amenities": ["WiFi", "悬崖泳池", "SPA", "岩石酒吧"]},
        {"name": "乌布稻田别墅", "star": 4.0, "base_price": 350, "amenities": ["WiFi", "私人泳池", "稻田景观", "瑜伽"]},
        {"name": "库塔冲浪旅舍", "star": 2.5, "base_price": 80, "amenities": ["WiFi", "冲浪课程", "酒吧"]},
    ],
    "吉隆坡": [
        {"name": "吉隆坡四季酒店", "star": 5.0, "base_price": 700, "amenities": ["WiFi", "双子塔景观", "泳池", "SPA"]},
        {"name": "武吉免登酒店", "star": 4.0, "base_price": 300, "amenities": ["WiFi", "购物便利", "早餐"]},
    ],
    "河内": [
        {"name": "河内索菲特传奇酒店", "star": 5.0, "base_price": 600, "amenities": ["WiFi", "法式风情", "泳池", "SPA"]},
        {"name": "三十六行街民宿", "star": 3.0, "base_price": 100, "amenities": ["WiFi", "早餐", "近还剑湖"]},
    ],
    "岘港": [
        {"name": "岘港洲际阳光半岛", "star": 5.0, "base_price": 1000, "amenities": ["WiFi", "私人海滩", "缆车", "SPA"]},
        {"name": "美溪海滩度假村", "star": 4.0, "base_price": 300, "amenities": ["WiFi", "海滩通道", "泳池"]},
        {"name": "会安古镇民宿", "star": 3.0, "base_price": 120, "amenities": ["WiFi", "自行车", "近古镇"]},
    ],
    # 南亚
    "马尔代夫": [
        {"name": "马尔代夫白马庄园", "star": 5.0, "base_price": 3000, "amenities": ["WiFi", "水上别墅", "私人管家", "潜水中心"]},
        {"name": "悦榕庄马尔代夫", "star": 5.0, "base_price": 1800, "amenities": ["WiFi", "水上SPA", "珊瑚礁浮潜"]},
    ],
    # 中东
    "迪拜": [
        {"name": "迪拜帆船酒店", "star": 7.0, "base_price": 3000, "amenities": ["WiFi", "海底餐厅", "直升机停机坪", "劳斯莱斯车队"]},
        {"name": "棕榈岛亚特兰蒂斯", "star": 5.0, "base_price": 1500, "amenities": ["WiFi", "水上乐园", "水族馆", "海豚湾"]},
        {"name": "德拉经济酒店", "star": 3.0, "base_price": 200, "amenities": ["WiFi", "近黄金市场"]},
    ],
    "伊斯坦布尔": [
        {"name": "伊斯坦布尔四季酒店", "star": 5.0, "base_price": 800, "amenities": ["WiFi", "博斯普鲁斯景观", "土耳其浴室"]},
        {"name": "苏丹艾哈迈德酒店", "star": 4.0, "base_price": 350, "amenities": ["WiFi", "近蓝色清真寺", "屋顶早餐"]},
        {"name": "加拉太塔旅舍", "star": 2.5, "base_price": 100, "amenities": ["WiFi", "公共厨房", "塔景"]},
    ],
    # 欧洲
    "巴黎": [
        {"name": "巴黎丽兹酒店", "star": 5.0, "base_price": 1800, "amenities": ["WiFi", "米其林餐厅", "SPA", "管家"]},
        {"name": "蒙马特精品酒店", "star": 4.0, "base_price": 700, "amenities": ["WiFi", "圣心堂景观", "早餐"]},
        {"name": "拉丁区旅舍", "star": 2.5, "base_price": 250, "amenities": ["WiFi", "近卢浮宫", "公共厨房"]},
    ],
    "伦敦": [
        {"name": "伦敦萨沃伊酒店", "star": 5.0, "base_price": 1600, "amenities": ["WiFi", "泰晤士河景观", "下午茶", "管家"]},
        {"name": "科文特花园酒店", "star": 4.0, "base_price": 650, "amenities": ["WiFi", "早餐", "近剧院"]},
        {"name": "国王十字青年旅舍", "star": 2.5, "base_price": 200, "amenities": ["WiFi", "公共厨房", "社交活动"]},
    ],
    "罗马": [
        {"name": "罗马华尔道夫酒店", "star": 5.0, "base_price": 1200, "amenities": ["WiFi", "罗马景观", "SPA", "无边泳池"]},
        {"name": "特莱维精品酒店", "star": 4.0, "base_price": 550, "amenities": ["WiFi", "近许愿池", "早餐"]},
        {"name": "特拉斯提弗列民宿", "star": 3.0, "base_price": 200, "amenities": ["WiFi", "自行车", "近美食区"]},
    ],
    "巴塞罗那": [
        {"name": "巴塞罗那W酒店", "star": 5.0, "base_price": 900, "amenities": ["WiFi", "地中海景观", "无边泳池", "海滩通道"]},
        {"name": "哥特区精品酒店", "star": 4.0, "base_price": 500, "amenities": ["WiFi", "屋顶酒吧", "近大教堂"]},
        {"name": "格拉西亚旅舍", "star": 2.5, "base_price": 150, "amenities": ["WiFi", "近奎尔公园", "公共厨房"]},
    ],
    "布拉格": [
        {"name": "布拉格四季酒店", "star": 5.0, "base_price": 600, "amenities": ["WiFi", "查理大桥景观", "SPA"]},
        {"name": "老城广场酒店", "star": 4.0, "base_price": 300, "amenities": ["WiFi", "天文钟景观", "早餐"]},
        {"name": "伏尔塔瓦河旅舍", "star": 2.5, "base_price": 100, "amenities": ["WiFi", "公共厨房", "自行车"]},
    ],
    "圣托里尼": [
        {"name": "圣托里尼悬崖酒店", "star": 5.0, "base_price": 1500, "amenities": ["WiFi", "火山口景观", "无边泳池", "洞穴套房"]},
        {"name": "伊亚日落酒店", "star": 4.5, "base_price": 800, "amenities": ["WiFi", "日落景观", "私人露台"]},
    ],
    "阿姆斯特丹": [
        {"name": "阿姆斯特丹华尔道夫", "star": 5.0, "base_price": 1000, "amenities": ["WiFi", "运河景观", "SPA", "米其林餐厅"]},
        {"name": "运河区精品酒店", "star": 4.0, "base_price": 500, "amenities": ["WiFi", "运河景观", "自行车租赁"]},
        {"name": "德瓦伦旅舍", "star": 2.5, "base_price": 150, "amenities": ["WiFi", "公共空间", "近红灯区"]},
    ],
    "维也纳": [
        {"name": "维也纳萨赫酒店", "star": 5.0, "base_price": 1000, "amenities": ["WiFi", "萨赫蛋糕", "近歌剧院", "SPA"]},
        {"name": "美泉宫附近酒店", "star": 4.0, "base_price": 400, "amenities": ["WiFi", "花园景观", "早餐"]},
    ],
    "苏黎世": [
        {"name": "苏黎世多尔德大酒店", "star": 5.0, "base_price": 1400, "amenities": ["WiFi", "湖景", "米其林餐厅", "SPA"]},
        {"name": "老城区酒店", "star": 4.0, "base_price": 600, "amenities": ["WiFi", "近班霍夫大街", "早餐"]},
    ],
    # 北美
    "纽约": [
        {"name": "纽约华尔道夫酒店", "star": 5.0, "base_price": 2000, "amenities": ["WiFi", "中央公园景观", "管家", "米其林"]},
        {"name": "曼哈顿精品酒店", "star": 4.0, "base_price": 800, "amenities": ["WiFi", "近时代广场", "健身房"]},
        {"name": "布鲁克林旅舍", "star": 2.5, "base_price": 300, "amenities": ["WiFi", "屋顶花园", "公共厨房"]},
    ],
    "洛杉矶": [
        {"name": "比弗利山庄酒店", "star": 5.0, "base_price": 1800, "amenities": ["WiFi", "泳池", "SPA", "明星出没"]},
        {"name": "圣莫尼卡海滨酒店", "star": 4.0, "base_price": 700, "amenities": ["WiFi", "海滩通道", "日落景观"]},
        {"name": "好莱坞青年旅舍", "star": 2.5, "base_price": 200, "amenities": ["WiFi", "近星光大道", "公共厨房"]},
    ],
    # 大洋洲
    "悉尼": [
        {"name": "悉尼柏悦酒店", "star": 5.0, "base_price": 1500, "amenities": ["WiFi", "歌剧院景观", "私人码头", "SPA"]},
        {"name": "达令港假日酒店", "star": 4.0, "base_price": 600, "amenities": ["WiFi", "海港景观", "泳池"]},
        {"name": "邦迪海滩背包客栈", "star": 2.5, "base_price": 150, "amenities": ["WiFi", "近海滩", "冲浪板租赁"]},
    ],
    "墨尔本": [
        {"name": "墨尔本皇冠酒店", "star": 5.0, "base_price": 1000, "amenities": ["WiFi", "河景", "赌场", "SPA"]},
        {"name": "菲茨罗伊精品酒店", "star": 4.0, "base_price": 500, "amenities": ["WiFi", "街区咖啡文化", "艺术氛围"]},
        {"name": "圣基尔达旅舍", "star": 2.5, "base_price": 120, "amenities": ["WiFi", "近海滩", "公共厨房"]},
    ],
    # 非洲
    "开罗": [
        {"name": "开罗尼罗河丽思卡尔顿", "star": 5.0, "base_price": 600, "amenities": ["WiFi", "尼罗河景观", "金字塔景观", "SPA"]},
        {"name": "金字塔景观酒店", "star": 4.0, "base_price": 300, "amenities": ["WiFi", "金字塔景观", "泳池"]},
        {"name": "开罗市中心旅舍", "star": 2.5, "base_price": 80, "amenities": ["WiFi", "近埃及博物馆", "公共厨房"]},
    ],
    "default": [
        {"name": "Luxury 5-Star Hotel", "star": 5.0, "base_price": 300, "amenities": ["WiFi", "Spa", "Pool", "Butler service"]},
        {"name": "Comfort 4-Star Hotel", "star": 4.0, "base_price": 150, "amenities": ["WiFi", "Breakfast", "Gym"]},
        {"name": "Boutique Design Hotel", "star": 4.0, "base_price": 120, "amenities": ["WiFi", "Bar", "Unique design"]},
        {"name": "Economy Chain Hotel", "star": 3.0, "base_price": 70, "amenities": ["WiFi", "Air conditioning"]},
        {"name": "Youth Hostel", "star": 2.0, "base_price": 30, "amenities": ["WiFi", "Common kitchen"]},
    ],
}


def _load_mock_hotels() -> list[dict[str, Any]]:
    if not DATA_FILE.exists():
        return []
    with DATA_FILE.open(encoding="utf-8") as file:
        return json.load(file)


def _date_covers(row: dict[str, Any], check_in: str, check_out: str) -> bool:
    try:
        requested_in = datetime.strptime(check_in, "%Y-%m-%d")
        requested_out = datetime.strptime(check_out, "%Y-%m-%d")
        available_in = datetime.strptime(row["check_in"], "%Y-%m-%d")
        available_out = datetime.strptime(row["check_out"], "%Y-%m-%d")
    except (KeyError, TypeError, ValueError):
        return False
    return available_in <= requested_in and available_out >= requested_out


def _to_hotel(row: dict[str, Any]) -> Hotel:
    return Hotel(
        name=row["name"],
        city=row["city"],
        address=row.get("address", ""),
        star_rating=float(row.get("star_rating", 3.0)),
        user_rating=float(row.get("user_rating", 8.0)),
        price_per_night=float(row["price_per_night"]),
        amenities=row.get("amenities", []),
        distance_to_center_km=float(row.get("distance_to_center_km", 0.0)),
    )


def _target_star(style: str) -> float:
    return {
        "budget": 2.5,
        "comfort": 3.5,
        "luxury": 4.5,
        "adventure": 2.5,
        "cultural": 3.5,
        "relaxation": 4.0,
    }.get(style, 3.5)


def score_hotel(
    hotel: Hotel,
    nightly_budget: float | None = None,
    style: str = "comfort",
    preferred_amenities: list[str] | None = None,
) -> float:
    preferred_amenities = preferred_amenities or []
    price_score = 1.0
    if nightly_budget is not None:
        price_score = 1.0 if hotel.price_per_night <= nightly_budget else max(0.0, nightly_budget / hotel.price_per_night)

    rating_score = hotel.user_rating / 10
    location_score = max(0.0, 1 - hotel.distance_to_center_km / 5)
    star_score = max(0.0, 1 - abs(hotel.star_rating - _target_star(style)) / 4)
    amenity_matches = sum(
        1 for amenity in preferred_amenities
        if any(amenity.lower() == existing.lower() for existing in hotel.amenities)
    )
    amenity_score = amenity_matches / max(len(preferred_amenities), 1)
    return price_score * 30 + rating_score * 30 + location_score * 20 + star_score * 10 + amenity_score * 10


def rank_hotels(
    hotels: list[Hotel],
    nightly_budget: float | None = None,
    style: str = "comfort",
    preferred_amenities: list[str] | None = None,
) -> list[Hotel]:
    return sorted(
        hotels,
        key=lambda hotel: (
            score_hotel(hotel, nightly_budget, style, preferred_amenities),
            -hotel.price_per_night,
        ),
        reverse=True,
    )


def search_hotels(
    city: str,
    check_in: str,
    check_out: str,
    style: str = "comfort",
    max_nightly_budget: float | None = None,
    min_rating: float | None = None,
    amenities: list[str] | None = None,
) -> list[Hotel]:
    """搜索酒店（Mock 实现 + 联网搜索）。"""
    amenities = amenities or []
    rows = []
    for row in _load_mock_hotels():
        row_amenities = [item.lower() for item in row.get("amenities", [])]
        has_amenities = all(amenity.lower() in row_amenities for amenity in amenities)
        if (
            row["city"] == city
            and _date_covers(row, check_in, check_out)
            and (max_nightly_budget is None or float(row["price_per_night"]) <= max_nightly_budget)
            and (min_rating is None or float(row.get("user_rating", 0)) >= min_rating)
            and has_amenities
        ):
            rows.append(row)

    if rows:
        return rank_hotels([_to_hotel(row) for row in rows], max_nightly_budget, style, amenities)

    templates = CITY_HOTEL_DATA.get(city)

    # 知识库没有该城市，尝试联网搜索
    if templates is None:
        try:
            from .web_search import search_hotels_for_city
            web_results = search_hotels_for_city(city)
            if web_results:
                templates = web_results
                from loguru import logger
                logger.info(f"[HotelSearch] 联网搜索酒店成功: {city} ({len(web_results)}家)")
        except Exception:
            pass

    if templates is None:
        templates = CITY_HOTEL_DATA["default"]
    style_mult = {"budget": 0.7, "comfort": 1.0, "luxury": 1.5,
                  "adventure": 0.6, "cultural": 0.9, "relaxation": 1.2}
    mult = style_mult.get(style, 1.0)

    results: list[Hotel] = []
    for tmpl in templates:
        noise = random.uniform(0.85, 1.15)
        results.append(Hotel(
            name=tmpl["name"],
            city=city,
            address=f"{city}市中心",
            star_rating=tmpl["star"],
            user_rating=round(random.uniform(7.0, 9.8), 1),
            price_per_night=round(tmpl["base_price"] * mult * noise),
            amenities=tmpl["amenities"],
            distance_to_center_km=round(random.uniform(0.3, 5.0), 1),
        ))

    if max_nightly_budget is not None:
        results = [hotel for hotel in results if hotel.price_per_night <= max_nightly_budget]
    if min_rating is not None:
        results = [hotel for hotel in results if hotel.user_rating >= min_rating]
    if amenities:
        results = [
            hotel for hotel in results
            if all(
                amenity.lower() in [existing.lower() for existing in hotel.amenities]
                for amenity in amenities
            )
        ]

    return rank_hotels(results, max_nightly_budget, style, amenities)
