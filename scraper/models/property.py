# -*- coding: utf-8 -*-
"""Property record dataclass representing a single land-allocation entry."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

__all__ = ["PropertyRecord"]


@dataclass
class PropertyRecord:
    """One row of scraped land-allocation data.

    Every field is a string (or ``None`` if extraction failed for that field).
    The attribute names are English; the :attr:`LABELS` class attribute maps
    them to the Thai column headers expected by the output spreadsheet.
    """

    # ── 7 main fields ───────────────────────────────────────────────────────

    developer: str | None = None
    """ชื่อผู้จัดสรรที่ดิน"""

    project_name: str | None = None
    """ชื่อโครงการ"""

    project_location: str | None = None
    """สถานที่ตั้งโครงการ"""

    province: str | None = None
    """จังหวัด"""

    total_qty: str | None = None
    """จำนวนแปลง"""

    total_area: str | None = None
    """เนื้อที่รวม"""

    approve_date: str | None = None
    """ลงวันที่"""

    sold_qty: str | None = None
    """จำนวนแปลงจำหน่าย"""

    # ── 6 property-type fields ───────────────────────────────────────────────

    single_house: str | None = None
    """บ้านเดี่ยว"""

    twin_house: str | None = None
    """บ้านแฝด"""

    townhouse: str | None = None
    """บ้านแถว"""

    commercial: str | None = None
    """อาคารพาณิชย์"""

    vacant_land: str | None = None
    """ที่ดินเปล่า"""

    other: str | None = None
    """อื่นๆ"""

    LABELS: ClassVar[tuple[str, ...]] = (
        "ชื่อผู้จัดสรรที่ดิน",
        "ชื่อโครงการ",
        "สถานที่ตั้งโครงการ",
        "จังหวัด",
        "จำนวนแปลง",
        "เนื้อที่รวม",
        "ลงวันที่",
        "จำนวนแปลงจำหน่าย",
        "บ้านเดี่ยว",
        "บ้านแฝด",
        "บ้านแถว",
        "อาคารพาณิชย์",
        "ที่ดินเปล่า",
        "อื่นๆ",
    )
    """Thai column labels in display order — mirrors ``ScrapingConfig.columns``."""

    # ── Field order (used by to_dict / from_dict) ───────────────────────────

    _FIELD_ORDER: ClassVar[tuple[str, ...]] = (
        "developer",
        "project_name",
        "project_location",
        "province",
        "total_qty",
        "total_area",
        "approve_date",
        "sold_qty",
        "single_house",
        "twin_house",
        "townhouse",
        "commercial",
        "vacant_land",
        "other",
    )

    def to_dict(self) -> dict[str, str | None]:
        """Return a dict of ``{Thai_label: value}`` in display order."""
        return {label: getattr(self, attr) for attr, label in
                zip(self._FIELD_ORDER, self.LABELS)}

    def to_row(self) -> list[str | None]:
        """Return a list of attribute values in display order."""
        return [getattr(self, attr) for attr in self._FIELD_ORDER]

    @classmethod
    def from_dict(cls, data: dict[str, str | None]) -> PropertyRecord:
        """Construct a record from a ``{Thai_label: value}`` dict.

        Extra keys are ignored; missing keys leave the corresponding field as
        ``None``.
        """
        label_to_attr = dict(zip(cls.LABELS, cls._FIELD_ORDER))
        kwargs: dict[str, str | None] = {}
        for thai_label, value in data.items():
            if thai_label in label_to_attr:
                kwargs[label_to_attr[thai_label]] = value
        return cls(**kwargs)
