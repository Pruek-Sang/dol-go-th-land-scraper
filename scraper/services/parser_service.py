# -*- coding: utf-8 -*-
"""High-level page parsing: extract all fields from a detail page into a
:class:`~refactored.models.property.PropertyRecord`.

Every field extraction is wrapped in a try/except that logs the failure and
continues — a single broken XPath never loses the entire page.
"""

from __future__ import annotations

import logging
import re

from ..config import ScrapingConfig
from ..models.property import PropertyRecord
from .scraper_service import ScraperService

__all__ = ["ParserService"]

_logger = logging.getLogger(__name__)

# Matches the first integer in a string like "จำนวนแปลงจำหน่าย 651 แปลง" → "651"
_NUM_RE = re.compile(r"\d+")


class ParserService:
    """Extracts structured data from a Dol.go.th land detail page.

    Parameters
    ----------
    scraper:
        A :class:`ScraperService` wrapping the active WebDriver.
    config:
        Scraping configuration with the XPath definitions.
    """

    def __init__(self, scraper: ScraperService, config: ScrapingConfig) -> None:
        self._scraper = scraper
        self._config = config

    # ── Public API ──────────────────────────────────────────────────────────

    def parse_detail_page(self, url: str) -> PropertyRecord | None:
        """Extract all fields from the detail page at *url*.

        Returns a :class:`PropertyRecord` with whatever fields could be
        extracted. Fields that fail are left as ``None`` — one broken XPath
        never loses the whole page.
        """
        record = PropertyRecord()

        # ── Expand ALL accordion sections first (Bootstrap collapse) ─────────
        # The detail page uses data-bs-toggle="collapse" buttons. Some sections
        # (collapseLandUnits) are collapsed by default; we expand every section
        # so the form-item rows are present in the DOM before we query them.
        self._expand_all_accordions(url)

        # ── Extract main text fields (form-item: text → label) ───────────────
        for field_name, xpath in self._config.field_xpaths.items():
            value = self._extract_label_value(field_name, xpath, url)
            setattr(record, field_name, value)

        # ── Extract "จำนวนแปลงจำหน่าย" from the accordion button text ────────
        # The button itself reads e.g. "จำนวนแปลงจำหน่าย 651 แปลง".
        sold_value = self._extract_button_number(
            "sold_qty", self._config.sold_qty_button_xpath, url
        )
        record.sold_qty = sold_value
        # total_qty mirrors sold_qty (same source — there is no separate field)
        record.total_qty = sold_value

        # ── Extract 6 property-type fields ──────────────────────────────────
        for field_name, xpath in self._config.property_type_xpaths.items():
            value = self._extract_label_value(field_name, xpath, url)
            setattr(record, field_name, value)

        return record

    # ── Internals ───────────────────────────────────────────────────────────

    def _expand_all_accordions(self, url: str) -> None:
        """Click every collapsed ``btn-collapse`` button so all sections open."""
        from selenium.webdriver.common.by import By

        try:
            buttons = self._scraper.find_many(
                '//button[contains(@class,"btn-collapse")]'
                '[contains(@aria-expanded,"false")]'
            )
            for btn in buttons:
                self._scraper.click_element(btn)
            if buttons:
                _logger.debug(
                    "Expanded %d accordion section(s) on %s", len(buttons), url
                )
        except Exception:
            _logger.debug("Accordion expansion skipped on %s", url)

    def _extract_label_value(
        self, field_name: str, xpath: str, url: str
    ) -> str | None:
        """Read the text of the ``<div class="label">`` matched by *xpath*."""
        try:
            elem = self._scraper.find_one(xpath)
            value = elem.text.strip() if elem is not None else None
        except Exception:
            _logger.exception(
                "Unexpected error extracting field '%s' on %s", field_name, url
            )
            value = None

        if value is None or value == "" or value == "-":
            _logger.warning(
                "Field '%s' not found/empty on %s", field_name, url
            )
            return None
        return value

    def _extract_button_number(
        self, field_name: str, xpath: str, url: str
    ) -> str | None:
        """Read a number embedded in a button's text (e.g. '... 651 แปลง')."""
        try:
            elem = self._scraper.find_one(xpath)
            if elem is None:
                _logger.warning(
                    "Button field '%s' not found on %s", field_name, url
                )
                return None
            raw = elem.text or ""
            match = _NUM_RE.search(raw)
            if match is None:
                _logger.warning(
                    "No number in button '%s' text %r on %s",
                    field_name, raw, url,
                )
                return None
            return match.group(0)
        except Exception:
            _logger.exception(
                "Unexpected error extracting button '%s' on %s", field_name, url
            )
            return None
