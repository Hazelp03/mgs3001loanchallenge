"""
活动搜索工具 —— 模拟 Google Maps Places API / 大众点评 API。

在生产环境中，这里会对接 Google Places API / TripAdvisor API 等。
Mock 模式下返回各城市的景点、餐厅、体验活动数据。
"""

from __future__ import annotations

import random

from models.schemas import Activity


CITY_ACTIVITIES: dict[str, list[dict]] = {
    # ── 日本 ──
    "东京": [
        {"name": "浅草寺", "cat": "sightseeing", "price": 0, "hours": 2.0, "slot": "morning"},
        {"name": "筑地市场海鲜早餐", "cat": "food", "price": 200, "hours": 1.5, "slot": "morning"},
        {"name": "明治神宫", "cat": "sightseeing", "price": 0, "hours": 1.5, "slot": "morning"},
        {"name": "涩谷十字路口", "cat": "sightseeing", "price": 0, "hours": 0.5, "slot": "afternoon"},
        {"name": "teamLab数字艺术馆", "cat": "experience", "price": 250, "hours": 2.5, "slot": "afternoon"},
        {"name": "东京塔观景", "cat": "sightseeing", "price": 80, "hours": 1.5, "slot": "afternoon"},
        {"name": "新宿歌舞伎町", "cat": "experience", "price": 0, "hours": 2.0, "slot": "evening"},
        {"name": "居酒屋体验", "cat": "food", "price": 300, "hours": 2.0, "slot": "evening"},
        {"name": "秋叶原动漫街", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "和服体验", "cat": "experience", "price": 400, "hours": 3.0, "slot": "morning"},
    ],
    "大阪": [
        {"name": "大阪城天守阁", "cat": "sightseeing", "price": 35, "hours": 2.5, "slot": "morning"},
        {"name": "道顿堀美食街", "cat": "food", "price": 150, "hours": 2.0, "slot": "evening"},
        {"name": "日本环球影城", "cat": "experience", "price": 450, "hours": 8.0, "slot": "morning"},
        {"name": "黑门市场", "cat": "food", "price": 100, "hours": 1.5, "slot": "morning"},
        {"name": "心斋桥购物", "cat": "experience", "price": 0, "hours": 2.5, "slot": "afternoon"},
        {"name": "通天阁", "cat": "sightseeing", "price": 40, "hours": 1.0, "slot": "afternoon"},
        {"name": "大阪烧DIY", "cat": "food", "price": 120, "hours": 1.5, "slot": "evening"},
    ],
    "京都": [
        {"name": "金阁寺", "cat": "sightseeing", "price": 25, "hours": 1.5, "slot": "morning"},
        {"name": "伏见稻荷大社", "cat": "sightseeing", "price": 0, "hours": 2.5, "slot": "morning"},
        {"name": "岚山竹林漫步", "cat": "sightseeing", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "茶道体验", "cat": "experience", "price": 200, "hours": 1.5, "slot": "afternoon"},
        {"name": "祇园花见小路", "cat": "experience", "price": 0, "hours": 1.5, "slot": "evening"},
        {"name": "怀石料理", "cat": "food", "price": 500, "hours": 2.0, "slot": "evening"},
        {"name": "锦市场", "cat": "food", "price": 100, "hours": 1.5, "slot": "morning"},
    ],
    "北海道": [
        {"name": "富良野薰衣草花田", "cat": "sightseeing", "price": 0, "hours": 3.0, "slot": "morning"},
        {"name": "登别地狱谷温泉", "cat": "experience", "price": 150, "hours": 2.0, "slot": "afternoon"},
        {"name": "札幌拉面共和国", "cat": "food", "price": 80, "hours": 1.0, "slot": "afternoon"},
        {"name": "函馆山百万夜景", "cat": "sightseeing", "price": 60, "hours": 1.5, "slot": "evening"},
        {"name": "小樽运河散步", "cat": "sightseeing", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "雪地摩托", "cat": "experience", "price": 500, "hours": 2.0, "slot": "morning"},
    ],
    # ── 韩国 ──
    "首尔": [
        {"name": "景福宫", "cat": "sightseeing", "price": 15, "hours": 2.0, "slot": "morning"},
        {"name": "明洞购物街", "cat": "experience", "price": 0, "hours": 2.5, "slot": "afternoon"},
        {"name": "北村韩屋村", "cat": "sightseeing", "price": 0, "hours": 1.5, "slot": "afternoon"},
        {"name": "南山首尔塔", "cat": "sightseeing", "price": 50, "hours": 1.5, "slot": "evening"},
        {"name": "韩式BBQ", "cat": "food", "price": 200, "hours": 1.5, "slot": "evening"},
        {"name": "梨花女子大学", "cat": "sightseeing", "price": 0, "hours": 1.0, "slot": "afternoon"},
        {"name": "弘大夜生活", "cat": "experience", "price": 100, "hours": 3.0, "slot": "evening"},
    ],
    "济州岛": [
        {"name": "城山日出峰", "cat": "sightseeing", "price": 10, "hours": 3.0, "slot": "morning"},
        {"name": "汉拿山徒步", "cat": "experience", "price": 0, "hours": 6.0, "slot": "morning"},
        {"name": "柱状节理带", "cat": "sightseeing", "price": 0, "hours": 1.0, "slot": "afternoon"},
        {"name": "海鲜锅", "cat": "food", "price": 150, "hours": 1.5, "slot": "evening"},
        {"name": "泰迪熊博物馆", "cat": "sightseeing", "price": 50, "hours": 1.5, "slot": "afternoon"},
    ],
    # ── 台港 ──
    "台北": [
        {"name": "台北101观景台", "cat": "sightseeing", "price": 120, "hours": 1.5, "slot": "afternoon"},
        {"name": "故宫博物院", "cat": "sightseeing", "price": 80, "hours": 3.0, "slot": "morning"},
        {"name": "士林夜市", "cat": "food", "price": 100, "hours": 2.0, "slot": "evening"},
        {"name": "九份老街", "cat": "sightseeing", "price": 0, "hours": 3.0, "slot": "afternoon"},
        {"name": "西门町购物", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "永康街牛肉面", "cat": "food", "price": 60, "hours": 1.0, "slot": "afternoon"},
    ],
    "香港": [
        {"name": "维多利亚港夜景", "cat": "sightseeing", "price": 0, "hours": 1.0, "slot": "evening"},
        {"name": "太平山顶", "cat": "sightseeing", "price": 80, "hours": 2.5, "slot": "afternoon"},
        {"name": "迪士尼乐园", "cat": "experience", "price": 500, "hours": 8.0, "slot": "morning"},
        {"name": "旺角夜市", "cat": "food", "price": 150, "hours": 2.0, "slot": "evening"},
        {"name": "天星小轮", "cat": "experience", "price": 3, "hours": 0.5, "slot": "afternoon"},
        {"name": "兰桂坊夜生活", "cat": "experience", "price": 200, "hours": 2.5, "slot": "evening"},
    ],
    # ── 东南亚 ──
    "曼谷": [
        {"name": "大皇宫", "cat": "sightseeing", "price": 35, "hours": 2.5, "slot": "morning"},
        {"name": "卧佛寺", "cat": "sightseeing", "price": 15, "hours": 1.5, "slot": "morning"},
        {"name": "水上市场", "cat": "experience", "price": 80, "hours": 3.0, "slot": "morning"},
        {"name": "暹罗广场购物", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "泰式按摩", "cat": "experience", "price": 120, "hours": 2.0, "slot": "afternoon"},
        {"name": "考山路小吃", "cat": "food", "price": 60, "hours": 2.0, "slot": "evening"},
        {"name": "湄南河夜游", "cat": "experience", "price": 200, "hours": 2.0, "slot": "evening"},
    ],
    "清迈": [
        {"name": "双龙寺", "cat": "sightseeing", "price": 10, "hours": 2.0, "slot": "morning"},
        {"name": "古城寺庙巡礼", "cat": "sightseeing", "price": 0, "hours": 3.0, "slot": "morning"},
        {"name": "泰式烹饪课", "cat": "experience", "price": 150, "hours": 3.0, "slot": "afternoon"},
        {"name": "夜间动物园", "cat": "experience", "price": 100, "hours": 2.5, "slot": "evening"},
        {"name": "周末夜市", "cat": "food", "price": 80, "hours": 2.0, "slot": "evening"},
        {"name": "大象保护营", "cat": "experience", "price": 300, "hours": 4.0, "slot": "morning"},
    ],
    "普吉岛": [
        {"name": "皮皮岛一日游", "cat": "experience", "price": 300, "hours": 8.0, "slot": "morning"},
        {"name": "攀牙湾独木舟", "cat": "experience", "price": 250, "hours": 4.0, "slot": "morning"},
        {"name": "芭东海滩", "cat": "sightseeing", "price": 0, "hours": 3.0, "slot": "afternoon"},
        {"name": "泰式海鲜大餐", "cat": "food", "price": 200, "hours": 1.5, "slot": "evening"},
        {"name": "幻多奇乐园", "cat": "experience", "price": 180, "hours": 4.0, "slot": "evening"},
        {"name": "浮潜体验", "cat": "experience", "price": 150, "hours": 3.0, "slot": "morning"},
    ],
    "新加坡": [
        {"name": "滨海湾花园", "cat": "sightseeing", "price": 100, "hours": 3.0, "slot": "morning"},
        {"name": "环球影城", "cat": "experience", "price": 350, "hours": 7.0, "slot": "morning"},
        {"name": "鱼尾狮公园", "cat": "sightseeing", "price": 0, "hours": 0.5, "slot": "afternoon"},
        {"name": "牛车水美食", "cat": "food", "price": 80, "hours": 1.5, "slot": "afternoon"},
        {"name": "克拉码头夜生活", "cat": "experience", "price": 150, "hours": 2.5, "slot": "evening"},
        {"name": "乌节路购物", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
    ],
    "巴厘岛": [
        {"name": "海神庙", "cat": "sightseeing", "price": 20, "hours": 2.0, "slot": "afternoon"},
        {"name": "乌布皇宫", "cat": "sightseeing", "price": 0, "hours": 1.0, "slot": "morning"},
        {"name": "德格拉朗梯田", "cat": "sightseeing", "price": 10, "hours": 2.0, "slot": "morning"},
        {"name": "巴厘岛SPA", "cat": "experience", "price": 200, "hours": 2.0, "slot": "afternoon"},
        {"name": "金巴兰海鲜BBQ", "cat": "food", "price": 180, "hours": 2.0, "slot": "evening"},
        {"name": "库塔冲浪课程", "cat": "experience", "price": 150, "hours": 2.5, "slot": "morning"},
    ],
    "吉隆坡": [
        {"name": "双子塔", "cat": "sightseeing", "price": 50, "hours": 1.5, "slot": "morning"},
        {"name": "黑风洞", "cat": "sightseeing", "price": 0, "hours": 2.5, "slot": "morning"},
        {"name": "茨厂街美食", "cat": "food", "price": 60, "hours": 1.5, "slot": "afternoon"},
        {"name": "云顶高原", "cat": "experience", "price": 80, "hours": 5.0, "slot": "morning"},
        {"name": "武吉免登购物", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
    ],
    "河内": [
        {"name": "还剑湖晨练", "cat": "sightseeing", "price": 0, "hours": 1.0, "slot": "morning"},
        {"name": "下龙湾一日游", "cat": "experience", "price": 200, "hours": 8.0, "slot": "morning"},
        {"name": "三十六行街", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "越南河粉午餐", "cat": "food", "price": 30, "hours": 0.5, "slot": "afternoon"},
        {"name": "鸡蛋咖啡", "cat": "food", "price": 15, "hours": 0.5, "slot": "afternoon"},
        {"name": "河内大教堂", "cat": "sightseeing", "price": 0, "hours": 0.5, "slot": "evening"},
    ],
    "岘港": [
        {"name": "巴拿山金桥", "cat": "sightseeing", "price": 120, "hours": 4.0, "slot": "morning"},
        {"name": "美溪海滩", "cat": "sightseeing", "price": 0, "hours": 2.5, "slot": "afternoon"},
        {"name": "会安古镇灯笼之夜", "cat": "experience", "price": 50, "hours": 2.5, "slot": "evening"},
        {"name": "海鲜大排档", "cat": "food", "price": 100, "hours": 1.5, "slot": "evening"},
        {"name": "山茶半岛骑行", "cat": "experience", "price": 30, "hours": 3.0, "slot": "morning"},
    ],
    # ── 南亚 ──
    "马尔代夫": [
        {"name": "浮潜探索珊瑚礁", "cat": "experience", "price": 200, "hours": 2.5, "slot": "morning"},
        {"name": "日落海豚巡航", "cat": "experience", "price": 250, "hours": 2.0, "slot": "evening"},
        {"name": "水上别墅私人晚餐", "cat": "food", "price": 500, "hours": 2.0, "slot": "evening"},
        {"name": "深潜体验", "cat": "experience", "price": 350, "hours": 3.0, "slot": "morning"},
        {"name": "无人岛野餐", "cat": "experience", "price": 300, "hours": 4.0, "slot": "afternoon"},
    ],
    # ── 中东 ──
    "迪拜": [
        {"name": "哈利法塔顶层观景", "cat": "sightseeing", "price": 250, "hours": 1.5, "slot": "morning"},
        {"name": "迪拜购物中心", "cat": "experience", "price": 0, "hours": 3.0, "slot": "afternoon"},
        {"name": "沙漠冲沙", "cat": "experience", "price": 300, "hours": 4.0, "slot": "afternoon"},
        {"name": "棕榈岛跳伞", "cat": "experience", "price": 800, "hours": 2.5, "slot": "morning"},
        {"name": "阿拉伯烧烤", "cat": "food", "price": 250, "hours": 2.0, "slot": "evening"},
        {"name": "黄金市场", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
    ],
    "伊斯坦布尔": [
        {"name": "蓝色清真寺", "cat": "sightseeing", "price": 0, "hours": 1.5, "slot": "morning"},
        {"name": "圣索菲亚大教堂", "cat": "sightseeing", "price": 60, "hours": 2.0, "slot": "morning"},
        {"name": "博斯普鲁斯海峡游船", "cat": "experience", "price": 80, "hours": 2.5, "slot": "afternoon"},
        {"name": "大巴扎购物", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "土耳其烤肉", "cat": "food", "price": 50, "hours": 1.0, "slot": "evening"},
        {"name": "土耳其浴", "cat": "experience", "price": 150, "hours": 1.5, "slot": "evening"},
    ],
    # ── 欧洲 ──
    "巴黎": [
        {"name": "埃菲尔铁塔登顶", "cat": "sightseeing", "price": 150, "hours": 2.5, "slot": "morning"},
        {"name": "卢浮宫", "cat": "sightseeing", "price": 80, "hours": 4.0, "slot": "morning"},
        {"name": "塞纳河游船", "cat": "experience", "price": 80, "hours": 1.5, "slot": "afternoon"},
        {"name": "蒙马特高地", "cat": "sightseeing", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "法式大餐", "cat": "food", "price": 350, "hours": 2.5, "slot": "evening"},
        {"name": "香榭丽舍购物", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
    ],
    "伦敦": [
        {"name": "大英博物馆", "cat": "sightseeing", "price": 0, "hours": 3.5, "slot": "morning"},
        {"name": "伦敦塔桥", "cat": "sightseeing", "price": 70, "hours": 1.5, "slot": "morning"},
        {"name": "白金汉宫换岗", "cat": "experience", "price": 0, "hours": 1.0, "slot": "morning"},
        {"name": "英式下午茶", "cat": "food", "price": 200, "hours": 1.5, "slot": "afternoon"},
        {"name": "伦敦眼", "cat": "sightseeing", "price": 150, "hours": 0.5, "slot": "afternoon"},
        {"name": "西区音乐剧", "cat": "experience", "price": 400, "hours": 2.5, "slot": "evening"},
    ],
    "罗马": [
        {"name": "罗马斗兽场", "cat": "sightseeing", "price": 60, "hours": 2.5, "slot": "morning"},
        {"name": "梵蒂冈博物馆", "cat": "sightseeing", "price": 80, "hours": 3.5, "slot": "morning"},
        {"name": "许愿池", "cat": "sightseeing", "price": 0, "hours": 0.5, "slot": "afternoon"},
        {"name": "意大利面烹饪课", "cat": "experience", "price": 180, "hours": 2.5, "slot": "afternoon"},
        {"name": "意式冰淇淋之旅", "cat": "food", "price": 50, "hours": 1.0, "slot": "afternoon"},
        {"name": "特拉斯提弗列晚餐", "cat": "food", "price": 200, "hours": 2.0, "slot": "evening"},
    ],
    "巴塞罗那": [
        {"name": "圣家堂", "cat": "sightseeing", "price": 120, "hours": 2.5, "slot": "morning"},
        {"name": "奎尔公园", "cat": "sightseeing", "price": 60, "hours": 2.0, "slot": "morning"},
        {"name": "兰布拉大道", "cat": "experience", "price": 0, "hours": 1.5, "slot": "afternoon"},
        {"name": "巴塞罗那海滩", "cat": "sightseeing", "price": 0, "hours": 2.5, "slot": "afternoon"},
        {"name": "西班牙小吃Tapas之旅", "cat": "food", "price": 120, "hours": 2.0, "slot": "evening"},
        {"name": "弗拉门戈表演", "cat": "experience", "price": 200, "hours": 1.5, "slot": "evening"},
    ],
    "布拉格": [
        {"name": "查理大桥漫步", "cat": "sightseeing", "price": 0, "hours": 1.0, "slot": "morning"},
        {"name": "布拉格城堡", "cat": "sightseeing", "price": 60, "hours": 3.0, "slot": "morning"},
        {"name": "老城广场天文钟", "cat": "sightseeing", "price": 0, "hours": 0.5, "slot": "afternoon"},
        {"name": "捷克啤酒体验", "cat": "food", "price": 80, "hours": 1.5, "slot": "evening"},
        {"name": "伏尔塔瓦河游船", "cat": "experience", "price": 80, "hours": 1.5, "slot": "afternoon"},
    ],
    "圣托里尼": [
        {"name": "伊亚日落", "cat": "sightseeing", "price": 0, "hours": 1.5, "slot": "evening"},
        {"name": "蓝顶教堂巡礼", "cat": "sightseeing", "price": 0, "hours": 2.0, "slot": "morning"},
        {"name": "红沙滩", "cat": "sightseeing", "price": 0, "hours": 2.5, "slot": "afternoon"},
        {"name": "葡萄酒品鉴", "cat": "food", "price": 150, "hours": 2.0, "slot": "afternoon"},
        {"name": "火山岛游船", "cat": "experience", "price": 180, "hours": 4.0, "slot": "morning"},
        {"name": "海边希腊晚餐", "cat": "food", "price": 200, "hours": 2.0, "slot": "evening"},
    ],
    "阿姆斯特丹": [
        {"name": "梵高博物馆", "cat": "sightseeing", "price": 100, "hours": 2.5, "slot": "morning"},
        {"name": "安妮之家", "cat": "sightseeing", "price": 60, "hours": 1.5, "slot": "morning"},
        {"name": "运河游船", "cat": "experience", "price": 80, "hours": 1.5, "slot": "afternoon"},
        {"name": "荷兰奶酪品鉴", "cat": "food", "price": 60, "hours": 1.0, "slot": "afternoon"},
        {"name": "郁金香公园", "cat": "sightseeing", "price": 80, "hours": 3.0, "slot": "morning"},
    ],
    "维也纳": [
        {"name": "美泉宫", "cat": "sightseeing", "price": 80, "hours": 3.0, "slot": "morning"},
        {"name": "金色大厅音乐会", "cat": "experience", "price": 300, "hours": 2.0, "slot": "evening"},
        {"name": "霍夫堡宫", "cat": "sightseeing", "price": 60, "hours": 2.5, "slot": "afternoon"},
        {"name": "萨赫蛋糕品尝", "cat": "food", "price": 50, "hours": 0.5, "slot": "afternoon"},
        {"name": "维也纳咖啡馆文化", "cat": "food", "price": 40, "hours": 1.5, "slot": "afternoon"},
    ],
    "苏黎世": [
        {"name": "苏黎世湖游船", "cat": "experience", "price": 60, "hours": 2.0, "slot": "morning"},
        {"name": "班霍夫大街购物", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "瑞士巧克力工坊", "cat": "food", "price": 100, "hours": 1.5, "slot": "afternoon"},
        {"name": "于特利贝格远足", "cat": "sightseeing", "price": 0, "hours": 3.0, "slot": "morning"},
        {"name": "瑞士奶酪火锅", "cat": "food", "price": 150, "hours": 1.5, "slot": "evening"},
    ],
    # ── 北美 ──
    "纽约": [
        {"name": "自由女神像", "cat": "sightseeing", "price": 100, "hours": 4.0, "slot": "morning"},
        {"name": "大都会博物馆", "cat": "sightseeing", "price": 120, "hours": 4.0, "slot": "morning"},
        {"name": "时代广场", "cat": "sightseeing", "price": 0, "hours": 1.0, "slot": "evening"},
        {"name": "百老汇音乐剧", "cat": "experience", "price": 500, "hours": 2.5, "slot": "evening"},
        {"name": "中央公园骑行", "cat": "experience", "price": 50, "hours": 2.0, "slot": "afternoon"},
        {"name": "纽约披萨之旅", "cat": "food", "price": 80, "hours": 1.5, "slot": "afternoon"},
    ],
    "洛杉矶": [
        {"name": "好莱坞星光大道", "cat": "sightseeing", "price": 0, "hours": 1.5, "slot": "morning"},
        {"name": "环球影城", "cat": "experience", "price": 500, "hours": 7.0, "slot": "morning"},
        {"name": "圣莫尼卡海滩", "cat": "sightseeing", "price": 0, "hours": 2.5, "slot": "afternoon"},
        {"name": "格里菲斯天文台日落", "cat": "sightseeing", "price": 0, "hours": 1.5, "slot": "evening"},
        {"name": "加州墨西哥菜", "cat": "food", "price": 100, "hours": 1.0, "slot": "evening"},
        {"name": "比弗利山庄游览", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
    ],
    # ── 大洋洲 ──
    "悉尼": [
        {"name": "悉尼歌剧院", "cat": "sightseeing", "price": 120, "hours": 2.0, "slot": "morning"},
        {"name": "海港大桥攀登", "cat": "experience", "price": 600, "hours": 3.5, "slot": "morning"},
        {"name": "邦迪海滩", "cat": "sightseeing", "price": 0, "hours": 2.5, "slot": "afternoon"},
        {"name": "岩石区美食之旅", "cat": "food", "price": 150, "hours": 2.0, "slot": "afternoon"},
        {"name": "达令港夜景", "cat": "sightseeing", "price": 0, "hours": 1.5, "slot": "evening"},
        {"name": "蓝山国家公园", "cat": "experience", "price": 80, "hours": 6.0, "slot": "morning"},
    ],
    "墨尔本": [
        {"name": "大洋路十二门徒", "cat": "sightseeing", "price": 100, "hours": 8.0, "slot": "morning"},
        {"name": "联邦广场", "cat": "sightseeing", "price": 0, "hours": 1.0, "slot": "afternoon"},
        {"name": "霍西尔巷涂鸦街", "cat": "sightseeing", "price": 0, "hours": 1.0, "slot": "afternoon"},
        {"name": "墨尔本咖啡文化", "cat": "food", "price": 30, "hours": 0.5, "slot": "morning"},
        {"name": "维多利亚女王市场", "cat": "food", "price": 80, "hours": 2.0, "slot": "morning"},
        {"name": "企鹅岛", "cat": "experience", "price": 150, "hours": 5.0, "slot": "afternoon"},
    ],
    # ── 非洲 ──
    "开罗": [
        {"name": "吉萨金字塔", "cat": "sightseeing", "price": 120, "hours": 3.5, "slot": "morning"},
        {"name": "埃及博物馆", "cat": "sightseeing", "price": 100, "hours": 3.0, "slot": "afternoon"},
        {"name": "狮身人面像", "cat": "sightseeing", "price": 0, "hours": 1.0, "slot": "morning"},
        {"name": "哈利利市场", "cat": "experience", "price": 0, "hours": 2.0, "slot": "evening"},
        {"name": "尼罗河晚餐游船", "cat": "experience", "price": 180, "hours": 2.5, "slot": "evening"},
        {"name": "埃及烤肉", "cat": "food", "price": 80, "hours": 1.0, "slot": "evening"},
    ],
    "default": [
        {"name": "城市地标", "cat": "sightseeing", "price": 0, "hours": 2.0, "slot": "morning"},
        {"name": "当地博物馆", "cat": "sightseeing", "price": 80, "hours": 2.5, "slot": "morning"},
        {"name": "特色午餐", "cat": "food", "price": 150, "hours": 1.5, "slot": "afternoon"},
        {"name": "老城区漫步", "cat": "sightseeing", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "日落观景点", "cat": "sightseeing", "price": 50, "hours": 1.0, "slot": "evening"},
        {"name": "当地夜市", "cat": "food", "price": 100, "hours": 2.0, "slot": "evening"},
        {"name": "特色表演", "cat": "experience", "price": 200, "hours": 2.0, "slot": "evening"},
        {"name": "城市地标打卡", "cat": "sightseeing", "price": 30, "hours": 1.5, "slot": "afternoon"},
    ],
}


def search_activities(city: str, interests: list[str] | None = None) -> list[Activity]:
    """搜索目的地活动（Mock 实现 + 联网搜索）。"""
    templates = CITY_ACTIVITIES.get(city)

    # 知识库没有该城市，尝试联网搜索
    if templates is None:
        try:
            from .web_search import search_activities_for_city
            web_results = search_activities_for_city(city)
            if web_results:
                CITY_ACTIVITIES[city] = web_results
                templates = web_results
                from loguru import logger
                logger.info(f"[ActivitySearch] 联网搜索活动成功: {city} ({len(web_results)}个)")
        except Exception:
            pass

    if templates is None:
        templates = CITY_ACTIVITIES["default"]
    interests = interests or []

    results: list[Activity] = []
    for tmpl in templates:
        bonus = sum(1 for tag in interests if tag.lower() in tmpl["name"].lower())
        rating = round(random.uniform(7.5, 9.5) + bonus * 0.3, 1)
        results.append(Activity(
            name=tmpl["name"],
            category=tmpl["cat"],
            location=city,
            duration_hours=tmpl["hours"],
            price=float(tmpl["price"]),
            rating=min(rating, 10.0),
            description=f"{city} - {tmpl['name']}",
            time_slot=tmpl["slot"],
        ))

    return results
