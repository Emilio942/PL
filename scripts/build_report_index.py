#!/usr/bin/env python3
from __future__ import annotations

import html
from pathlib import Path


def main() -> int:
    runs_dir = Path("runs")
    reports_dir = Path("reports")
    reports_dir.mkdir(parents=True, exist_ok=True)
    items = []
    for rd in sorted(runs_dir.glob("run_*")):
        rpt = rd / "report.html"
        if rpt.exists():
            items.append((rd.name, rpt))
    rows = "".join(
        f"<tr><td>{html.escape(name)}</td><td><a href='{html.escape(str(p))}'>{html.escape(str(p))}</a></td></tr>"
        for name, p in reversed(items)
    )
    doc = f"""<!doctype html><html><head><meta charset='utf-8'><title>Run Reports</title>
    <style>body{{font-family:system-ui,Segoe UI,Roboto,sans-serif;margin:24px;color:#222}} table{{border-collapse:collapse}} th,td{{border:1px solid #ddd;padding:6px 8px}} th{{background:#f7f7f7}}</style>
    </head><body><h1>Run Reports</h1><table><thead><tr><th>Run</th><th>Report</th></tr></thead><tbody>{rows}</tbody></table></body></html>"""
    (reports_dir / "index.html").write_text(doc)
    print(f"[OK] Index -> {reports_dir/'index.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

