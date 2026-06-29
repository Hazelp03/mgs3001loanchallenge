"""
Destination Agent —— 目的地推荐 Agent（LLM增强版本）。

职责: 根据用户偏好推荐目的地，考虑季节、签证、安全性、性价比。
在 Pipeline 中处于第二个节点，接收 preferences，输出 DestinationRecommendation。

LLM增强:
  - 使用LLM多维评分：预算/季节/签证/安全/兴趣匹配
  - LLM生成详细的推荐理由和建议
  - Few-shot prompt确保输出结构一致
  - 完整的prompt工程示例
"""

from __future__ import annotations

import asyncio
import json
from datetime import datetime

from loguru import logger

from config.settings import settings
from models.schemas import (
    Destination,
    DestinationRecommendation,
    PlanningState,
    TravelPlanState,
)
from prompts import (
    DESTINATION_RECOMMENDATION_SYSTEM_PROMPT,
    DESTINATION_RECOMMENDATION_USER_PROMPT,
)

from tools.web_search import search_destination_info

from .base_agent import BaseAgent

MOCK_DESTINATIONS: list[dict] = [
    {
        "city": "Shanghai",
        "country": "China",
        "description": "China's most cosmopolitan city — a dazzling mix of Art Deco heritage, neon-lit skyscrapers, and world-class dining. Highly foreigner-friendly with English signage throughout.",
        "best_season": "spring,autumn",
        "visa_required": False,
        "safety_score": 9.2,
        "cost_level": "medium",
        "highlights": ["The Bund waterfront", "Yu Garden", "Nanjing Road", "French Concession", "Xintiandi", "Shanghai Museum"],
        "traveler_tips": "Metro system has English signs. Alipay International and Visa/Mastercard widely accepted. Didi (ride-hailing) works with foreign cards.",
    },
    {
        "city": "Chengdu",
        "country": "China",
        "description": "Home of the giant panda and fiery Sichuan cuisine. A laid-back city with teahouse culture, ancient temples, and one of China's most exciting food scenes.",
        "best_season": "spring,autumn",
        "visa_required": False,
        "safety_score": 9.0,
        "cost_level": "low",
        "highlights": ["Giant Panda Breeding Base", "Jinli Ancient Street", "Wuhou Shrine", "Kuanzhai Alley", "Sichuan hotpot experience", "Leshan Giant Buddha (day trip)"],
        "traveler_tips": "Very affordable city. English less common than Shanghai — translation apps recommended. Cash still useful in local markets.",
    },
    {
        "city": "Guilin",
        "country": "China",
        "description": "The most iconic landscape in China — dramatic karst mountains, emerald rivers, and terraced rice fields. Unmissable for first-time visitors seeking natural beauty.",
        "best_season": "spring,autumn",
        "visa_required": False,
        "safety_score": 8.8,
        "cost_level": "low",
        "highlights": ["Li River cruise to Yangshuo", "Reed Flute Cave", "Longji Rice Terraces", "Elephant Trunk Hill", "West Street in Yangshuo", "Two Rivers Four Lakes"],
        "traveler_tips": "Best explored by river cruise. Yangshuo is very foreigner-friendly. Bring cash for rural areas — card acceptance limited outside main hotels.",
    },
    {
        "city": "Shenzhen",
        "country": "China",
        "description": "China's innovation capital — a 40-year-old city that transformed from a fishing village into a tech megacity. Ideal for modern architecture, shopping, and day trips to Hong Kong.",
        "best_season": "autumn,winter",
        "visa_required": False,
        "safety_score": 9.1,
        "cost_level": "medium",
        "highlights": ["OCT-LOFT creative park", "Dafen Oil Painting Village", "Shenzhen Bay Park", "Window of the World", "Huaqiangbei electronics market", "Ping'an Finance Centre"],
        "traveler_tips": "Most tech-forward city in China — Alipay and WeChat Pay everywhere. Metro is modern and fully bilingual. Easy border crossing to Hong Kong.",
    },
]


