# -*- coding: utf-8 -*-
"""Lightweight localhost viewer for scraped land-allocation records.

A zero-dependency HTTP server (stdlib ``http.server`` only) that reads the
JSON export produced by :class:`~refactored.services.export_service.ExportService`
and renders it as a sortable, searchable HTML table.

Usage::

    py -3 -m refactored.viewer.server --data data.json --port 8000

Then open ``http://localhost:8000`` in any browser.
"""

from __future__ import annotations

import argparse
import json
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

__all__ = ["run_viewer", "ViewerHandler", "make_handler"]

_logger = logging.getLogger(__name__)

# ── HTML template (inline — no external assets needed) ───────────────────────

_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="th">
<head>
<meta charset="utf-8">
<title>ที่ดินจัดสรร — {province}</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    font-family: 'Leelawadee UI', 'Segoe UI', system-ui, sans-serif;
    margin: 0; padding: 24px;
    background: #f4f5f7; color: #1a1a1a;
  }}
  h1 {{
    font-size: 22px; margin: 0 0 4px 0;
    color: #0b5394;
  }}
  .meta {{
    color: #666; font-size: 13px; margin-bottom: 16px;
  }}
  .meta b {{ color: #0b5394; }}
  .toolbar {{
    display: flex; gap: 12px; margin-bottom: 12px; flex-wrap: wrap;
  }}
  .toolbar input {{
    flex: 1; min-width: 200px; padding: 8px 12px;
    border: 1px solid #cbd5e0; border-radius: 6px; font-size: 14px;
  }}
  .toolbar select {{
    padding: 8px 12px; border: 1px solid #cbd5e0; border-radius: 6px;
    font-size: 14px; background: white;
  }}
  .table-wrap {{
    background: white; border-radius: 8px; overflow: auto;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08); max-height: 75vh;
  }}
  table {{
    border-collapse: collapse; width: 100%; font-size: 13px;
  }}
  thead th {{
    position: sticky; top: 0; background: #0b5394; color: white;
    padding: 10px 12px; text-align: left; cursor: pointer;
    user-select: none; white-space: nowrap; z-index: 1;
  }}
  thead th:hover {{ background: #073763; }}
  tbody td {{
    padding: 8px 12px; border-bottom: 1px solid #edf2f7;
    vertical-align: top; max-width: 320px; word-break: break-word;
  }}
  tbody tr:nth-child(even) {{ background: #f7fafc; }}
  tbody tr:hover {{ background: #ebf5fb; }}
  .empty {{ color: #cbd5e0; font-style: italic; }}
  .count {{ font-weight: 600; color: #0b5394; }}
  .badge {{
    display: inline-block; padding: 2px 8px; border-radius: 10px;
    font-size: 11px; background: #e2e8f0; color: #4a5568;
  }}
</style>
</head>
<body>
  <h1>📊 ที่ดินจัดสรร — {province}</h1>
  <div class="meta">
    รวม <span class="count">{row_count}</span> รายการ ·
    อัปเดต {generated_at} ·
    แหล่ง <a href="{source_url}" target="_blank">dol.go.th</a>
  </div>
  <div class="toolbar">
    <input id="search" type="search" placeholder="ค้นหา (ชื่อโครงการ, ผู้จัดสรร, ที่ตั้ง...)" oninput="filterTable()">
    <select id="sortCol" onchange="sortTable()">
      {sort_options}
    </select>
  </div>
  <div class="table-wrap">
    <table id="data">
      <thead><tr>{header_cells}</tr></thead>
      <tbody>{body_rows}</tbody>
    </table>
  </div>
<script>
  function filterTable() {{
    const q = document.getElementById('search').value.toLowerCase();
    const rows = document.querySelectorAll('#data tbody tr');
    let visible = 0;
    rows.forEach(r => {{
      const hit = r.textContent.toLowerCase().includes(q);
      r.style.display = hit ? '' : 'none';
      if (hit) visible++;
    }});
  }}
  let sortDir = 1;
  function sortTable() {{
    const col = document.getElementById('sortCol').selectedIndex;
    const tbody = document.querySelector('#data tbody');
    const rows = Array.from(tbody.querySelectorAll('tr'));
    rows.sort((a, b) => {{
      const av = a.cells[col] ? a.cells[col].textContent.trim() : '';
      const bv = b.cells[col] ? b.cells[col].textContent.trim() : '';
      const an = parseFloat(av.replace(/[^0-9.-]/g,''));
      const bn = parseFloat(bv.replace(/[^0-9.-]/g,''));
      if (!isNaN(an) && !isNaN(bn)) return (an-bn)*sortDir;
      return av.localeCompare(bv,'th') * sortDir;
    }});
    rows.forEach(r => tbody.appendChild(r));
    sortDir *= -1;
  }}
</script>
</body>
</html>
"""


def _escape(text: object) -> str:
    """HTML-escape a cell value. ``None`` → empty styled span."""
    if text is None or text == "":
        return '<span class="empty">—</span>'
    s = str(text)
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def render_html(data: dict) -> str:
    """Render the scraped-data dict into a standalone HTML page.

    Parameters
    ----------
    data:
        Dict with keys ``province``, ``columns`` (list[str]),
        ``rows`` (list[list[str|None]]), ``generated_at``, ``source_url``.
    """
    columns: list[str] = list(data.get("columns", []))
    rows: list[list] = list(data.get("rows", []))

    header_cells = "".join(f"<th>{_escape(c)}</th>" for c in columns)
    body_rows = "".join(
        "<tr>" + "".join(f"<td>{_escape(cell)}</td>" for cell in row) + "</tr>"
        for row in rows
    )
    sort_options = "".join(
        f"<option>{_escape(c)}</option>" for c in columns
    )

    return _HTML_TEMPLATE.format(
        province=_escape(data.get("province", "")),
        row_count=len(rows),
        generated_at=_escape(data.get("generated_at", "")),
        source_url=_escape(data.get("source_url", "")),
        sort_options=sort_options,
        header_cells=header_cells,
        body_rows=body_rows,
    )


def make_handler(data: dict, html_cache: list[str]):
    """Build a request handler class bound to *data*.

    The HTML is rendered once and cached in ``html_cache[0]``.
    """

    class ViewerHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            if self.path in ("/", "/index.html"):
                if not html_cache:
                    html_cache.append(render_html(data))
                body = html_cache[0].encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif self.path == "/data.json":
                body = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_error(404, "Not Found")

        def log_message(self, fmt: str, *args) -> None:  # silence default logging
            _logger.debug("HTTP " + fmt, *args)

    return ViewerHandler


def run_viewer(data_path: str, port: int = 8000) -> None:
    """Start a localhost HTTP server serving *data_path* (JSON).

    Blocks until interrupted (Ctrl+C). Open ``http://localhost:{port}``.
    """
    data = json.loads(Path(data_path).read_text(encoding="utf-8"))
    html_cache: list[str] = []
    handler = make_handler(data, html_cache)
    server = ThreadingHTTPServer(("127.0.0.1", port), handler)
    _logger.info("Viewer ready → http://localhost:%d/  (Ctrl+C to stop)", port)
    print(f"\n🌐  เปิดเบราว์เซอร์ไปที่ →  http://localhost:{port}/\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        _logger.info("Viewer stopped by user")
    finally:
        server.server_close()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="View scraped land data in a browser (localhost)."
    )
    parser.add_argument(
        "--data", required=True, help="Path to the JSON export file."
    )
    parser.add_argument(
        "--port", type=int, default=8000, help="Port to serve on (default 8000)."
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    run_viewer(args.data, args.port)


if __name__ == "__main__":
    main()
