"""
Chat API —— 对话式行程规划端点，支持多轮对话上下文。

- 第一次对话：解析自然语言 → 运行规划Pipeline → 返回结果
- 后续对话：识别意图（调预算/换酒店/换目的地/问详情）→ 基于上下文响应
"""

from __future__ import annotations

from collections import OrderedDict
import re
from datetime import datetime, timedelta
from typing import Dict, Optional

from fastapi import APIRouter, Depends
from loguru import logger
from pydantic import BaseModel, Field

from config.settings import settings
from models.schemas import TravelPlanState, TravelStyle, UserPreferences
from orchestrator.pipeline import TravelPlanningPipeline

from .rate_limit import rate_limit

router = APIRouter(prefix="/api")


class ChatRequest(BaseModel):
    message: str = Field(..., description="用户输入的自然语言消息")
    session_id: str = Field("default", description="会话ID")


class ChatResponse(BaseModel):
    reply: str
    plan_summary: Optional[Dict] = None
    status: str = "ok"


# ── 会话存储 ───────────────────────────────────────────────────

_MAX_SESSIONS = 500
_MAX_HISTORY_ITEMS = 100
_sessions: OrderedDict[str, dict] = OrderedDict()

def _get_session(sid: str) -> dict:
    if sid not in _sessions:
        if len(_sessions) >= _MAX_SESSIONS:
            _sessions.popitem(last=False)
        _sessions[sid] = {
            "state": None,       # TravelPlanState
            "params": None,      # 上次的规划参数
            "history": [],       # 消息历史
        }
    else:
        _sessions.move_to_end(sid)
    return _sessions[sid]


# ── 意图识别 ───────────────────────────────────────────────────


def _detect_intent(text: str, session: dict) -> str:
    """
    识别用户意图。

    返回: "new_plan" | "cheaper" | "higher_budget" | "other_dest" |
         "other_hotel" | "detail" | "hi" | "unknown"
    """
    t = text.strip().lower()

    # 问候
    if t in ("你好", "hi", "hello", "嗨", "在吗", "在不在"):
        return "hi"

    # 预算相关（含具体数字的 → 直接走新规划流程）
    has_budget_number = bool(re.search(r"预算.*?(\d+)", t)) or bool(re.search(r"(\d+).*?预算", t))
    if any(w in t for w in ("太贵", "贵了", "超预算", "便宜", "省钱", "能不能便宜",
                            "降低", "减少", "太高了", "预算不够", "付不起")):
        if has_budget_number:
            return "new_plan"  # 有具体数字 → 直接重新规划
        return "cheaper"
    if any(w in t for w in ("加预算", "放宽预算", "预算加", "增加预算", "可以提高预算",
                            "升级", "好一点", "高端一点")):
        if has_budget_number:
            return "new_plan"
        return "higher_budget"

    # 换目的地（如果指定了具体城市 → 新规划）
    _stop_cities = {"一个", "一下", "几个", "哪个", "这个", "那个", "这里", "那里"}
    _city_m = re.search(r"(?:去|到|换)\s*([一-鿿a-zA-Z]{2,4})", t)
    _captured = _city_m.group(1) if _city_m else ""
    _has_real_city = (
        _captured
        and _captured not in _stop_cities
        and _captured[:2] not in _stop_cities  # 前2字也不是停用词，防止"一个目的"
    )
    if any(w in t for w in ("换一个", "换地方", "还有哪", "别的地方", "其他地方",
                            "其他推荐", "还有什么", "别的城市", "换个城市", "不想去",
                            "换目的地", "另一个", "别的地点")):
        if session.get("state"):
            if _has_real_city and "换" in t:
                return "new_plan"  # "换个目的地去东京" → 新规划
            return "other_dest"

    # 换酒店
    if any(w in t for w in ("换酒店", "换个酒店", "别的酒店", "其他酒店", "酒店不好",
                            "住别的", "换一家酒店", "换家住", "酒店太", "换个住处")):
        if session.get("state"):
            return "other_hotel"

    # 询问详情
    if any(w in t for w in ("详细", "具体", "说说", "介绍一下", "还有什么",
                            "多了什么", "活动", "行程", "每天", "怎么玩",
                            "吃的", "美食", "景点", "天气", "注意")):
        if session.get("state"):
            return "detail"

    # 是否是新规划请求
    if _is_travel_request(t):
        return "new_plan"

    return "unknown"


