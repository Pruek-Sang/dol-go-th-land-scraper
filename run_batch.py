# -*- coding: utf-8 -*-
"""Batch wrapper: scrape 4 provinces sequentially, log to file.

Runs in foreground (call this from a detached cmd). UTF-8 safe — no batch
encoding issues.
"""
from __future__ import annotations
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

WORK_DIR = Path(__file__).parent.resolve()
LOG_FILE = WORK_DIR / "batch_scrape.log"

PROVINCES = [
    ("สงขลา",          "309",  "30 min"),
    ("ภูเก็ต",          "463",  "46 min"),
    ("นครปฐม",         "489",  "48 min"),
    ("สมุทรปราการ",    "1300", "2h 10min"),
]


def log(msg: str) -> None:
    line = f"[{datetime.now():%H:%M:%S}] {msg}"
    print(line, flush=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def main() -> int:
    log("=" * 60)
    log(f"BATCH START — {datetime.now():%Y-%m-%d %H:%M:%S}")
    log(f"Working dir: {WORK_DIR}")
    log(f"4 provinces, total ~2561 records, ~4h 16min")
    log("=" * 60)

    for i, (province, expected, dur) in enumerate(PROVINCES, start=1):
        log("")
        log(f"=== [{i}/4] {province} — {expected} records, ~{dur} ===")
        t0 = time.time()
        try:
            # Run scraper as a subprocess (UTF-8 safe).
            # sys.executable is already Python 3.x — no need for "-3" (that's a
            # py-launcher flag, not a python.exe flag).
            result = subprocess.run(
                [sys.executable, "-m", "refactored.main",
                 "--province", province, "--no-viewer"],
                cwd=str(WORK_DIR),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            elapsed = time.time() - t0
            log(f"--- stdout (last 3 lines) ---")
            for line in result.stdout.strip().splitlines()[-3:]:
                log(f"  {line}")
            log(f"--- stderr (last 5 lines) ---")
            for line in result.stderr.strip().splitlines()[-5:]:
                log(f"  {line}")
            log(f"exit={result.returncode}, elapsed={elapsed/60:.1f} min")
        except Exception as e:
            log(f"!!! EXCEPTION for {province}: {e}")

    log("")
    log("=" * 60)
    log(f"BATCH DONE — {datetime.now():%Y-%m-%d %H:%M:%S}")
    log("Output files:")
    for f in sorted(WORK_DIR.glob("ข้อมูลจัดสรรที่ดิน_*_ละเอียด.xlsx")):
        log(f"  {f.name}  ({f.stat().st_size//1024} KB)")
    log("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
