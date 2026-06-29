"""
联网搜索工具 —— 当 Mock 知识库没有对应目的地时，通过 DuckDuckGo 实时搜索。

零 API Key 依赖，利用 DuckDuckGo 免费搜索获取真实旅行信息。
"""

from __future__ import annotations

import json
import re
from typing import Optional

from duckduckgo_search import DDGS
from loguru import logger


def search_destination_info(city: str, country: str = "") -> Optional[dict]:
    """
    联网搜索目的地信息。

    返回格式与 MOCK_DESTINATIONS 一致：
    {
        "city": str, "country": str, "description": str,
        "best_season": str, "visa_required": bool,
        "safety_score": float, "cost_level": str,
        "highlights": list[str]
    }
    """
    logger.info(f"[WebSearch] 联网搜索目的地: {city}, {country}")

    try:
        with DDGS(timeout=10) as ddgs:
            # 搜索1：目的地概述
            query = f"{city} {country} 旅游 简介 特色"
            overview_results = list(ddgs.text(query, max_results=5))
            overview_text = " ".join(r.get("body", "") for r in overview_results)

            # 搜索2：最佳季节
            season_query = f"{city} {country} 最佳旅游季节 几月去"
            season_results = list(ddgs.text(season_query, max_results=3))
            season_text = " ".join(r.get("body", "") for r in season_results)

            # 搜索3：签证
            visa_query = f"{city} {country} 签证 中国公民 需要签证吗"
            visa_results = list(ddgs.text(visa_query, max_results=3))
            visa_text = " ".join(r.get("body", "") for r in visa_results)

            # 搜索4：安全
            safety_query = f"{city} {country} 旅游安全吗 治安"
            safety_results = list(ddgs.text(safety_query, max_results=3))
            safety_text = " ".join(r.get("body", "") for r in safety_results)

        # ── 解析结果 ──
        description = _extract_description(overview_text, city)
        highlights = _extract_highlights(overview_text, city)
        best_season = _extract_season(season_text)
        visa_required = _extract_visa(visa_text, city, country)
        safety_score = _extract_safety(safety_text)
        cost_level = _extract_cost_level(overview_text)
        resolved_country = _extract_country(overview_text, country) if not country else country

        result = {
            "city": city,
            "country": resolved_country or country or "未知",
            "description": description or f"{city}是值得探索的旅行目的地",
            "best_season": best_season or "spring,autumn",
            "visa_required": visa_required,
            "safety_score": safety_score,
            "cost_level": cost_level,
            "highlights": highlights if highlights else [f"{city}市中心", f"{city}地标", "当地美食"],
        }
        logger.info(f"[WebSearch] 搜索成功: {city} -> {result['description'][:60]}...")
        return result

    except Exception as e:
        logger.error(f"[WebSearch] 搜索失败: {e}")
        return None


def search_hotels_for_city(city: str) -> list[dict]:
    """
    联网搜索某城市的酒店信息。

    返回列表，每项格式：
    {"name": str, "star": float, "base_price": int, "amenities": list[str]}
    """
    logger.info(f"[WebSearch] 搜索酒店: {city}")
    try:
        with DDGS(timeout=10) as ddgs:
            results = list(ddgs.text(f"{city} 酒店 推荐 价格", max_results=5))
            text = " ".join(r.get("body", "") for r in results)

        hotels = _parse_hotels(text, city)
        if not hotels:
            hotels = [
                {"name": f"{city}市中心酒店", "star": 4.0, "base_price": 500, "amenities": ["WiFi", "早餐"]},
                {"name": f"{city}经济酒店", "star": 3.0, "base_price": 200, "amenities": ["WiFi", "空调"]},
                {"name": f"{city}青年旅舍", "star": 2.0, "base_price": 100, "amenities": ["WiFi", "公共厨房"]},
            ]
        return hotels
    except Exception as e:
        logger.error(f"[WebSearch] 酒店搜索失败: {e}")
        return []


def search_activities_for_city(city: str) -> list[dict]:
    """
    联网搜索某城市的景点活动。

    返回列表，每项格式：
    {"name": str, "cat": str, "price": int, "hours": float, "slot": str}
    """
    logger.info(f"[WebSearch] 搜索活动: {city}")
    try:
        with DDGS(timeout=10) as ddgs:
            results = list(ddgs.text(f"{city} 必去景点 旅游攻略 推荐", max_results=5))
            text = " ".join(r.get("body", "") for r in results)

        activities = _parse_activities(text, city)
        if not activities:
            activities = [
                {"name": f"{city}市中心", "cat": "sightseeing", "price": 0, "hours": 2.0, "slot": "morning"},
                {"name": f"{city}博物馆", "cat": "sightseeing", "price": 50, "hours": 2.5, "slot": "morning"},
                {"name": "当地特色午餐", "cat": "food", "price": 100, "hours": 1.0, "slot": "afternoon"},
                {"name": f"{city}老城区", "cat": "sightseeing", "price": 0, "hours": 2.0, "slot": "afternoon"},
                {"name": f"{city}夜市", "cat": "food", "price": 80, "hours": 2.0, "slot": "evening"},
                {"name": "当地表演", "cat": "experience", "price": 150, "hours": 2.0, "slot": "evening"},
            ]
        return activities
    except Exception as e:
        logger.error(f"[WebSearch] 活动搜索失败: {e}")
        return []


