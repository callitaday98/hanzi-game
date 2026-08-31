"""Xueqiu (雪球) scraper for 超级鹿鼎公 (UID 8790885129).

Goal: pull every status/post whose title matches "游戏仓YYYY年M月PS图" (and
related keywords: 持仓/加仓/减仓/清仓/新开仓), save raw HTML+JSON, and queue
any embedded holding-screenshot images for OCR.

NOT YET RUN END-TO-END: this sandbox's egress proxy blocks xueqiu.com
entirely (see ../README.md). Treat this as a spec-complete draft to run and
debug in a networked environment, not as verified-working code.

Usage (once network access + cookie are available):
    python xueqiu_scraper.py --uid 8790885129 --out ../data/raw/xueqiu
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import requests

from common import load_credentials, polite_sleep, request_with_retry, save_raw, append_jsonl

TITLE_KEYWORDS = ["游戏仓", "PS图", "持仓", "加仓", "减仓", "清仓", "新开仓"]
TITLE_PATTERN = re.compile(r"游戏仓(\d{4})年(\d{1,2})月.*(?:PS图|持仓)")

USER_TIMELINE_API = "https://xueqiu.com/v4/statuses/user_timeline.json"
USER_PAGE = "https://xueqiu.com/u/{uid}"


def make_session(cfg: dict) -> requests.Session:
    xq = cfg["xueqiu"]
    s = requests.Session()
    s.headers.update(
        {
            "User-Agent": xq.get("user_agent", ""),
            "Cookie": xq.get("cookie", ""),
            "Referer": USER_PAGE.format(uid=xq["uid"]),
        }
    )
    return s


def fetch_all_statuses(session: requests.Session, cfg: dict, uid: str, out_dir: Path):
    """Paginate through the user's public timeline. Xueqiu's timeline API
    takes a `page` param and returns `{"statuses": [...], "next_page": int}`
    roughly -- confirm exact shape against a live response once reachable,
    the API surface changes over time."""
    page = 1
    all_matched = []
    while True:
        params = {"user_id": uid, "page": page, "count": 20}
        resp = request_with_retry(session, "GET", USER_TIMELINE_API, cfg, params=params)
        data = resp.json()
        save_raw("xueqiu", f"timeline_page_{page}.json", resp.text)

        statuses = data.get("statuses", [])
        if not statuses:
            break

        for st in statuses:
            title = (st.get("title") or "") + (st.get("text") or "")
            if any(k in title for k in TITLE_KEYWORDS):
                all_matched.append(st)
                append_jsonl(
                    out_dir / "matched_statuses.jsonl",
                    {
                        "id": st.get("id"),
                        "created_at": st.get("created_at"),
                        "source_url": f"https://xueqiu.com/{uid}/{st.get('id')}",
                        "title": st.get("title"),
                        "text": st.get("text"),
                        "pics": st.get("pics", []),
                    },
                )

        page += 1
        polite_sleep(cfg)
        if page > data.get("maxPage", page):
            break

    return all_matched


def download_images(session: requests.Session, cfg: dict, matched_statuses: list):
    for st in matched_statuses:
        for pic in st.get("pics", []):
            url = pic.get("originUrl") or pic.get("url")
            if not url:
                continue
            resp = request_with_retry(session, "GET", url, cfg)
            fname = f"{st.get('id')}_{Path(url).name}"
            save_raw("xueqiu/images", fname, resp.content)
            polite_sleep(cfg)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--uid", default="8790885129")
    parser.add_argument("--out", default="../data/raw/xueqiu")
    args = parser.parse_args()

    cfg = load_credentials()
    if not cfg["xueqiu"].get("cookie"):
        raise SystemExit(
            "config/credentials.yaml 缺少雪球 Cookie，请先按 "
            "config/credentials.example.yaml 的说明填写。"
        )

    session = make_session(cfg)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    matched = fetch_all_statuses(session, cfg, args.uid, out_dir)
    print(f"Matched {len(matched)} 游戏仓-related statuses.")
    download_images(session, cfg, matched)


if __name__ == "__main__":
    main()