# ── 意图处理 ───────────────────────────────────────────────────


def _handle_hi(session: dict) -> ChatResponse:
    has_plan = session.get("state") is not None
    if has_plan:
        dest = session["state"].selected_destination
        return ChatResponse(
            reply=f"你好！我们上次聊到了 **{dest.city}, {dest.country}** 的旅行计划。\n\n"
                  f"你可以问我：\n"
                  f"- \"太贵了，能便宜点吗？\"\n"
                  f"- \"换个目的地\"\n"
                  f"- \"有什么好吃的推荐？\"\n"
                  f"- 或者直接说想去的新地方，我帮你重新规划。"
        )
    return ChatResponse(
        reply="你好！我是 AI 旅行规划助手，可以帮你规划完整的旅行行程。\n\n"
              "试试这样说：\n"
              "- \"帮我规划一个东京5日游，预算5000\"\n"
              "- \"从上海出发去泰国，2个人，舒适游\"\n"
              "- \"我想去冰岛看极光\""
    )


def _handle_cheaper(session: dict) -> ChatResponse:
    """降低预算：让用户直接说新预算数字。"""
    prev_params = session.get("params", {}) or {}
    prev_state = session.get("state")
    if not prev_state or not prev_params:
        return ChatResponse(reply="请先告诉我您的旅行需求，我再帮您调整预算。")
    old_budget = prev_params.get("budget", settings.DEFAULT_BUDGET_EUR)
    dest_name = prev_state.selected_destination.city if prev_state and prev_state.selected_destination else "目的地"
    return ChatResponse(
        reply=f"当前 **{dest_name}** 行程预算是 €{old_budget:.0f}。\n\n"
              f"请直接告诉我你想要的新预算，例如：\n"
              f"- \"把预算降到 **{int(old_budget*0.6)}**\"\n"
              f"- \"预算 **{int(old_budget*0.5)}**，经济游\"\n"
              f"- \"重新规划，预算 **{int(old_budget*0.4)}**\""
    )


async def _handle_higher_budget(session: dict) -> ChatResponse:
    """提高预算，升级体验。"""
    prev_params = session.get("params", {}) or {}
    prev_state = session.get("state")

    if not prev_state or not prev_params:
        return ChatResponse(reply="请先告诉我您的旅行需求，我再帮您升级体验。")

    old_budget = prev_params.get("budget", settings.DEFAULT_BUDGET_EUR)
    new_budget = old_budget * 1.5

    new_params = dict(prev_params)
    new_params["budget"] = new_budget
    new_params["travel_style"] = "luxury"

    prefs = UserPreferences(
        budget=new_budget,
        travel_style=TravelStyle("luxury"),
        departure_city=new_params.get("departure_city", "北京"),
        start_date=new_params.get("start_date", "2026-06-01"),
        end_date=new_params.get("end_date", "2026-06-05"),
        num_travelers=new_params.get("num_travelers", 1),
        interests=new_params.get("interests", []),
        notes=f"想去{prev_state.selected_destination.city}" if prev_state.selected_destination else "",
    )

    # We're already inside the running event loop (called from the async `chat`
    # handler), so await the pipeline directly — asyncio.run() here would raise.
    pipeline = TravelPlanningPipeline()
    state = await pipeline.run(prefs)

    session["state"] = state
    session["params"] = new_params

    reply = _generate_reply(state, new_params)
    reply = f"好的，我帮您把预算从 **€{old_budget:.0f}** 提高到 **€{new_budget:.0f}**，升级为奢华体验：\n\n{reply}"
    return ChatResponse(reply=reply, plan_summary=_build_summary(state))


def _handle_other_dest(session: dict) -> ChatResponse:
    """换一个目的地推荐。"""
    prev_state = session.get("state")
    prev_params = session.get("params", {}) or {}

    if not prev_state or not prev_params:
        return ChatResponse(reply="请先告诉我您的旅行偏好，我再帮您推荐其他目的地。")

    # 从上次的 top3 中找不同的目的地
    dest_rec = prev_state.destination_rec
    if dest_rec and len(dest_rec.destinations) > 1:
        current_city = prev_state.selected_destination.city if prev_state.selected_destination else ""
        alt_dests = [d for d in dest_rec.destinations if d.city != current_city]
        if alt_dests:
            alt = alt_dests[0]
            reply = f"除了 {current_city}，我还推荐 **{alt.city}, {alt.country}**！\n\n"
            reply += f"**{alt.description}**\n"
            reply += f"亮点：{', '.join(alt.highlights)}\n\n"
            reply += f"要我帮你按 {alt.city} 重新做一份完整行程规划吗？直接说 \"去{alt.city}\" 就可以。"
            return ChatResponse(reply=reply)

    return ChatResponse(reply="抱歉，暂时没有其他推荐。要不你告诉我想去哪个城市，我重新规划？")


