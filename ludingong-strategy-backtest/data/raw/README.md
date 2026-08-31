# 原始数据 —— 当前为空

按设计，本目录应保存抓取到的原始 HTML、下载的持仓/交易截图、以及 OCR
原始输出文本。当前为空，因为本会话的执行环境无法访问 `xueqiu.com` /
`weibo.com`（详见项目根 `README.md`「环境限制」），`scripts/xueqiu_scraper.py`
和 `scripts/weibo_scraper.py` 尚未能在此环境中实际运行过。

子目录约定（供脚本使用，目前均为空）：
- `xueqiu/`：雪球帖子 JSON/HTML 与 `xueqiu/images/` 持仓截图原图
- `weibo/`：微博帖子 JSON 与 `weibo/images/` 交易/持仓截图原图
- `ocr_text/`：每张截图对应的 OCR 原始文本（任务书要求"OCR结果必须保留
  原始文本，不能只保留清洗结果"，所以清洗后的结构化数据和这里的原始文本
  是分开存放、一一对应的）