def search_flight_duration(departure: str, arrival: str) -> tuple[float, float]:
    """
    搜索两地之间的大致飞行时长。

    返回 (min_hours, max_hours)
    """
    logger.info(f"[WebSearch] 搜索飞行时长: {departure} -> {arrival}")
    try:
        with DDGS(timeout=10) as ddgs:
            results = list(ddgs.text(f"{departure} 到 {arrival} 飞行时间 小时", max_results=3))
            text = " ".join(r.get("body", "") for r in results)

        # 尝试提取飞行时长
        hour_matches = re.findall(r"(\d+\.?\d*)\s*(?:小?时|hour|h)", text, re.IGNORECASE)
        hours = [float(h) for h in hour_matches if 1 < float(h) < 20]
        if len(hours) >= 2:
            return (min(hours), max(hours))
        elif len(hours) == 1:
            h = hours[0]
            return (h - 1.5, h + 1.5)
        else:
            # 根据距离估算
            return _estimate_flight_duration(departure, arrival)
    except Exception as e:
        logger.error(f"[WebSearch] 飞行时间搜索失败: {e}")
        return _estimate_flight_duration(departure, arrival)


def _estimate_flight_duration(departure: str, arrival: str) -> tuple[float, float]:
    """根据城市粗略估算飞行时长。"""
    # 默认短途国际
    return (3.0, 8.0)


# ── 解析辅助函数 ──────────────────────────────────────────────────


def _extract_description(text: str, city: str) -> Optional[str]:
    patterns = [
        rf"{city}[，,是].*?[，。]",
        rf"{city}.*?(?:城市|首都|旅游|著名).*?[，。]",
    ]
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            desc = m.group(0).strip("，,。.")
            if len(desc) > 10:
                return desc[:200]
    # 提取第一个有意义的句子
    sentences = re.split(r"[。！；\n]", text)
    for s in sentences:
        s = s.strip()
        if len(s) > 15 and city in s:
            return s[:200]
    return None


def _extract_highlights(text: str, city: str) -> list[str]:
    """从文本中提取景点关键词。"""
    # 常见景点模式
    known_patterns = [
        r"([一-鿿]{2,8}(?:塔|寺|宫|园|广场|山|湖|海|河|街|馆|堂|庙|楼|桥|岛|城|区|市场|公园|博物馆|大学|教堂|城堡|宫殿|海滩|温泉|花园|峡谷|瀑布|沙漠|古城|古镇|老街))",
    ]
    highlights = set()
    for pat in known_patterns:
        matches = re.findall(pat, text)
        highlights.update(matches[:8])

    # 也找英文/拼音景点
    eng_matches = re.findall(r"[A-Z][a-zA-Z\s]{3,30}(?:Park|Temple|Palace|Square|Museum|Beach|Island|Mountain|Lake|Garden|Tower|Bridge|Castle|Church|Cathedral|Market|Street|River|Bay|Coast)", text)
    highlights.update(m.strip() for m in eng_matches[:4])

    highlights_list = list(highlights)[:6]
    # 去重并排序
    return sorted(set(highlights_list), key=lambda x: len(x), reverse=True)[:6]


def _extract_season(text: str) -> str:
    season_map = {
        "春": "spring", "春天": "spring", "春季": "spring",
        "夏": "summer", "夏天": "summer", "夏季": "summer",
        "秋": "autumn", "秋天": "autumn", "秋季": "autumn",
        "冬": "winter", "冬天": "winter", "冬季": "winter",
    }
    found = []
    for cn, en in season_map.items():
        if cn in text.lower():
            found.append(en)
    if found:
        return ",".join(sorted(set(found)))
    return "spring,autumn"