def _handle_other_hotel(session: dict) -> ChatResponse:
    """换一家酒店（从上次结果中推荐不同的）。"""
    prev_state = session.get("state")
    if not prev_state or not prev_state.hotel_result:
        return ChatResponse(reply="请先完成一次旅行规划，我再帮您换酒店。")

    hr = prev_state.hotel_result
    current_hotel = hr.recommended.name if hr.recommended else ""
    alt_hotels = [h for h in hr.hotels if h.name != current_hotel]

    if alt_hotels:
        lines = [f"除了 {current_hotel}，还有这些选择：\n"]
        for h in alt_hotels[:4]:
            lines.append(f"- **{h.name}**（{h.star_rating}星）€{h.price_per_night:.0f}/晚 | {', '.join(h.amenities[:3])}")
        return ChatResponse(reply="\n".join(lines))

    return ChatResponse(reply="抱歉，当前城市只找到一家酒店。要不换个目的地试试？")


def _handle_detail(session: dict) -> ChatResponse:
    """展开详情（活动安排等）。"""
    prev_state = session.get("state")
    if not prev_state:
        return ChatResponse(reply="请先告诉我您的旅行需求，我再为您详细介绍。")

    dest = prev_state.selected_destination
    ar = prev_state.activity_result
    bb = prev_state.budget_breakdown

    lines = [f"关于 **{dest.city}, {dest.country}** 的更多信息：\n"]

    if ar and ar.day_plans:
        lines.append("📅 **每日详细行程**：")
        for day in ar.day_plans:
            lines.append(f"\n**{day.date}**（预计花费 €{day.day_cost:.0f}）")
            for act in day.activities:
                price_str = f"€{act.price:.0f}" if act.price > 0 else "免费"
                lines.append(f"  - [{act.time_slot}] {act.name} ({act.duration_hours}h) {price_str}")

    if bb:
        lines.append(f"\n💰 **预算使用情况**：")
        lines.append(f"  航班 €{bb.flight_cost:.0f} + 酒店 €{bb.hotel_cost:.0f} + 活动 €{bb.activity_cost:.0f}")
        lines.append(f"  = €{bb.total_cost:.0f} / €{bb.budget:.0f} ({'✅ 预算内' if bb.is_within_budget else '⚠️ 超预算'})")

    if prev_state.hotel_result and prev_state.hotel_result.recommended:
        h = prev_state.hotel_result.recommended
        lines.append(f"\n🏨 **酒店详情**：{h.name}（{h.star_rating}星）")
        lines.append(f"  地址：{h.address}")
        lines.append(f"  设施：{', '.join(h.amenities)}")

    return ChatResponse(reply="\n".join(lines))


def _handle_unknown(session: dict) -> ChatResponse:
    """无法识别意图时的兜底。"""
    has_plan = session.get("state") is not None
    if has_plan:
        dest = session["state"].selected_destination
        return ChatResponse(
            reply=f"关于 **{dest.city}** 的旅行计划，你可以问我：\n\n"
                  f"- 💰 \"太贵了\" → 降低预算\n"
                  f"- 🏨 \"换酒店\" → 看其他住宿选择\n"
                  f"- 🌍 \"换目的地\" → 推荐其他地方\n"
                  f"- 📅 \"详细行程\" → 展开每日安排\n"
                  f"- 🆕 直接说新的目的地 → 重新规划\n\n"
                  f"你具体想了解什么？"
        )
    return ChatResponse(
        reply="我没有太理解您的需求。试试这样说：\n\n"
              "- \"帮我规划一个东京5日游，预算5000\"\n"
              "- \"从上海出发去泰国，2个人，舒适游\"\n"
              "- \"我想去冰岛看极光\""
    )


# ── 参数提取（与之前相同）───────────────────────────────────────


