#!/usr/bin/env python3
"""Build DESIGN_REPORT.pdf and DFM_REPORT.pdf from the Markdown sources (WeasyPrint)."""
import os
import markdown
from weasyprint import HTML

HERE = os.path.dirname(os.path.abspath(__file__))
CSS = """
@page { size: A4; margin: 18mm 14mm 16mm 14mm;
  @top-left { content: "OPEN HARDWARE (MIT) · 8×8 HALL CAMERA (PICO 2 / RP2350) · REV 1.5";
             font: bold 7.5pt 'DejaVu Sans', sans-serif; color: #333; }
  @bottom-left { content: "OPEN HARDWARE (MIT) · 8×8 Hall Camera · Rev 1.5"; font: 8pt 'DejaVu Sans', sans-serif; color: #555; }
  @bottom-right { content: "Page " counter(page) " of " counter(pages); font: 8pt 'DejaVu Sans', sans-serif; color: #555; } }
body { font-family: 'DejaVu Sans', Arial, sans-serif; font-size: 9.6pt; line-height: 1.38; color: #111; }
h1 { font-size: 16pt; border-bottom: 2px solid #222; padding-bottom: 4px; margin-top: 0; }
h2 { font-size: 12.5pt; margin-top: 14px; border-bottom: 1px solid #bbb; }
h3 { font-size: 10.8pt; }
img { display: block; max-width: 100%; max-height: 118mm; height: auto; margin: 8px auto; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 10px 0; font-size: 8.3pt; }
table, figure, tr, img, p > img { break-inside: avoid; page-break-inside: avoid; } h1, h2, h3 { break-after: avoid; page-break-after: avoid; } thead { display: table-header-group; }
th, td { border: 1px solid #999; padding: 3px 5px; vertical-align: top; text-align: left; }
th { background: #e6e9ee; }
code { font-family: 'DejaVu Sans Mono', monospace; font-size: 8.3pt; }
"""

for name in ("DESIGN_REPORT", "DFM_REPORT"):
    src = os.path.join(HERE, name + ".md")
    body = markdown.markdown(open(src, encoding="utf-8").read(), extensions=["tables"])
    html = f"<!doctype html><html><head><meta charset='utf-8'><title>{name.replace('_', ' ').title()} Rev 1.5</title><style>{CSS}</style></head><body>{body}</body></html>"
    out = os.path.join(HERE, name + ".pdf")
    HTML(string=html, base_url=HERE).write_pdf(out)
    print("wrote", out)
