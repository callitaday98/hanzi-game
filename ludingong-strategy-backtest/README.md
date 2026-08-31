# 超级鹿鼎公 / 挖地瓜的超级鹿鼎公 —— 公开交易策略回溯项目

本目录用于回溯整理雪球用户「超级鹿鼎公」（UID `8790885129`）与微博用户
「挖地瓜的超级鹿鼎公」（UID `3962719063`）公开披露的"游戏仓"月度业绩、
持仓变化、买卖记录与交易逻辑，最终形成可分析数据集与总结报告。

**当前状态：第一阶段（2024–2026）初步侦察版（preliminary recon），仍未获得
真实抓取数据。** 详见下方"环境限制"。请先读完这一节再看数据。

---

## 一、环境限制（必须先读，2026-08-31 更新）

上一版本报告"出站网络被整体拦截（EGRESS_BLOCKED）"；本会话在用户把 Cloud
Environment 的 Network access 改为 **Full access** 后重新实测，结论更新如下：

### 1.1 沙箱出站网络本身已经打通

用 `curl` / Node `https` 模块（不经浏览器）直接访问，均拿到目标站点的**真实
响应**，不再是代理层的拦截错误：

| 目标 | 结果 |
|---|---|
| `https://xueqiu.com/u/8790885129`、`xueqiu.com/`（首页） | HTTP 200，但响应体是雪球自己的 **Aliyun WAF 反爬 JS 挑战页**（同一份 110310 字节的混淆 JS，站内所有路径包括 API 都返回这份页面） |
| `https://xueqiu.com/v4/statuses/user_timeline.json` 等雪球 API | HTTP 403 `Seek IP Blacklisted`（雪球对当前出口 IP 的 API 访问单独拉黑，与上面的 WAF 页是两套机制） |
| `https://m.weibo.cn/u/3962719063` | HTTP 302 → `visitor.passport.weibo.cn` 访客验证页（新浪访客系统） |
| `https://weibo.com/3962719063` | HTTP 302 → `passport.weibo.com/visitor/...`，同样是访客验证 |

也就是说：**用户改的 Full access 网络策略确实生效了**，容器不再被本环境的
出站代理无差别拦截 xueqiu.com / weibo.com。

### 1.2 但目标站点自身的反爬机制挡住了匿名/非浏览器访问

- **雪球**：全站（含 API）命中同一个 Aliyun WAF 挑战页，页面内嵌混淆 JS
  （`_waf_bd8ce2ce37` 等变量），必须由真实 JS 引擎执行一次才能换到放行
  Cookie；纯 HTTP 请求（curl/requests）无法解出。API 端点还叠加了独立的
  IP 黑名单（403），与是否带 Cookie 无关。
- **微博**：`m.weibo.cn` 与 `weibo.com` 的用户主页都会跳转到新浪"访客系统"
  （Sina Visitor System），其页面源码显示该流程会调用 `wbBotDetector` 做
  设备指纹识别，并且**把 `navigator.webdriver` 作为参数一起上报**——即该
  系统专门设计用来识别/拦截无头浏览器（headless browser），不只是拦截无
  Cookie 的普通请求。

### 1.3 本会话内 Playwright/Chromium 目前无法用于解决上述挑战

尝试用本环境预装的 Chromium（经 Playwright 驱动，走本会话的出站代理）
访问 xueqiu.com / weibo.cn，请求在 TLS 握手阶段被重置
（`net::ERR_CONNECTION_RESET`）。进一步测试排除了"站点专门拦截 Chromium"
的可能：对完全无关的 `example.com`、`wikipedia.org`、`cdnjs.cloudflare.com`
用同一个 Chromium 实例发起请求，**全部同样重置**；而用 Node 内置 `https`
模块（非 Chromium 网络栈）走同一条代理访问 xueqiu.com 则可以正常拿到（WAF
页的）200 响应。说明这是**本会话代理与 Chromium 网络栈的兼容性问题**，与
目标站点无关——目前没能在合理尝试范围内（禁用 HTTP/2、禁用 QUIC、忽略证书
错误等组合）解决,因此本会话现阶段**无法用浏览器自动化去执行雪球/微博的反
爬 JS 挑战**，即便挑战本身对真实浏览器通常是可解的。

### 1.4 结论与仍然需要的条件