def _extract_params(text: str) -> dict:
    """从中文自然语言中提取旅行参数。"""
    params: dict = {
        "budget": settings.DEFAULT_BUDGET_EUR,
        "departure_city": "北京",
        "start_date": (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d"),
        "end_date": (datetime.now() + timedelta(days=11)).strftime("%Y-%m-%d"),
        "travel_style": "comfort",
        "num_travelers": 1,
        "interests": [],
        "notes": "",
    }

    for pat in [
        r"预算\s*[是为]?\s*[€¥]?\s*(?P<amount>\d+(?:\.\d+)?)\s*(?P<magnitude>万|千|k)?\s*(?P<currency>欧元|eur|人民币|rmb|cny|元|块)?",
        r"[€¥]?\s*(?P<amount>\d+(?:\.\d+)?)\s*(?P<magnitude>万|千|k)?\s*(?P<currency>欧元|eur|人民币|rmb|cny|元|块)?\s*预算",
        r"[€¥]?\s*(?P<amount>\d+(?:\.\d+)?)\s*(?P<magnitude>万|千|k)?\s*(?P<currency>欧元|eur|人民币|rmb|cny|元|块)?\s*(?:以内|左右|上下)",
        r"(?:花|用|消费)(?:了)?\s*[€¥]?\s*(?P<amount>\d+(?:\.\d+)?)\s*(?P<magnitude>万|千|k)?\s*(?P<currency>欧元|eur|人民币|rmb|cny|元|块)?(?=\s*(?:预算|去|用于|旅游|旅行|度假|以内|左右|上下|$))",
    ]:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            val = float(m.group("amount"))
            magnitude = (m.group("magnitude") or "").lower()
            currency = (m.group("currency") or "").lower()
            matched_text = text[m.start():m.end()].lower()
            if magnitude == "万":
                val *= 10000
            elif magnitude in {"千", "k"}:
                val *= 1000
            if currency in {"人民币", "rmb", "cny", "元", "块"} or "¥" in matched_text:
                val *= settings.CNY_TO_EUR_RATE
            params["budget"] = val
            break

    for pat in [
        r"(?:从|在|出发[地从]?)\s*([一-鿿]{2,4})\s*(?:出发|起飞)?",
        r"(?:去|到)\s*([一-鿿]{2,4})\s*(?:玩|旅|度)",
    ]:
        m = re.search(pat, text)
        if m:
            params["departure_city"] = m.group(1)
            break

    m = re.search(r"(\d{4}[-/]\d{1,2}[-/]\d{1,2})\s*[到至\-]\s*(\d{4}[-/]\d{1,2}[-/]\d{1,2})", text)
    if m:
        params["start_date"] = m.group(1).replace("/", "-")
        params["end_date"] = m.group(2).replace("/", "-")
    else:
        m = re.search(r"(\d{1,2})月(\d{1,2})[日号号]\s*[到至\-]\s*(\d{1,2})月(\d{1,2})[日号]", text)
        if m:
            year = datetime.now().year
            params["start_date"] = f"{year}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"
            params["end_date"] = f"{year}-{int(m.group(3)):02d}-{int(m.group(4)):02d}"

    days_match = re.search(r"(\d+)\s*[天日]", text)
    if days_match:
        days = int(days_match.group(1))
        start = datetime.strptime(params["start_date"], "%Y-%m-%d")
        params["end_date"] = (start + timedelta(days=days - 1)).strftime("%Y-%m-%d")

    pax_match = re.search(r"(\d+)\s*[个人位名]", text)
    if pax_match:
        params["num_travelers"] = int(pax_match.group(1))

    style_map = {
        "经济": "budget", "穷游": "budget", "省钱": "budget",
        "舒适": "comfort", "休闲": "relaxation", "轻松": "relaxation",
        "豪华": "luxury", "奢华": "luxury", "高端": "luxury",
        "探险": "adventure", "冒险": "adventure", "户外": "adventure",
        "文化": "cultural", "历史": "cultural", "文艺": "cultural",
        "美食": "cultural",
    }
    for keyword, style in style_map.items():
        if keyword in text:
            params["travel_style"] = style
            params["interests"].append(keyword)
            break

    interest_keywords = {
        "美食": "美食", "吃": "美食", "餐厅": "美食",
        "历史": "历史", "古迹": "历史", "博物馆": "历史",
        "购物": "购物", "买": "购物", "商场": "购物",
        "自然": "自然", "风景": "自然", "山水": "自然", "海": "自然",
        "摄影": "摄影", "拍照": "摄影", "打卡": "摄影",
        "温泉": "温泉", "滑雪": "滑雪", "潜水": "潜水",
    }
    for keyword, interest in interest_keywords.items():
        if keyword in text and interest not in params["interests"]:
            params["interests"].append(interest)

    dest_keywords = {
        "日本": "东京", "东京": "东京", "大阪": "大阪", "京都": "京都", "北海道": "北海道",
        "韩国": "首尔", "首尔": "首尔", "济州": "济州岛", "济州岛": "济州岛",
        "台湾": "台北", "台北": "台北", "香港": "香港",
        "泰国": "曼谷", "曼谷": "曼谷", "清迈": "清迈", "普吉": "普吉岛", "普吉岛": "普吉岛",
        "新加坡": "新加坡", "狮城": "新加坡",
        "巴厘": "巴厘岛", "巴厘岛": "巴厘岛", "印尼": "巴厘岛",
        "马来西亚": "吉隆坡", "吉隆坡": "吉隆坡",
        "越南": "河内", "河内": "河内", "岘港": "岘港",
        "马尔代夫": "马尔代夫",
        "迪拜": "迪拜", "阿联酋": "迪拜", "土耳其": "伊斯坦布尔", "伊斯坦布尔": "伊斯坦布尔",
        "法国": "巴黎", "巴黎": "巴黎", "英国": "伦敦", "伦敦": "伦敦",
        "意大利": "罗马", "罗马": "罗马",
        "西班牙": "巴塞罗那", "巴塞罗那": "巴塞罗那",
        "捷克": "布拉格", "布拉格": "布拉格",
        "希腊": "圣托里尼", "圣托里尼": "圣托里尼",
        "荷兰": "阿姆斯特丹", "阿姆斯特丹": "阿姆斯特丹",
        "奥地利": "维也纳", "维也纳": "维也纳", "瑞士": "苏黎世", "苏黎世": "苏黎世",
        "美国": "纽约", "纽约": "纽约", "洛杉矶": "洛杉矶",
        "澳大利亚": "悉尼", "澳洲": "悉尼", "悉尼": "悉尼", "墨尔本": "墨尔本",
        "埃及": "开罗", "开罗": "开罗",
        "欧洲": "巴黎", "东南亚": "曼谷",
        "威尼斯": "威尼斯", "温哥华": "温哥华", "莫斯科": "莫斯科",
        "冰岛": "冰岛", "夏威夷": "夏威夷", "旧金山": "旧金山",
        "芝加哥": "芝加哥", "波士顿": "波士顿", "拉斯维加斯": "拉斯维加斯",
        "多伦多": "多伦多", "温哥华": "温哥华", "蒙特利尔": "蒙特利尔",
        "柏林": "柏林", "慕尼黑": "慕尼黑", "法兰克福": "法兰克福",
        "里斯本": "里斯本", "马德里": "马德里", "佛罗伦萨": "佛罗伦萨",
        "布达佩斯": "布达佩斯", "华沙": "华沙", "哥本哈根": "哥本哈根",
        "斯德哥尔摩": "斯德哥尔摩", "赫尔辛基": "赫尔辛基", "奥斯陆": "奥斯陆",
        "米兰": "米兰", "那不勒斯": "那不勒斯",
        "都柏林": "都柏林", "爱丁堡": "爱丁堡", "曼彻斯特": "曼彻斯特",
        "清莱": "清莱", "芭提雅": "芭提雅", "苏梅岛": "苏梅岛",
        "槟城": "槟城", "马六甲": "马六甲", "长滩岛": "长滩岛",
        "柬埔寨": "暹粒", "暹粒": "暹粒", "吴哥窟": "暹粒",
        "缅甸": "仰光", "仰光": "仰光", "斯里兰卡": "科伦坡",
        "尼泊尔": "加德满都", "加德满都": "加德满都",
        "新西兰": "奥克兰", "奥克兰": "奥克兰", "皇后镇": "皇后镇",
        "斐济": "楠迪", "大溪地": "帕皮提",
        "肯尼亚": "内罗毕", "内罗毕": "内罗毕",
        "摩洛哥": "马拉喀什", "马拉喀什": "马拉喀什",
        "秘鲁": "库斯科", "马丘比丘": "库斯科",
        "墨西哥": "坎昆", "坎昆": "坎昆",
        "里约": "里约热内卢", "巴西": "里约热内卢",
        "阿根廷": "布宜诺斯艾利斯", "智利": "圣地亚哥",
        "印度": "德里", "新德里": "德里", "孟买": "孟买",
    }

    destination_found = False
    for keyword, dest in dest_keywords.items():
        if keyword in text:
            params["notes"] = f"想去{dest}"
            destination_found = True
            break

    if not destination_found:
        stopwords = {"出发", "前往", "到这里", "在那个", "怎么", "什么", "哪里",
                     "这个", "那个", "我们", "你们", "他们", "一起", "一个", "一下",
                     "几个", "哪个", "哪些", "帮我", "推荐", "安排", "规划",
                     "飞机", "火车", "高铁", "自驾", "走路", "地铁", "公交",
                     "酒店", "饭店", "餐厅", "景点", "门票", "几天", "多少钱", "说一下"}
        city_patterns = [
            r"(?:去|到|想[去要]|规划|推荐|安排)\s*([一-鿿a-zA-Z]{2,4})(?=\s|，|,|。|$|\d|玩|旅|游|看|逛|吃|住|的|吧|吗|预算|一[个下])",
            r"([一-鿿a-zA-Z]{2,4})(?=\s*(?:旅游|旅行|度假|游玩|几日|日游|之旅))",
            r"(?:在|到)\s*([一-鿿a-zA-Z]{2,4})(?=\s|，|,|。|$|\d)",
        ]
        candidates = []
        for pat in city_patterns:
            for m in re.finditer(pat, text):
                city = m.group(1).strip()
                if city not in stopwords and len(city) >= 2:
                    candidates.append(city)
        if candidates:
            candidates.sort(key=len, reverse=True)
            params["notes"] = f"想去{candidates[0]}"

    return params


# ── 辅助 ────────────────────────────────────────────────────────


def _is_travel_request(text: str) -> bool:
    triggers = [
        "旅行", "旅游", "出行", "度假", "出去玩",
        "规划", "行程", "推荐", "安排", "预订", "攻略",
        "去", "玩", "航班", "酒店", "机票", "目的地",
        "预算", "出发", "几日", "几天",
    ]
    return any(t in text for t in triggers)


def _generate_reply(state: TravelPlanState, params: dict) -> str:
    dest = state.selected_destination
    bb = state.budget_breakdown
    if dest is None or bb is None:
        return "抱歉，行程规划遇到了一些问题，请重试。"

    lines = [
        f"好的！根据您的偏好，我为您推荐了 **{dest.city}, {dest.country}**。",
        f"",
        f"**{dest.description}**",
        f"亮点：{', '.join(dest.highlights)}",
        f"",
    ]
    if state.flight_result:
        fr = state.flight_result
        if fr.recommended_outbound:
            o = fr.recommended_outbound
            lines.append(f"✈️ **去程**：{o.airline} {o.flight_no}，€{o.price:.0f}")
        if fr.recommended_return:
            r = fr.recommended_return
            lines.append(f"✈️ **返程**：{r.airline} {r.flight_no}，€{r.price:.0f}")
    if state.hotel_result and state.hotel_result.recommended:
        h = state.hotel_result.recommended
        lines.append(f"")
        lines.append(f"🏨 **酒店**：{h.name}（{h.star_rating}星）")
        lines.append(f"€{h.price_per_night:.0f}/晚 × {state.hotel_result.total_nights}晚")
        if h.amenities:
            lines.append(f"设施：{', '.join(h.amenities[:4])}")
    lines.append(f"")
    lines.append(f"💰 **费用明细**：")
    lines.append(f"- 航班：€{bb.flight_cost:.0f}")
    lines.append(f"- 酒店：€{bb.hotel_cost:.0f}")
    lines.append(f"- 活动：€{bb.activity_cost:.0f}")
    lines.append(f"- **总计：€{bb.total_cost:.0f} / 预算 €{bb.budget:.0f}**")
    if bb.is_within_budget:
        lines.append(f"")
        lines.append(f"✅ 在预算范围内，还剩余 €{bb.remaining:.0f}！")
    else:
        lines.append(f"")
        lines.append(f"⚠️ 超出预算 €{-bb.remaining:.0f}，已进行 {state.adjustment_round} 轮优化调整。")
    if state.activity_result and state.activity_result.day_plans:
        lines.append(f"")
        lines.append(f"📅 **每日概览**：")
        for day in state.activity_result.day_plans:
            act_names = [a.name for a in day.activities[:3]]
            if act_names:
                lines.append(f"- {day.date}：{' → '.join(act_names)}")
            else:
                lines.append(f"- {day.date}：自由探索日")
    return "\n".join(lines)


def _build_summary(state: TravelPlanState) -> dict:
    dest = state.selected_destination
    bb = state.budget_breakdown
    fr = state.flight_result
    hr = state.hotel_result
    ar = state.activity_result
    return {
        "destination": {"city": dest.city, "country": dest.country, "description": dest.description, "highlights": dest.highlights} if dest else None,
        "flight": {
            "outbound": f"{fr.recommended_outbound.airline} {fr.recommended_outbound.flight_no} €{fr.recommended_outbound.price:.0f}" if fr and fr.recommended_outbound else None,
            "return": f"{fr.recommended_return.airline} {fr.recommended_return.flight_no} €{fr.recommended_return.price:.0f}" if fr and fr.recommended_return else None,
            "total": fr.total_flight_cost if fr else 0,
        },
        "hotel": {
            "name": hr.recommended.name if hr and hr.recommended else "",
            "stars": hr.recommended.star_rating if hr and hr.recommended else 0,
            "price_per_night": hr.recommended.price_per_night if hr and hr.recommended else 0,
            "nights": hr.total_nights if hr else 0,
            "total": hr.total_hotel_cost if hr else 0,
        } if hr else None,
        "budget": {
            "flight": bb.flight_cost if bb else 0,
            "hotel": bb.hotel_cost if bb else 0,
            "activity": bb.activity_cost if bb else 0,
            "total": bb.total_cost if bb else 0,
            "budget_limit": bb.budget if bb else 0,
            "within_budget": bb.is_within_budget if bb else False,
        } if bb else None,
        "days": len(ar.day_plans) if ar else 0,
        "adjustment_rounds": state.adjustment_round,
    }


# ── API 端点 ───────────────────────────────────────────────────


@router.post(
    "/chat",
    response_model=ChatResponse,
    dependencies=[Depends(rate_limit("chat", limit=20))],
)
async def chat(req: ChatRequest):
    """对话式行程规划端点，支持多轮对话。"""
    message = req.message.strip()
    if not message:
        return ChatResponse(reply="请输入您想了解的旅行信息。")

    session = _get_session(req.session_id)
    session["history"].append({"role": "user", "content": message})
    if len(session["history"]) > _MAX_HISTORY_ITEMS:
        del session["history"][:-_MAX_HISTORY_ITEMS]

    intent = _detect_intent(message, session)

    # 处理非新规划的意图
    intent_handlers = {
        "hi": _handle_hi,
        "cheaper": _handle_cheaper,
        "higher_budget": _handle_higher_budget,
        "other_dest": _handle_other_dest,
        "other_hotel": _handle_other_hotel,
        "detail": _handle_detail,
        "unknown": _handle_unknown,
    }

    if intent in intent_handlers:
        handler = intent_handlers[intent]
        if intent == "higher_budget":
            return await handler(session)
        return handler(session)

    # ── 新规划请求 ──
    try:
        params = _extract_params(message)

        # 如果没有指定目的地但有上一次的状态，复用目的地
        if "想去" not in params.get("notes", "") and session.get("state"):
            prev_dest = session["state"].selected_destination
            if prev_dest:
                params["notes"] = f"想去{prev_dest.city}"

        prefs = UserPreferences(
            budget=float(params["budget"]),
            travel_style=TravelStyle(params["travel_style"]),
            departure_city=params["departure_city"],
            start_date=params["start_date"],
            end_date=params["end_date"],
            num_travelers=params["num_travelers"],
            interests=params["interests"],
            notes=params["notes"],
        )

        pipeline = TravelPlanningPipeline()
        state: TravelPlanState = await pipeline.run(prefs)

        # 保存会话
        session["state"] = state
        session["params"] = params

        reply = _generate_reply(state, params)
        summary = _build_summary(state)

        return ChatResponse(reply=reply, plan_summary=summary, status="ok")

    except Exception:
        logger.exception("[chat] planning failed")
        return ChatResponse(
            reply="抱歉，行程规划过程中出现了错误，请稍后重试。",
            status="error",
        )
