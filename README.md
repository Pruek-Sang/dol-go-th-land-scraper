# 🏘️ Dol.go.th Land-Allocation Scraper

A Python scraper for the Thai Department of Lands public land-allocation
registry at **https://www.dol.go.th/land/**. Extracts per-project details
(developer, location, plot counts by property type) and exports to Excel/JSON.

## ✨ Features

- **Service-layer architecture** — config, browser, scraper, parser, export,
  checkpoint, viewer are cleanly separated.
- **Per-province scraping** — `--province สมุทรสาคร` or `--province 59`.
- **Resumable** — JSON checkpoint lets you continue after a crash with `--resume`.
- **Localhost viewer** — sortable/searchable HTML table at `http://localhost:8000`.
- **All records in one page** — uses `ppp=9999` to fetch every row at once.

## 📦 Install

```bash
git clone <this-repo>
cd dol-go-th-land-scraper
pip install -r requirements.txt
```

Requires **Python 3.11+** and **Google Chrome** installed.

## 🚀 Usage

```bash
# Scrape a province (opens a real Chrome window)
py -3 -m scraper.main --province สมุทรสาคร

# Resume from the last checkpoint after a crash
py -3 -m scraper.main --province สมุทรสาคร --resume

# Limit to N pages for testing
py -3 -m scraper.main --province 59 --max-pages 5

# Don't auto-start the viewer
py -3 -m scraper.main --province สมุทรสาคร --no-viewer

# View a previous JSON export in the browser
py -3 -m scraper.viewer.server --data output.json --port 8000
```

## 🏗️ Project layout

```
scraper/
├── config.py                  # All XPaths, columns, URLs, province codes
├── main.py                    # CLI orchestrator (--province, --resume, ...)
├── models/
│   └── property.py            # @dataclass PropertyRecord (14 fields)
├── services/
│   ├── browser_service.py     # Chrome lifecycle (context manager)
│   ├── scraper_service.py     # WebDriver wrapper (find/click/wait)
│   ├── parser_service.py      # Detail page → PropertyRecord
│   ├── export_service.py      # Excel / CSV / JSON
│   └── checkpoint_service.py  # Resume support
└── viewer/
    └── server.py              # Localhost HTML table viewer (stdlib only)
```

## 🔒 Privacy & PDPA

- The source **owner is responsible** for any data they scrape and share.
- The scraper targets a **public government website**; the data there is public.
- However, some rows list **private individuals** as developers. Before sharing
  scraped output, you MUST mask natural-person names (the repo's `.gitignore`
  blocks `*.xlsx` and `*.json` precisely so raw outputs are never committed).
- Do **not** use scraped contact info for unsolicited sales/marketing.

## ⚠️ Notes

- dol.go.th uses **Radware bot defense**. The first run may surface a CAPTCHA
  in the Chrome window — solve it manually once and the session persists in
  `.chrome-profile/` (git-ignored).
- XPath selectors are verified against the page DOM as of **2026-07-08**.
  If the site changes its markup, update `field_xpaths` / `property_type_xpaths`
  in `config.py`.
- Province codes live in `PROVINCE_CODES` in `config.py`. Add more as needed.

## 📚 Background

See `docs/RECONSTRUCTED_original.py` for a reconstruction of the original
single-file script this was refactored from, and `docs/ANALYSIS_and_REFACTOR_PLAN.md`
for the audit + refactor rationale.

## 📝 License

MIT — see [LICENSE](LICENSE).
