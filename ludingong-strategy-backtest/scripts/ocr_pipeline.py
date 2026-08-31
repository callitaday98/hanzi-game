"""OCR pipeline for holding/trade screenshots downloaded by the scrapers.

Reads every image under data/raw/{xueqiu,weibo}/images/, runs OCR, and
writes:
  1. The RAW OCR text to data/raw/ocr_text/<image_stem>.txt (task requirement
     #4: "OCR结果必须保留原始文本，不能只保留清洗结果" -- never discard this).
  2. A best-effort structured parse (portfolio rows / trade rows) appended to
     a jsonl staging file for build_datasets.py to fold into the processed
     CSVs, tagged with confidence and needs_manual_review per task rules #5
     and #9.

Uses pytesseract (Tesseract OCR with chi_sim+eng) since it works fully
offline -- no cloud OCR API call, no data leaves the machine. Install with:
    apt-get install tesseract-ocr tesseract-ocr-chi-sim
    pip install pytesseract pillow

NOT YET RUN: there are no images in data/raw/ yet because the scrapers
haven't been able to run in this sandbox (see ../README.md). This script is
provided so the pipeline is ready the moment real screenshots land.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
OCR_TEXT_DIR = RAW_DIR / "ocr_text"

# A holdings-table row typically OCRs to something like:
#   600900  长江电力  10000  22.50  225000  8.3%  +15000  +7.1%
HOLDING_ROW_RE = re.compile(
    r"(?P<code>\d{5,6}(?:\.[A-Z]{2})?)\s+"
    r"(?P<name>[一-龥A-Za-z0-9]+)\s+"
    r"(?P<shares>[\d,]+)\s+"
    r"(?P<price>[\d.]+)\s+"
    r"(?P<market_value>[\d,]+)\s+"
    r"(?P<weight>[\d.]+)%"
)

TRADE_ROW_RE = re.compile(
    r"(?P<date>\d{4}[-/]\d{1,2}[-/]\d{1,2})\s+"
    r"(?P<code>\d{5,6}(?:\.[A-Z]{2})?)\s+"
    r"(?P<name>[一-龥A-Za-z0-9]+)\s+"
    r"(?P<action>买入|卖出)\s+"
    r"(?P<shares>[\d,]+)\s+"
    r"(?P<price>[\d.]+)"
)


def ocr_image(image_path: Path) -> str:
    import pytesseract
    from PIL import Image

    img = Image.open(image_path)
    return pytesseract.image_to_string(img, lang="chi_sim+eng")


def parse_holdings(raw_text: str, source_image: str) -> list[dict]:
    rows = []
    for m in HOLDING_ROW_RE.finditer(raw_text):
        rows.append(
            {
                "stock_code": m.group("code"),
                "stock_name": m.group("name"),
                "shares": m.group("shares").replace(",", ""),
                "price": m.group("price"),
                "market_value": m.group("market_value").replace(",", ""),
                "portfolio_weight_pct": m.group("weight"),
                "source_image": source_image,
                "confidence": "MEDIUM",
                "needs_manual_review": False,
            }
        )
    if not rows:
        rows.append(
            {
                "source_image": source_image,
                "confidence": "LOW",
                "needs_manual_review": True,
                "notes": "OCR did not match the expected holdings-table pattern; "
                "raw text preserved for manual review.",
            }
        )
    return rows


def parse_trades(raw_text: str, source_image: str) -> list[dict]:
    rows = []
    for m in TRADE_ROW_RE.finditer(raw_text):
        rows.append(
            {
                "trade_date_or_month": m.group("date"),
                "stock_code": m.group("code"),
                "stock_name": m.group("name"),
                "action": "buy" if m.group("action") == "买入" else "sell",
                "shares_change": m.group("shares").replace(",", ""),
                "estimated_price": m.group("price"),
                "evidence_type": "trade_screenshot",
                "confidence": "HIGH",
                "source_image": source_image,
                "needs_manual_review": False,
            }
        )
    if not rows:
        rows.append(
            {
                "source_image": source_image,
                "confidence": "LOW",
                "needs_manual_review": True,
                "notes": "OCR did not match the expected trade-row pattern; "
                "raw text preserved for manual review.",
            }
        )
    return rows


def process_all(images_glob: str, kind: str, out_jsonl: Path):
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    with open(out_jsonl, "a", encoding="utf-8") as out_f:
        for image_path in sorted(Path(".").glob(images_glob)):
            raw_text = ocr_image(image_path)

            OCR_TEXT_DIR.mkdir(parents=True, exist_ok=True)
            (OCR_TEXT_DIR / f"{image_path.stem}.txt").write_text(raw_text, encoding="utf-8")

            parser_fn = parse_holdings if kind == "holdings" else parse_trades
            for row in parser_fn(raw_text, str(image_path)):
                out_f.write(json.dumps(row, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--kind", choices=["holdings", "trades"], required=True)
    parser.add_argument(
        "--images-glob",
        default="data/raw/**/images/*.jpg",
        help="glob relative to project root, e.g. data/raw/xueqiu/images/*.jpg",
    )
    parser.add_argument("--out", default="data/raw/ocr_staging.jsonl")
    args = parser.parse_args()
    process_all(args.images_glob, args.kind, Path(args.out))


if __name__ == "__main__":
    main()
