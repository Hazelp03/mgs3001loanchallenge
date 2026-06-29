# GoChina 数据收集指南

本文档说明如何收集三层指标体系的数据，供队员参考。

---

## 一、漏斗过程指标（全自动，无需额外操作）

这部分数据已通过前端埋点自动收集，存储在后端 SQLite 数据库。

### 查看方式

后端启动后，用登录账号调用：

```
GET /api/analytics/summary
Authorization: Bearer <你的 JWT token>
```

返回的字段说明：

| 字段 | 含义 |
|------|------|
| `form_submit_rate` | 表单提交率（打开 Planner → 点 Generate） |
| `api_success_rate` | API 成功率（Generate → 有效行程） |
| `avg_latency_ms` | 生成延迟均值（毫秒） |
| `card_assist_rate` | Card Assist 启动率（Show to locals） |
| `view_route_rate` | View Route 点击率 |
| `plan_takeaway_rate` | **北极星**：Save 或 Export PDF 的比率 |
| `avg_time_on_page_s` | 结果页平均停留时长（秒） |
| `avg_budget_accuracy` | 预算匹配误差均值（0 = 完全准确，0.2 = 偏差20%） |

### 获取 JWT token 步骤

1. 在网页注册/登录账号
2. 打开浏览器开发者工具 → Application → Local Storage
3. 找到 `gochina_token` 字段，复制 token 值

---

## 二、UAT 问卷数据（用户填写后自动收集）

用户在结果页底部填写三个问题后自动提交，数据存到后端。

### 查看方式

```
GET /api/uat
Authorization: Bearer <你的 JWT token>
```

返回每条记录，字段：

| 字段 | 含义 |
|------|------|
| `satisfaction` | 总体满意度（1–5星） |
| `usability` | 实用性（yes / maybe / no） |
| `ai_quality` | AI 质量感知（1–5星） |
| `city` | 用户规划的目的地 |
| `trip_days` | 行程天数 |
| `budget_eur` | 用户预算（欧元） |
| `created_at` | 提交时间 |

### 汇总计算（手动，用 Excel/Numbers）

把返回的 JSON 粘贴到 Excel，计算：
- `satisfaction` 均值
- `ai_quality` 均值
- `usability` 的 yes / maybe / no 各占比

---

## 三、AI Evaluation 指标

### 3.1 Schema 合规率（自动）

从 `/api/analytics/summary` 读取：

```
Schema 合规率 = generation_success / (generation_success + generation_error)
```

字段 `generation_success` 和 `generation_error` 已在 summary 里直接给出。

### 3.2 预算匹配准确度（自动）

从 `/api/analytics/summary` 读取 `avg_budget_accuracy`。

公式：`|生成总价 − 用户预算| / 用户预算`

- 0.0 = 完全命中预算
- 0.1 = 偏差 10%
- 0.3 以上 = 偏差较大

### 3.3 兴趣匹配度（手动，需抽样评审）

**步骤：**
1. 从 UAT 数据里随机挑 5–10 条有具体 interests 的记录
2. 用同样的参数重新生成一次行程（或在 demo 期间记录实际结果）
3. 对照用户选择的 interests，检查每天的活动是否覆盖

**评分标准（每条案例打分）：**

| 分数 | 标准 |
|------|------|
| 2 | 活动明显符合所选 interests |
| 1 | 部分符合 |
| 0 | 完全无关 |

**汇总：** 总得分 / (案例数 × 2) = 兴趣匹配度（0–100%）

**分工建议：** 一人评，另一人复核，有分歧取均值。

### 3.4 幻觉率（手动，核查真实性）

**步骤：**
1. 从生成的行程里随机抽取 10–15 个景点/餐厅名称
2. 用高德地图搜索该名称 + 城市，看是否能找到真实地点
3. 找不到或名称明显捏造 → 标记为幻觉

**幻觉率 = 幻觉数 / 抽查总数**

**参考标准：**
- < 10%：可接受
- 10–20%：需要在 slides 里说明并解释原因
- > 20%：建议加 prompt 约束或换模型

**记录表模板：**

| 景点名称 | 城市 | 高德可搜到？ | 备注 |
|----------|------|-------------|------|
| 示例：外滩 | 上海 | ✓ | |
| 示例：XXX假景点 | 成都 | ✗ | 幻觉 |

---

## 四、数据收集时间线建议

| 阶段 | 时间 | 任务 |
|------|------|------|
| 用户测试 | 部署后 3–5 天 | 招募 5–10 人，让他们完整走一遍流程 |
| 数据导出 | 测试结束后 | 调用 API 导出漏斗 + UAT 数据 |
| 手动评审 | 同期 | 完成兴趣匹配度 + 幻觉率抽查 |
| 汇总 | Demo 前 1 天 | 整理数据填入 slides |

---

## 五、用户招募建议

- 人数：5–10 人，不需要太多
- 对象：有出行计划或对中国旅行感兴趣的人，不需要是技术背景
- 告知：让他们使用英文填写表单（系统目前为英文界面），正常使用即可，填完结果页底部的 Feedback 问卷
- 不需要告诉他们具体在测什么，避免影响行为

---

*最后更新：2026-06-29*
