# -*- coding: utf-8 -*-
"""
Scraping configuration — all hardcoded constants in one place.

Supports parameterized configuration per province via ``build_config()``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

__all__ = [
    "ScrapingConfig",
    "build_config",
]


def _form_item_value_xpath(section_id: str, label_contains: str) -> str:
    """Build an XPath that returns the ``<div class="label">`` value cell
    inside a *section_id* accordion, for the form-item whose ``<div class="text">``
    label contains *label_contains*.

    The Dol.go.th detail page lays each field out as::

        <div id="SECTION">
          ...
          <div class="form-item">
            <div class="text">LABEL</div>
            <div class="label">VALUE</div>   ← returned
          </div>

    Parameters
    ----------
    section_id:
        The DOM id of the accordion body (without ``#``), e.g.
        ``"collapseProjectAddress"``.
    label_contains:
        Substring of the visible Thai label, e.g. ``"ชื่อโครงการ"``.
    """
    return (
        f'//div[@id="{section_id}"]'
        f'//div[contains(@class,"form-item")]'
        f'[div[contains(@class,"text")][contains(normalize-space(),"{label_contains}")]]'
        f'/div[contains(@class,"label")]'
    )


@dataclass
class ScrapingConfig:
    """Immutable configuration bundle for the Dol.go.th land-scraping workflow."""

    # ── Navigation ──────────────────────────────────────────────────────────

    province: str = ""
    """Province name in Thai (e.g. ``\"สมุทรสาคร\"``).  Set by :func:`build_config`."""

    province_code: str = ""
    """Numeric province code used in the dol.go.th query string (e.g. ``\"59\"``)."""

    main_url: str = (
        "https://www.dol.go.th/land/"
        "?ppp=9999&kw=&province={province_code}"
        "&branch=&utility=&public_service=&sort="
    )
    """Landing (list) page URL template.

    ``ppp=9999`` requests ALL records on a single page (the site honors large
    page sizes — verified 2026-07-08: province=59 returns 638 rows at once).
    ``{province_code}`` is filled in at build time.
    """

    detail_link_xpath: str = "//table/tbody/tr//a[contains(@href, '/land/')]"
    """XPath to locate all detail-page anchor elements on the list table."""

    # ── Timing ──────────────────────────────────────────────────────────────

    initial_load_sleep: int = 8
    """Seconds to sleep after loading the main page (static sleep, see note)."""

    page_load_sleep: int = 5
    """Seconds to sleep after opening each detail page."""

    wait_timeout: int = 20
    """Default WebDriverWait timeout in seconds."""

    # ── XPaths — verified against the REAL dol.go.th DOM (2026-07-08) ────────
    #
    # Page structure (accordion sections, each containing form-item rows):
    #
    #   <div id="collapseLandOffice">       ← สำนักงาน (ลงวันที่)
    #   <div id="collapseLandInformation">  ← ผู้จัดสรร (ชื่อผู้จัดสรร, ที่อยู่)
    #   <div id="collapseProjectAddress">   ← โครงการ (ชื่อโครงการ, อำเภอ, จังหวัด, เนื้อที่)
    #   <div id="collapseLandUnits">        ← ประเภทบ้าน (บ้านเดี่ยว…อื่นๆ)
    #
    # Each value lives in:
    #   <div class="form-item">
    #     <div class="text">LABEL</div>
    #     <div class="label">VALUE</div>   ← THIS is what we want

    field_xpaths: dict[str, str] = field(
        default_factory=lambda: {
            # 1. ชื่อผู้จัดสรรที่ดิน — section: ข้อมูลผู้จัดสรร
            "developer": _form_item_value_xpath("collapseLandInformation", "ชื่อผู้จัดสรร"),
            # 2. ชื่อโครงการ — section: ที่อยู่โครงการ
            "project_name": _form_item_value_xpath("collapseProjectAddress", "ชื่อโครงการ"),
            # 3. สถานที่ตั้งโครงการ — ใช้ "อำเภอ/เขต" ใน section โครงการ
            "project_location": _form_item_value_xpath("collapseProjectAddress", "อำเภอ/เขต"),
            # 4. จังหวัด — section โครงการ (ไม่ใช่ section ผู้จัดสรร)
            "province": _form_item_value_xpath("collapseProjectAddress", "จังหวัด"),
            # 5. เนื้อที่รวม — label จริงคือ "เนื้อที่ (ไร่/งาน/วา)"
            "total_area": _form_item_value_xpath("collapseProjectAddress", "เนื้อที่"),
            # 6. ลงวันที่ — section สำนักงาน
            "approve_date": _form_item_value_xpath("collapseLandOffice", "ลงวันที่"),
        }
    )

    # ── "จำนวนแปลงจำหน่าย" — lives INSIDE the accordion button text itself,
    # e.g. <button>จำนวนแปลงจำหน่าย 651 แปลง</button>. Parser extracts digits.

    sold_qty_button_xpath: str = (
        '//button[contains(@class,"btn-collapse")]'
        '[contains(., "จำนวนแปลงจำหน่าย")]'
    )
    """Accordion button whose own text carries the sold-plots count."""

    # Kept for backward-compat (older code referenced accordion_xpath).
    accordion_xpath: str = '//div[@id="collapseLandUnits"]//button[contains(@class,"btn-collapse")]'
    """Button that toggles the property-type section (collapseLandUnits)."""

    sold_qty_xpath: str = ""
    """(Deprecated — see sold_qty_button_xpath. Kept empty for compat.)"""

    # ── XPaths — 6 property types (section: collapseLandUnits) ──────────────
    # Order: บ้านเดี่ยว → บ้านแฝด → บ้านแถว → อาคารพาณิชย์ → ที่ดินเปล่า → อื่นๆ

    property_type_xpaths: dict[str, str] = field(
        default_factory=lambda: {
            "single_house": _form_item_value_xpath("collapseLandUnits", "บ้านเดี่ยว"),
            "twin_house": _form_item_value_xpath("collapseLandUnits", "บ้านแฝด"),
            "townhouse": _form_item_value_xpath("collapseLandUnits", "บ้านแถว"),
            "commercial": _form_item_value_xpath("collapseLandUnits", "อาคารพาณิชย์"),
            "vacant_land": _form_item_value_xpath("collapseLandUnits", "ที่ดินเปล่า"),
            "other": _form_item_value_xpath("collapseLandUnits", "อื่น"),
        }
    )

    # ── Column headers (new layout requested by user, 14 columns) ────────────

    columns: tuple[str, ...] = (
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
    """Exact Thai column headers used in the output Excel file."""

    # ── Chrome user profile ─────────────────────────────────────────────────

    chrome_user_data_template: str = (
        "C:\\Users\\{login}\\AppData\\Local\\Google\\Chrome\\User Data"
    )
    """Template for --user-data-dir. ``{login}`` is replaced with ``os.getlogin()``."""

    # ── Output ──────────────────────────────────────────────────────────────

    output_template: str = "ข้อมูลจัดสรรที่ดิน_{province}_ละเอียด.xlsx"
    """Excel filename template. ``{province}`` is replaced at export time."""


# ── Province name → dol.go.th query-string code ─────────────────────────────
# The list page filters via ``?province=<code>``.  Add more entries as needed.
# 59 = สมุทรสาคร (the original target).  Unknown names fall back to a raw
# numeric code if the user passed one (e.g. ``--province 59``).

PROVINCE_CODES: dict[str, str] = {
    "สมุทรสาคร": "59",
    "ภูเก็ต": "66",
    "สมุทรปราการ": "2",
    "นครปฐม": "58",
    "สงขลา": "70",
    # ── add more provinces here, e.g. ─────────────────────────────────────────
    # "กรุงเทพมหานคร": "1",
    # "นนทบุรี": "50",
    # "เชียงใหม่": "38",
}


def build_config(province: str) -> ScrapingConfig:
    """Return a :class:`ScrapingConfig` populated for the given *province*.

    Parameters
    ----------
    province:
        Province name in Thai (e.g. ``"สมุทรสาคร"``) **or** a raw numeric code
        (e.g. ``"59"``).  Used both for the output filename template and to
        build the list-page URL via :data:`PROVINCE_CODES`.

    Returns
    -------
    ScrapingConfig
        A fully initialised configuration object.

    Raises
    ------
    ValueError
        If *province* is neither a known Thai name nor an all-digit code.
    """
    # Resolve province code: known name → code, otherwise accept digits as-is.
    if province in PROVINCE_CODES:
        province_code = PROVINCE_CODES[province]
    elif province.isdigit():
        province_code = province
    else:
        raise ValueError(
            f"Unknown province {province!r}. "
            f"Use a Thai name in PROVINCE_CODES or a numeric code."
        )

    main_url = ScrapingConfig.main_url.format(province_code=province_code)

    return ScrapingConfig(
        province=province,
        province_code=province_code,
        main_url=main_url,
        output_template="ข้อมูลจัดสรรที่ดิน_{province}_ละเอียด.xlsx",
    )
