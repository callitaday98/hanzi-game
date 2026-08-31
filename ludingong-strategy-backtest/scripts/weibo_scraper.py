"""Weibo (微博) scraper for 挖地瓜的超级鹿鼎公 (UID 3962719063).

Goal: pull public weibo posts matching the task's keyword list (游戏仓/买卖/
交易记录/加仓/减仓/清仓/新开仓/持仓/分红/新城发展/电力/煤炭/银行/资源/红利),
save raw JSON/HTML, and queue trade-screenshot images for OCR.

NOT YET RUN END-TO-END: this sandbox's egress proxy blocks weibo.com and
m.weibo.cn entirely (see ../README.md). Treat this as a spec-complete draft
to run and debug in a networked environment, not as verified-working code.
Weibo's anti-scraping posture is stricter than Xueqiu's -- expect to need a
logged-in session cookie (not just a UA) even for public profile timelines,
and expect the mobile API's container-id scheme to require an initial page
fetch to resolve before pagination works.

Usage (once network access + cookie are available):
    python weibo_scraper.py --uid 3962719063 --out ../data/raw/weibo
"""
from __future__ import annotations

import argparse
from pathlib import Path

import requests

from common import load_credentials, polite_sleep, request_with_retry, save_raw, append_jsonl

KEYWORDS = [
    "游戏仓", "买卖", "交易记录", "加仓", "减仓", "清仓", "新开仓", "持仓",
    "分红", "新城发展", "电力", "煤炭", "银行", "资源", "红利",
]

MOBILE_CONTAINER_API = "https://m.weibo.cn/api/container/getIndex"
PROFILE_INFO_API = "https://m.weibo.cn/api/container/getIndex?type=uid&value={uid}"


def make_session(cfg: dict) -> requests.Session:
    wb = cfg["weibo"]
    s = requests.Session()
    s.headers.update(
        {
            "User-Agent": wb.get("user_agent", ""),
            "Cookie": wb.get("cookie", ""),
            "Referer": f"https://m.weibo.cn/u/{wb['uid']}",
        }
    )
    return s


def resolve_container_id(session: requests.Session, cfg: dict, uid: str) -> str:
    resp = request_with_retry(
        session, "GET", PROFILE_INFO_API.format(uid=uid), cfg
    )
    data = resp.json()
    save_raw("weibo", "profile_index.json", resp.text)
    tabs = data.get("data", {}).get("tabsInfo", {}).get("tabs", [])
    for tab in tabs:
        if tab.get("tab_type") == "weibo":
            return tab["containerid"]
    raise RuntimeError("Could not resolve weibo container_id for uid=%s" % uid)


def fetch_all_posts(session: requests.Session, cfg: dict, uid: str, out_dir: Path):
    container_id = resolve_container_id(session, cfg, uid)
    since_id = None
    matched = []
    page_num = 0

    while True:
        params = {"type": "uid", "value": uid, "containerid": container_id}
        if since_id:
            params["since_id"] = since_id
        resp = request_with_retry(session, "GET", MOBILE_CONTAINER_API, cfg, params=params)
        data = resp.json()
        page_num += 1
        save_raw("weibo", f"timeline_page_{page_num}.json", resp.text)

        cards = data.get("data", {}).get("cards", [])
        if not cards:
            break

        for card in cards:
            mblog = card.get("mblog")
            if not mblog:
                continue
            text = mblog.get("text", "")
            if any(k in text for k in KEYWORDS):
                matched.append(mblog)
                append_jsonl(
                    out_dir / "matched_posts.jsonl",
                    {
                        "id": mblog.get("id"),
                        "created_at": mblog.get("created_at"),
                        "source_url": f"https://weibo.com/{uid}/{mblog.get('bid')}",
                        "text_raw": text,
                        "pics": [p.get("large", {}).get("url") for p in mblog.get("pics", [])],
                    },
                )

        since_id = data.get("data", {}).get("cardlistInfo", {}).get("since_id")
        if not since_id:
            break
        polite_sleep(cfg)

    return matched


def download_images(session: requests.Session, cfg: dict, matched_posts: list):
    for post in matched_posts:
        for i, pic in enumerate(post.get("pics", [])):
            url = pic.get("large", {}).get("url") if isinstance(pic, dict) else pic
            if not url:
                continue
            resp = request_with_retry(session, "GET", url, cfg)
            fname = f"{post.get('id')}_{i}.jpg"
            save_raw("weibo/images", fname, resp.content)
            polite_sleep(cfg)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--uid", default="3962719063")
    parser.add_argument("--out", default="../data/raw/weibo")
    args = parser.parse_args()

    cfg = load_credentials()
    if not cfg["weibo"].get("cookie"):
        raise SystemExit(
            "config/credentials.yaml 缺少微博 Cookie，请先按 "
            "config/credentials.example.yaml 的说明填写。"
        )

    session = make_session(cfg)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    matched = fetch_all_posts(session, cfg, args.uid, out_dir)
    print(f"Matched {len(matched)} keyword-related weibo posts.")
    download_images(session, cfg, matched)


if __name__ == "__main__":
    main()
