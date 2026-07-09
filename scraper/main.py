# -*- coding: utf-8 -*-
"""
Orchestrator for the Dol.go.th land-allocation scraper.

Usage::

    py -3 main.py --province สมุทรสาคร
    py -3 main.py --province สมุทรสาคร --resume
    py -3 main.py --province สมุทรสาคร --headless
    py -3 main.py --province สมุทรสาคร --output results.xlsx
"""

from __future__ import annotations

import argparse
import logging
import time
import sys

if __package__ in (None, ""):
    # Running as a script: py main.py
    import __main__
    __main__.__package__ = "refactored"
    __package__ = "refactored"
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from .config import build_config
from .models.property import PropertyRecord
from .services.browser_service import BrowserService
from .services.checkpoint_service import CheckpointService
from .services.export_service import ExportService
from .services.parser_service import ParserService
from .services.scraper_service import ScraperService

__all__: list[str] = []

_logger = logging.getLogger(__name__)


def _setup_logging() -> None:
    """Configure root logger with timestamps."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scrape land-allocation data from dol.go.th",
    )
    parser.add_argument(
        "--province",
        required=True,
        help="Province name in Thai (e.g. สมุทรสาคร) or numeric code (e.g. 59)",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume from the last checkpoint (skip already-processed URLs)",
    )
    parser.add_argument(
        "--output",
        help="Override the output Excel file path",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run Chrome in headless mode (no visible window)",
    )
    parser.add_argument(
        "--no-viewer",
        action="store_true",
        help="Do not start the localhost viewer after scraping (default: viewer starts)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port for the localhost viewer (default 8000)",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=0,
        help="Stop after scraping this many detail pages (0 = no limit). Useful for testing.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """Entry point — orchestrate the full scrape → export pipeline."""
    _setup_logging()
    args = _parse_args(argv)

    province: str = args.province
    config = build_config(province)

    # ── Checkpoint ──────────────────────────────────────────────────────────
    checkpoint = CheckpointService(province)
    processed_urls: list[str] = []
    failed_pages: list[dict[str, str]] = []

    if args.resume:
        saved = checkpoint.load()
        if saved is not None:
            processed_urls = saved.get("processed", [])
            failed_pages = saved.get("failed", [])
            _logger.info(
                "Resumed: %d already processed, %d failed",
                len(processed_urls),
                len(failed_pages),
            )

    # ── Main scrape loop ────────────────────────────────────────────────────
    all_records: list[PropertyRecord] = []

    try:
        with BrowserService(headless=args.headless, config=config) as browser:
            scraper = ScraperService(browser.driver, config)
            parser = ParserService(scraper, config)

            _logger.info("Loading main page: %s", config.main_url)
            scraper.get(config.main_url)
            time.sleep(config.initial_load_sleep)

            # ── Find all detail links ───────────────────────────────────────
            link_elements = scraper.find_many(config.detail_link_xpath)
            detail_links: list[str] = [
                scraper.get_attr(el, "href") or ""
                for el in link_elements
            ]
            detail_links = [link for link in detail_links if link]
            _logger.info("Found %d detail links", len(detail_links))

            # ── Process each link ───────────────────────────────────────────
            for index, link in enumerate(detail_links):
                _logger.info(
                    "[%d/%d] %s", index + 1, len(detail_links), link
                )

                if args.resume and link in processed_urls:
                    _logger.debug("Skipping already-processed URL: %s", link)
                    continue

                try:
                    scraper.get(link)
                    time.sleep(config.page_load_sleep)

                    record = parser.parse_detail_page(link)
                    if record is not None:
                        all_records.append(record)
                        processed_urls.append(link)
                        _logger.info("  -> Recorded: %s", record.project_name)
                    else:
                        failed_pages.append(
                            {"url": link, "error": "Parser returned None"}
                        )

                except Exception:
                    _logger.exception("Error processing %s", link)
                    failed_pages.append(
                        {"url": link, "error": "See log for details"}
                    )

                # Checkpoint every 5 pages
                if (index + 1) % 5 == 0:
                    checkpoint.save(processed_urls, failed_pages)

                # Early-stop for testing (--max-pages)
                if args.max_pages and len(all_records) >= args.max_pages:
                    _logger.info("Reached --max-pages=%d, stopping early", args.max_pages)
                    break

            # ── Final checkpoint ────────────────────────────────────────────
            checkpoint.save(processed_urls, failed_pages)

    except Exception:
        _logger.exception("Fatal error — scraping aborted")
        # Checkpoint to preserve partial progress
        checkpoint.save(processed_urls, failed_pages)
        # Even on fatal error, show whatever we collected in the viewer
        if all_records:
            _logger.info("Showing %d partial records in viewer", len(all_records))
        else:
            sys.exit(1)

    # ── Export ──────────────────────────────────────────────────────────────
    json_path: str | None = None
    if all_records:
        exporter = ExportService(config)
        excel_path = exporter.to_excel(all_records, path=args.output)
        json_path = exporter.to_json(all_records)
        print(f"\n✅ ดึงข้อมูลสำเร็จ {len(all_records)} รายการ")
        print(f"   Excel → {excel_path}")
        print(f"   JSON  → {json_path}")
    else:
        _logger.warning("No records were collected — nothing to export.")

    # ── Clean up checkpoint on success ──────────────────────────────────────
    if all_records:
        checkpoint.clear()

    # ── Start localhost viewer ──────────────────────────────────────────────
    if json_path and not args.no_viewer:
        from .viewer.server import run_viewer
        print(f"\n🌐  เปิดเบราว์เซอร์ไปที่ →  http://localhost:{args.port}/")
        print("     (กด Ctrl+C ในหน้าต่างนี้เพื่อปิด server)\n")
        try:
            run_viewer(json_path, port=args.port)
        except KeyboardInterrupt:
            print("\nปิด viewer แล้วค่ะ")


if __name__ == "__main__":
    main()
