"""paper.md -> paper.html (two-column journal style) and paper.pdf via headless Edge."""
import re, subprocess, sys
from pathlib import Path
import markdown

ROOT = Path(__file__).resolve().parent
PAPER = ROOT / "paper"
MD = PAPER / "paper.md"
HTML = PAPER / "paper.html"
PDF = PAPER / "paper.pdf"

text = MD.read_text(encoding="utf-8")

# Title block: everything up to the first '---'
parts = text.split("\n---\n", 1)
head, body = parts[0], parts[1]
lines = [l for l in head.splitlines() if l.strip()]
title = lines[0].lstrip("# ").strip()
meta = "\n".join(lines[1:])

html_body = markdown.markdown(
    body,
    extensions=["tables", "fenced_code", "sane_lists", "attr_list"],
    output_format="html5",
)
# tag wide tables so they can break out of the columns
html_body = html_body.replace("<table>", '<table class="tbl">')

meta_html = markdown.markdown(meta).replace("<p>", '<p class="meta">')

CSS = """
@page { size: A4; margin: 13mm 12mm 13mm 12mm; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: "Times New Roman", "Liberation Serif", serif; font-size: 9.35pt;
       line-height: 1.26; color: #111; margin: 0; }
.titleblock { border-bottom: 1.2pt solid #222; padding-bottom: 6pt; margin-bottom: 9pt; }
h1.title { font-size: 17pt; line-height: 1.18; margin: 0 0 6pt 0; font-weight: 700; }
p.meta { font-size: 8.8pt; margin: 1pt 0; color: #222; }
.abstract { background: #f4f6f9; border-left: 2.5pt solid #4a5568; padding: 7pt 9pt;
            margin: 0 0 10pt 0; font-size: 8.9pt; }
.abstract h2 { font-size: 9.6pt; margin: 0 0 3pt 0; text-transform: uppercase;
               letter-spacing: 0.4pt; }
.abstract p { margin: 0 0 4pt 0; }
article { column-count: 2; column-gap: 7.5mm; text-align: justify;
          hyphens: auto; -webkit-hyphens: auto; }
h2 { font-size: 10.6pt; margin: 9pt 0 3pt 0; break-after: avoid; font-weight: 700; }
h3 { font-size: 9.8pt; margin: 7pt 0 2pt 0; break-after: avoid; font-weight: 700;
     font-style: italic; }
p { margin: 0 0 4.2pt 0; orphans: 2; widows: 2; overflow-wrap: break-word; }
ul, ol { margin: 0 0 4pt 0; padding-left: 12pt; }
li { margin-bottom: 2pt; }
table.tbl { width: 100%; border-collapse: collapse; font-size: 6.9pt; line-height: 1.18;
            margin: 4pt 0 8pt 0; break-inside: avoid; }
table.tbl th { border-top: 0.9pt solid #222; border-bottom: 0.6pt solid #222;
               padding: 2pt 2pt; text-align: left; vertical-align: bottom; font-weight: 700; }
table.tbl td { border-bottom: 0.3pt solid #ccc; padding: 1.7pt 2pt; vertical-align: top; }
table.tbl tr:last-child td { border-bottom: 0.9pt solid #222; }
figure { margin: 5pt 0 8pt 0; break-inside: avoid; }
figure img { width: 100%; display: block; }
figcaption { font-size: 7.5pt; line-height: 1.22; margin-top: 2.5pt; color: #222; }
strong { font-weight: 700; }
code { font-family: "Consolas", monospace; font-size: 8pt; background: #f1f3f5;
       padding: 0 1.5pt; }
blockquote { margin: 4pt 0 6pt 0; padding-left: 6pt; border-left: 1.5pt solid #aaa;
             font-size: 8.8pt; }
hr { border: none; border-top: 0.5pt solid #bbb; margin: 7pt 0; }
a { color: #1a365d; text-decoration: none; }
"""

html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>{re.sub('<[^>]+>', '', title)}</title>
<style>{CSS}</style></head>
<body>
<div class="titleblock">
<h1 class="title">{title}</h1>
{meta_html}
</div>
<article>
{html_body}
</article>
</body></html>
"""
HTML.write_text(html, encoding="utf-8")
print(f"wrote {HTML} ({len(html)/1000:.0f} kB)")

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if Path(EDGE).exists() and "--pdf" in sys.argv:
    cmd = [EDGE, "--headless", "--disable-gpu", "--no-pdf-header-footer",
           f"--print-to-pdf={PDF}", HTML.as_uri()]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    print("edge exit", r.returncode, r.stderr[-300:] if r.stderr else "")
    if PDF.exists():
        print(f"wrote {PDF} ({PDF.stat().st_size/1024:.0f} kB)")
