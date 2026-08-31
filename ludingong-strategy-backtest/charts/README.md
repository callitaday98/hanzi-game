# 图表 —— 当前未生成

任务书要求的六张图表（`cumulative_nav.png`、`annual_return_vs_index.png`、
`monthly_return_heatmap.png`、`sector_exposure_over_time.png`、
`top_holdings_timeline.png`、`inferred_trades_timeline.png`）**本阶段故意
未生成**。

原因：`data/processed/` 目前只有 1 条月度业绩记录、7 条持仓记录（且多数
缺市值/股数）、0 条交易记录。用这种数据量画"累计净值曲线""年度收益对比""
月度收益热力图""行业暴露时序""十大持仓时间线""交易时间线"，产出的图表
只会是编造出来的插值曲线，而不是真实数据的可视化——这违反任务书"不允许
把推断当事实"的明确要求，所以选择不生成、而不是生成误导性图表。

## 生成条件

一旦 `data/processed/monthly_performance.csv`、`monthly_holdings.csv`、
`inferred_trades.csv` 积累到至少 12 个月的连续数据，运行：

```
python scripts/make_charts.py   # 待补：目前尚未编写，因为没有数据可画
```

届时会補上对应脚本。当前不预先写"空跑"的画图脚本，避免造成"已经具备完整
可视化能力，只差数据"这种误导性印象——实际上瓶颈完全在数据获取端
（网络访问），不在可视化端。