class DestinationAgent(BaseAgent):
    name = "DestinationAgent"

    async def execute(self, state: TravelPlanState) -> TravelPlanState:
        pref = state.preferences
        if pref is None:
            raise ValueError("缺少用户偏好")

        # 用户指定目的地时直接使用，跳过LLM推荐
        if pref.destination_city:
            dest = self._get_destination(pref.destination_city)
            state.destination_rec = DestinationRecommendation(
                destinations=[dest],
                selected=dest,
                reasoning=f"用户指定目的地: {dest.city}",
            )
            state.state = PlanningState.SEARCHING_PARALLEL
            logger.info(f"[{self.name}] 用户指定目的地: {dest.city}, {dest.country}")
            return state

        # 构建候选城市信息
        candidates_info = self._format_candidates()
        
        # 构建用户prompt
        user_prompt = DESTINATION_RECOMMENDATION_USER_PROMPT.format(
            departure_city=pref.departure_city,
            start_date=pref.start_date,
            end_date=pref.end_date,
            budget=pref.budget,
            travel_style=pref.travel_style.value,
            num_travelers=pref.num_travelers,
            interests=", ".join(pref.interests) if pref.interests else "无",
            candidates_info=candidates_info,
        )
        
        # 调用LLM进行推荐
        try:
            logger.info(f"[{self.name}] 调用LLM进行多维评分...")
            llm_response = await self.call_llm(user_prompt, DESTINATION_RECOMMENDATION_SYSTEM_PROMPT)
            
            # 解析LLM响应（JSON格式）
            result = self._parse_llm_response(llm_response)
            
            selected_city = result["selected"]
            reasoning = result["reasoning"]
            recommendations = result.get("recommendations", [])
            
            # 从Mock数据中找到对应的Destination对象
            selected_dest = self._get_destination(selected_city)
            top3_cities = [result["selected"]] + list(result.get("scores", {}).keys())[:2]
            top3_dests = [self._get_destination(city) for city in top3_cities if city != selected_city][:2]
            top3_dests = [selected_dest] + top3_dests
            
            state.destination_rec = DestinationRecommendation(
                destinations=top3_dests,
                selected=selected_dest,
                reasoning=reasoning,
            )
            state.state = PlanningState.SEARCHING_PARALLEL
            logger.info(f"[{self.name}] LLM推荐目的地: {selected_dest.city}, {selected_dest.country}")
            logger.info(f"[{self.name}] 推荐理由: {reasoning}")
            
        except Exception as e:
            logger.warning(f"[{self.name}] LLM调用失败，回退到规则评分: {e}")
            # 回退到规则评分
            state = await self._fallback_execute(state)
        
        return state

    async def _fallback_execute(self, state: TravelPlanState) -> TravelPlanState:
        """当LLM调用失败时使用规则评分，未知目的地则联网搜索"""
        pref = state.preferences
        if pref is None:
            raise ValueError("缺少用户偏好")

        # 提取用户的明确目的地偏好
        user_note = (pref.notes or "") + " " + " ".join(pref.interests or [])
        preferred_city = None
        preferred_country = None
        web_destination = None
        for d_data in MOCK_DESTINATIONS:
            city = d_data["city"]
            country = d_data["country"]
            if city in user_note or country in user_note:
                preferred_city = city
                preferred_country = country
                break

        # 如果用户指定的目的地不在知识库中，联网搜索
        if preferred_city:
            # 用户有明确偏好但知识库中有 → 正常评分
            pass
        else:
            # 尝试从用户输入中提取可能的新城市名
            # 仅用 notes，不包含自动填充的兴趣标签
            search_text = (pref.notes or "") if pref else ""
            import re as _re
            city_patterns = [
                r"(?:去|到|想[去要]|规划|推荐|安排|想去|我要去|准备去)\s*([一-鿿a-zA-Z]{2,4})(?=\s|，|,|。|$|\d|玩|旅|游|看|逛|吃|住|的|吧|吗|预算)",
                r"([一-鿿a-zA-Z]{2,4})(?=\s*(?:旅游|旅行|度假|游玩|几日|日游|之旅|之游))",
                r"(?:在|到)\s*([一-鿿a-zA-Z]{2,4})(?=\s|，|,|。|$|\d)",
            ]
            _stopwords = {"出发", "前往", "到这里", "在那个", "一个", "一下",
                          "几个", "哪个", "帮我", "推荐", "安排", "规划", "几天"}
            candidates = []
            for pat in city_patterns:
                for m in _re.finditer(pat, search_text):
                    c = m.group(1).strip()
                    if c not in _stopwords and len(c) >= 2:
                        candidates.append(c)
            if candidates:
                candidates.sort(key=len, reverse=True)
                candidate = candidates[0]
                # 检查是否在知识库中
                known = False
                for d_data in MOCK_DESTINATIONS:
                    if candidate == d_data["city"]:
                        known = True
                        break
                if not known:
                    # 联网搜索这个未知城市
                    logger.info(f"[{self.name}] 未知城市 '{candidate}'，启动联网搜索...")
                    web_result = await asyncio.to_thread(search_destination_info, candidate)
                    if web_result:
                        web_destination = web_result
                        preferred_city = web_result["city"]
                        preferred_country = web_result["country"]
                        logger.info(f"[{self.name}] 联网搜索成功: {web_result['city']}, {web_result['country']}")

        candidates_data = list(MOCK_DESTINATIONS)
        if web_destination:
            candidates_data.append(web_destination)

        scored = []
        for d_data in candidates_data:
            dest = Destination(**d_data)
            score = self._score_destination(dest, pref.budget, pref.travel_style.value, pref.start_date)
            if preferred_city and dest.city == preferred_city:
                score += 200
            elif dest.city in user_note or dest.country in user_note:
                score += 150
            scored.append((score, dest))

        scored.sort(key=lambda x: x[0], reverse=True)
        top3 = [d for _, d in scored[:3]]
        selected = top3[0]

        state.destination_rec = DestinationRecommendation(
            destinations=top3,
            selected=selected,
            reasoning=f"根据您 €{pref.budget} 的预算和 {pref.travel_style.value} 风格，推荐 {selected.city}",
        )
        state.state = PlanningState.SEARCHING_PARALLEL
        logger.info(f"[{self.name}] [FALLBACK] 推荐目的地: {selected.city}, {selected.country}")
        return state

    @staticmethod
    def _format_candidates() -> str:
        """格式化候选城市供LLM评估"""
        lines = []
        for i, d in enumerate(MOCK_DESTINATIONS, 1):
            lines.append(f"{i}. {d['city']}, {d['country']}")
            lines.append(f"   描述: {d['description']}")
            lines.append(f"   最佳季节: {d['best_season']}")
            lines.append(f"   需要签证: {'是' if d['visa_required'] else '否'}")
            lines.append(f"   安全评分: {d['safety_score']}/10")
            lines.append(f"   消费水平: {d['cost_level']}")
            lines.append(f"   特色: {', '.join(d['highlights'])}")
        return "\n".join(lines)

    @staticmethod
    def _parse_llm_response(response: str) -> dict:
        """解析LLM返回的JSON响应"""
        try:
            # 尝试直接解析JSON
            result = json.loads(response)
            return result
        except json.JSONDecodeError:
            # 如果LLM返回的不是有效JSON，尝试提取JSON部分
            import re
            match = re.search(r'\{.*\}', response, re.DOTALL)
            if match:
                return json.loads(match.group())
            raise ValueError(f"无法解析LLM响应: {response[:200]}")

    @staticmethod
    def _get_destination(city: str) -> Destination:
        """从Mock数据中获取Destination对象"""
        for d_data in MOCK_DESTINATIONS:
            if d_data["city"] == city:
                return Destination(**d_data)
        # 如果找不到，返回第一个
        return Destination(**MOCK_DESTINATIONS[0])

    @staticmethod
    def _score_destination(dest: Destination, budget: float, style: str, start_date: str) -> float:
        score = 0.0

        est_cost = settings.DESTINATION_COST_EUR.get(
            dest.cost_level,
            settings.DESTINATION_COST_EUR["medium"],
        )
        if budget >= est_cost:
            score += 30
        elif budget >= est_cost * 0.7:
            score += 15

        score += dest.safety_score * 3

        try:
            month = datetime.strptime(start_date, "%Y-%m-%d").month
        except (ValueError, TypeError):
            month = 6

        season_map = {12: "winter", 1: "winter", 2: "winter",
                      3: "spring", 4: "spring", 5: "spring",
                      6: "summer", 7: "summer", 8: "summer",
                      9: "autumn", 10: "autumn", 11: "autumn"}
        current_season = season_map.get(month, "summer")
        if current_season in dest.best_season:
            score += 20

        style_cost_pref = {"budget": "low", "comfort": "medium", "luxury": "high",
                           "adventure": "low", "cultural": "medium", "relaxation": "medium"}
        if style_cost_pref.get(style) == dest.cost_level:
            score += 15

        if not dest.visa_required:
            score += 10

        return score