网络策略变更本身是有效的，但**尚不足以让抓取流水线跑起来**。`scripts/`
下的抓取脚本（`xueqiu_scraper.py`、`weibo_scraper.py` 等）在当前环境下运行
会全部命中 WAF 挑战页 / 访客验证页 / IP 黑名单，拿不到任何真实结构化数据；
继续硬跑不会产出比上一版侦察版更多的一手事实。

要让流水线真正跑通，仍然需要以下至少一项：

1. **用户提供真实登录 Cookie**（雪球 + 微博，写入
   `config/credentials.yaml`，不进代码库）。已登录会话通常不会被匿名反爬
   网关拦截，纯 HTTP 请求带上完整 Cookie 字符串大概率可以跳过 WAF 挑战页
   和访客验证流程，直接拿到真实页面/API 响应——这是当前最可能可行、且不
   依赖修好 Chromium 的路径，值得优先尝试；或
2. **修复本会话 Chromium 经代理访问 HTTPS 站点的问题**（目前对任意站点都
   会重置，不是本项目可以单独解决的，需要环境层面排查代理与 Chromium 的
   TLS 兼容性）；或
3. 用户直接提供已导出的帖子 HTML / 截图文件，放入 `data/raw/`，本会话可
   在离线状态下做文本清洗、结构化和 OCR（本地 Tesseract OCR 能力已具备，
   缺的只是"下载"这一步）。

在以上条件满足之前，本项目不会再用 WebSearch 摘要拼凑新数据行——那类数据
即便标注 MEDIUM/LOW confidence，也无法验证到本人原文，价值有限；与其继续
补充无法核实的摘要，不如把这次的网络诊断结果如实记录下来，等待用户提供
Cookie 或环境层面的修复后，直接切换到真实抓取 + OCR 流水线。

---

## 二、目录结构

```
ludingong-strategy-backtest/
├── README.md                          本文件
├── config/
│   └── credentials.example.yaml       Cookie/凭证配置模板（真实凭证不入库）
├── scripts/
│   ├── xueqiu_scraper.py              雪球抓取脚本（待联网环境验证）
│   ├── weibo_scraper.py               微博抓取脚本（待联网环境验证）
│   ├── ocr_pipeline.py                持仓/交易截图 OCR 流水线
│   └── build_datasets.py              将 raw 数据清洗为 processed CSV
├── data/
│   ├── raw/                           原始 HTML / 截图 / OCR 原文（当前为空，见环境限制）
│   └── processed/                     四张核心 CSV
├── reports/                           四份分析报告（Phase 1 初稿）
└── charts/                            可视化图表（当前数据覆盖不足，见 charts/README.md）
```

## 三、数据可信度体系

严格按任务书要求区分"事实 / 推断 / 二手信息"，见每张 CSV 的 `confidence`
与 `evidence_type` 字段说明（`data/processed/SCHEMA.md`）。本阶段由于只能
拿到 WebSearch 摘要，**没有任何一条数据达到 HIGH confidence**——凡是本人
明确文字或交易截图的判断，本会话都无法独立验证原文，因此即便摘要文本疑似
"明确披露"，也最多标为 MEDIUM，并在 notes 中写明"未核实原文，来自搜索引擎
摘要"。

## 四、下一步

- Phase 1（2024–2026）：数据部分仍停留在上一版"WebSearch 摘要拼凑"的初步
  侦察版（`reports/` 下四份报告、`data/processed/` 下四张 CSV 均未变更）。
  本轮新增的是网络诊断（见"环境限制"1.1–1.4），确认了网络策略变更已生效，
  但雪球 WAF / 微博访客系统 / 本会话 Chromium-代理不兼容三个问题仍挡住了
  真实抓取，因此没有产出新的一手数据行，也没有重画 `charts/`。
- Phase 2（2020–2023）/ Phase 3（2015–2019）：尚未开始，等 Phase 1 真实
  抓取打通后再排期。
- **下一步真正的解锁点是登录 Cookie**：请把雪球和微博的完整登录 Cookie
  字符串填入 `config/credentials.yaml`（模板见
  `config/credentials.example.yaml`，该文件已在 `.gitignore` 中，不会被
  提交）。带真实 Cookie 的普通 HTTP 请求大概率可以跳过 WAF 挑战页和访客
  验证流程；一旦确认可行，本会话可以立即切换到真实抓取 + OCR 流水线，无需
  依赖修复 Chromium 的代理兼容性问题。
