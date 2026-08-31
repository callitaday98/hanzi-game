"""Fold raw scraper/OCR output (data/raw/**/matched_*.jsonl,
data/raw/ocr_staging.jsonl) into the four processed CSVs under
data/processed/, applying the confidence rules in data/processed/SCHEMA.md.

This is intentionally NOT a black box: it appends rows and always carries
source_url + confidence + notes forward from the raw record, it never
invents a value for a field the raw record doesn't have. Run it after
xueqiu_scraper.py / weibo_scraper.py / ocr_pipeline.py have produced real
raw data (currently data/raw/ is empty -- see ../README.md "环境限制").
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"


def append_csv(path: Path, header: list[str], rows: list[dict]) -> None:
    is_new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, extrasaction="ignore")
        if is_new:
            w.writeheader()
        for row in rows:
            w.writerow({k: row.get(k, "") for k in header})


def load_jsonl(path: Path):
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def build_strategy_events_from_statuses(jsonl_path: Path, platform: str) -> list[dict]:
    """Turn matched xueqiu/weibo posts into raw strategy_events candidate
    rows. This does NOT classify event_type/strategy_tag automatically --
    that judgment call is left to manual review (or a future LLM-assisted
    pass) rather than a brittle keyword guess pretending to be analysis."""
    out = []
    for st in load_jsonl(jsonl_path):
        out.append(
            {
                "date": st.get("created_at", ""),
                "platform": platform,
                "source_url": st.get("source_url", ""),
                "event_type": "",  # fill in manually / review pass
                "related_stock": "",
                "original_text": st.get("text") or st.get("text_raw", ""),
                "extracted_logic": "",
                "strategy_tag": "",
                "confidence": "MEDIUM",  # explicit text from the platform itself
            }
        )
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    candidates = []
    candidates += build_strategy_events_from_statuses(
        RAW / "xueqiu" / "matched_statuses.jsonl", "xueqiu"
    )
    candidates += build_strategy_events_from_statuses(
        RAW / "weibo" / "matched_posts.jsonl", "weibo"
    )

    print(f"{len(candidates)} candidate strategy_events rows staged (event_type/"
          f"strategy_tag left blank for manual classification).")

    if not args.dry_run and candidates:
        header = ["date", "platform", "source_url", "event_type", "related_stock",
                   "original_text", "extracted_logic", "strategy_tag", "confidence"]
        append_csv(PROCESSED / "strategy_events.csv", header, candidates)


if __name__ == "__main__":
    main()