def _extract_visa(text: str, city: str, country: str) -> bool:
    no_visa_keywords = ["免签", "落地签", "免签证", "落地签证", "电子签证", "电子签", "visa-free", "visa free"]
    yes_visa_keywords = ["需要签证", "必须签证", "办理签证", "签证申请", "签证办理", "申根签证", "签证要求"]

    text_lower = text.lower()

    for kw in no_visa_keywords:
        if kw in text_lower:
            return False

    for kw in yes_visa_keywords:
        if kw in text_lower:
            return True

    # 默认：亚洲/东南亚大概率免签或落地签
    asia_likely_free = ["泰国", "越南", "马来西亚", "新加坡", "印尼", "巴厘", "马尔代夫", "斯里兰卡", "尼泊尔", "柬埔寨", "老挝", "缅甸", "菲律宾", "文莱"]
    for c in asia_likely_free:
        if c in country or c in city:
            return False

    return True


def _extract_safety(text: str) -> float:
    safe_keywords = ["安全", "治安好", "很安全", "非常安全", "safe", "peaceful"]
    unsafe_keywords = ["危险", "治安差", "不安全", "crime", "dangerous", "scam"]

    safe_count = sum(1 for kw in safe_keywords if kw in text.lower())
    unsafe_count = sum(1 for kw in unsafe_keywords if kw in text.lower())

    base = 7.5
    base += safe_count * 0.8
    base -= unsafe_count * 1.5
    return round(max(5.0, min(9.5, base)), 1)


def _extract_cost_level(text: str) -> str:
    cheap_kw = ["便宜", "经济实惠", "性价比高", "物价低", "预算", "便宜", "穷游"]
    expensive_kw = ["贵", "昂贵", "奢华", "高端", "消费高", "expensive", "luxury"]

    text_lower = text.lower()
    cheap = sum(1 for kw in cheap_kw if kw in text_lower)
    expensive = sum(1 for kw in expensive_kw if kw in text_lower)

    if cheap > expensive:
        return "low"
    elif expensive > cheap:
        return "high"
    return "medium"


def _extract_country(text: str, fallback: str) -> Optional[str]:
    country_patterns = [
        r"国家[：:]\s*([一-鿿]{2,6})",
        r"位于\s*([一-鿿]{2,6})",
        r"属于\s*([一-鿿]{2,6})",
    ]
    for pat in country_patterns:
        m = re.search(pat, text)
        if m:
            return m.group(1)
    return fallback or None


def _parse_hotels(text: str, city: str) -> list[dict]:
    """从搜索结果中提取酒店信息。"""
    hotels = []
    # 查找酒店名称模式
    hotel_patterns = [
        rf"{city}([一-鿿a-zA-Z\s]{{2,12}}(?:酒店|宾馆|饭店|旅馆|度假村|民宿|客栈))",
        r"推荐[：:]\s*(.+?(?:酒店|宾馆|饭店|旅馆))",
    ]

    names = set()
    for pat in hotel_patterns:
        matches = re.findall(pat, text)
        names.update(matches[:4])

    names = list(names)[:4]

    if not names:
        # 用通用名称
        names = [
            f"{city}市中心品质酒店",
            f"{city}舒适商务酒店",
            f"{city}经济连锁酒店",
            f"{city}青年旅舍",
        ]

    star_prices = [(5.0, 1200, ["WiFi", "SPA", "泳池", "管家"]),
                   (4.0, 600, ["WiFi", "早餐", "健身房"]),
                   (3.0, 250, ["WiFi", "空调"]),
                   (2.0, 100, ["WiFi", "公共厨房"])]

    for i, name in enumerate(names[:4]):
        star, price, amenities = star_prices[min(i, len(star_prices) - 1)]
        hotels.append({
            "name": name,
            "star": star,
            "base_price": price,
            "amenities": amenities,
        })

    return hotels


def _parse_activities(text: str, city: str) -> list[dict]:
    """从搜索结果中提取景点活动。"""
    highlights = _extract_highlights(text, city)
    activities = []

    slots = [
        ("morning", "sightseeing", 0, 2.0),
        ("morning", "sightseeing", 60, 2.5),
        ("afternoon", "experience", 100, 1.5),
        ("afternoon", "sightseeing", 0, 2.0),
        ("evening", "food", 120, 2.0),
        ("evening", "experience", 150, 2.0),
    ]

    for i, name in enumerate(highlights[:6]):
        if i >= len(slots):
            break
        slot, cat, price, hours = slots[i]
        activities.append({
            "name": name,
            "cat": cat,
            "price": price,
            "hours": hours,
            "slot": slot,
        })

    # 补足至少 6 个活动
    while len(activities) < 6:
        i = len(activities)
        activities.append({
            "name": f"{city}推荐景点{i+1}",
            "cat": "sightseeing",
            "price": 50 * i,
            "hours": 1.5,
            "slot": ["morning", "afternoon", "evening"][i % 3],
        })

    return activities[:8]
