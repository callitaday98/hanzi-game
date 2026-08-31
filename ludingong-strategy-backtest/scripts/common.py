"""Shared helpers for the xueqiu/weibo scrapers.

IMPORTANT: these scrapers were written to the field/behavior spec in the
project task, but have NOT been exercised end-to-end in this sandbox --
outbound access to xueqiu.com and weibo.com is blocked by this environment's
egress proxy (see ../README.md, section "环境限制"). Run and debug them in
an environment that actually has network access to these domains before
trusting their output.
"""
from __future__ import annotations

import json
import random
import time
from pathlib import Path
from typing import Any

import yaml

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"
RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"


def load_credentials() -> dict:
    """Load cookies/config from config/credentials.yaml.

    Never hardcode cookies in source. If the real file is missing, fall back
    to the example (which has empty cookie strings) so callers fail loudly
    with an auth error rather than silently using stale values.
    """
    real = CONFIG_DIR / "credentials.yaml"
    example = CONFIG_DIR / "credentials.example.yaml"
    path = real if real.exists() else example
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def polite_sleep(cfg: dict) -> None:
    req = cfg.get("request", {})
    lo = req.get("min_interval_seconds", 3)
    hi = req.get("max_interval_seconds", 8)
    time.sleep(random.uniform(lo, hi))


def request_with_retry(session, method: str, url: str, cfg: dict, **kwargs):
    """requests wrapper with exponential backoff, per task spec ("加入请求
    间隔和失败重试")."""
    req_cfg = cfg.get("request", {})
    max_retries = req_cfg.get("max_retries", 4)
    backoff_base = req_cfg.get("backoff_base_seconds", 2)

    last_exc = None
    for attempt in range(max_retries + 1):
        try:
            resp = session.request(method, url, timeout=20, **kwargs)
            if resp.status_code == 200:
                return resp
            if resp.status_code in (403, 429, 418):
                # rate-limited / blocked -- back off and retry
                last_exc = RuntimeError(f"HTTP {resp.status_code} for {url}")
            else:
                resp.raise_for_status()
        except Exception as exc:  # noqa: BLE001 - want to retry broadly here
            last_exc = exc
        sleep_s = backoff_base * (2**attempt) + random.uniform(0, 1)
        time.sleep(sleep_s)
    raise RuntimeError(f"Failed after {max_retries} retries: {url}") from last_exc


def save_raw(subdir: str, name: str, content: str | bytes) -> Path:
    """Persist raw HTML/JSON/image bytes under data/raw/<subdir>/ so every
    downstream row can cite an on-disk source, per task requirement #4
    (OCR结果必须保留原始文本) and #3 (所有来源必须保存source_url)."""
    out_dir = RAW_DIR / subdir
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / name
    mode = "wb" if isinstance(content, bytes) else "w"
    encoding = None if isinstance(content, bytes) else "utf-8"
    with open(path, mode, encoding=encoding) as f:
        f.write(content)
    return path


def append_jsonl(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
