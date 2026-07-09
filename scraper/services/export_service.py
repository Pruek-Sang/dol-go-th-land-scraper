# -*- coding: utf-8 -*-
"""Export scraped :class:`~refactored.models.property.PropertyRecord` data to
Excel or CSV files.

Uses the exact Thai column headers and column ordering from the original.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

import pandas as pd

from ..config import ScrapingConfig
from ..models.property import PropertyRecord

__all__ = ["ExportService"]

_logger = logging.getLogger(__name__)


class ExportService:
    """Serialise a list of :class:`PropertyRecord` values to a DataFrame and
    then to Excel/CSV.

    Parameters
    ----------
    config:
        Scraping configuration (used for the output filename template and
        column headers).
    """

    def __init__(self, config: ScrapingConfig) -> None:
        self._config = config

    # ── Public API ──────────────────────────────────────────────────────────

    def to_excel(
        self,
        records: list[PropertyRecord],
        path: str | None = None,
    ) -> str:
        """Write *records* to an Excel workbook.

        Parameters
        ----------
        records:
            Data to export.
        path:
            Output file path.  If ``None``, uses ``config.output_template``
            with ``{province}`` replaced by the province from the **last**
            record (fallback: ``"unknown"``).

        Returns
        -------
        str
            The path of the written file.
        """
        if path is None:
            province = (
                self._config.province
                or (records[-1].province if records and records[-1].province else "")
                or "unknown"
            )
            path = self._config.output_template.format(province=province)

        df = self._build_dataframe(records)
        df.to_excel(path, index=False)
        _logger.info("Exported %d records to %s", len(records), path)
        return str(Path(path).resolve())

    def to_csv(
        self,
        records: list[PropertyRecord],
        path: str | None = None,
    ) -> str:
        """Write *records* to a CSV file.

        Parameters
        ----------
        records:
            Data to export.
        path:
            Output file path.  Defaults to the same naming scheme as
            :meth:`to_excel` but with a ``.csv`` extension.
        """
        if path is None:
            province = (
                self._config.province
                or (records[-1].province if records and records[-1].province else "")
                or "unknown"
            )
            path = self._config.output_template.format(province=province)
            path = str(Path(path).with_suffix(".csv"))

        df = self._build_dataframe(records)
        df.to_csv(path, index=False, encoding="utf-8-sig")
        _logger.info("Exported %d records to %s", len(records), path)
        return str(Path(path).resolve())

    def to_json(
        self,
        records: list[PropertyRecord],
        path: str | None = None,
    ) -> str:
        """Write *records* to a JSON file consumed by the localhost viewer.

        The JSON schema is::

            {
              "province": "...",
              "source_url": "...",
              "generated_at": "2026-07-08 15:30:00",
              "columns": ["...", ...],
              "rows":    [["...", ...], ...]
            }
        """
        import datetime

        if path is None:
            province = (
                self._config.province
                or (records[-1].province if records and records[-1].province else "")
                or "unknown"
            )
            path = self._config.output_template.format(province=province)
            path = str(Path(path).with_suffix(".json"))

        payload = {
            "province": self._config.province or province,
            "source_url": self._config.main_url,
            "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "columns": list(self._config.columns),
            "rows": [r.to_row() for r in records],
        }
        Path(path).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        _logger.info("Exported %d records to %s", len(records), path)
        return str(Path(path).resolve())

    # ── Internals ───────────────────────────────────────────────────────────

    def _build_dataframe(
        self, records: list[PropertyRecord]
    ) -> pd.DataFrame:
        """Build a :class:`pandas.DataFrame` with the exact Thai column order.

        Each record's attributes are mapped to ``config.columns`` in the same
        order as the original monolithic script.
        """
        rows: list[list[str | None]] = [r.to_row() for r in records]
        return pd.DataFrame(rows, columns=list(self._config.columns))
