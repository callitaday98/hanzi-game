# CSV 字段与置信度规则

四张表严格按任务书字段定义。以下规则适用于全部四张表。

## confidence（置信度）

- **HIGH**：本人在雪球/微博原文中明确写出"买入/卖出/清仓/加仓/减仓"，或交易
  截图清楚显示买卖方向、数量、价格 —— 且本会话已核实过原文/截图本身。
- **MEDIUM**：相邻两月持仓数量变化明显、可推断加减仓，但未见明确交易截图或
  文字说明；或数字来自搜索引擎摘要、疑似准确复述了原帖内容但未核实原文。
- **LOW**：第三方整理/评论区猜测；仅有仓位比例变化、无法排除股价波动/分红
  影响；OCR不清楚或截图不完整；或数据来自搜索引擎摘要且存在多方数字冲突、
  无法交叉验证。

**本阶段（Phase 1 侦察版）说明**：由于本会话无法直接抓取 xueqiu.com /
weibo.com（见项目根 README「环境限制」），**没有任何一条数据达到真正的
HIGH** —— 即使摘要文本疑似是本人原话，也因未核实原文页面/截图，最高只标
MEDIUM，并在 notes 注明"未核实原文，来自搜索引擎摘要，needs_manual_review"。

## evidence_type / source_platform

- `source_platform`：`xueqiu` / `weibo` / `third_party`（第三方转载或分析文章）
- `evidence_type`（inferred_trades.csv）：`explicit_text` / `trade_screenshot` /
  `holding_change` / `third_party_summary` / `inference`
  - 本阶段几乎全部数据的 evidence_type 应为 `third_party_summary`，因为拿到
    的是搜索引擎对原帖/转载文的摘要，而非原帖本身。

## 必须保留的字段

- `source_url`：原始链接，永远保留，即使无法访问验证。
- `notes`：必须说明数据是如何获得的（例如"WebSearch 摘要，未核实原文"），
  以及是否 `needs_manual_review`。

## 三层来源区分（任务书第十条要求）

报告中所有结论必须归入以下三类之一：
1. **他本人明确披露**（本会话尚未能核实到此级别）
2. **从月度持仓变化推断**（本会话尚未拿到连续月度持仓，无法做此推断）
3. **第三方整理或二手信息**（本阶段全部数据属于此类）
