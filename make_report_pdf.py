"""Turn README.md into a PDF report for the Moodle submission.

    python make_report_pdf.py

Writes ../Jing-Tang-26008680-final-project-report.pdf
"""

import os
import re

import markdown
from xhtml2pdf import pisa

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "README.md")
OUT = os.path.join(os.path.dirname(HERE), "..",
                   "Jing-Tang-26008680-final-project-report.pdf")

CSS = """
@page { size: A4; margin: 2cm 1.8cm; }
body { font-family: Helvetica, Arial, sans-serif; font-size: 10pt; line-height: 1.45; }
h1 { font-size: 20pt; margin: 0 0 4pt 0; }
h2 { font-size: 14pt; margin: 16pt 0 6pt 0; border-bottom: 1px solid #999; padding-bottom: 3pt; }
h3 { font-size: 11.5pt; margin: 12pt 0 4pt 0; }
h4 { font-size: 10.5pt; margin: 10pt 0 3pt 0; }
p { margin: 0 0 6pt 0; text-align: justify; }
code { font-family: Courier, monospace; font-size: 8.5pt; }
pre { font-family: Courier, monospace; font-size: 8pt; background: #f4f4f4;
      padding: 6pt; margin: 6pt 0; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0; font-size: 8.5pt; }
th, td { border: 1px solid #bbb; padding: 3pt 4pt; text-align: left; }
th { background: #eee; }
blockquote { margin: 6pt 12pt; color: #333; border-left: 3px solid #bbb; padding-left: 8pt; }
"""


def main():
    text = open(SRC, encoding="utf-8").read()

    # xhtml2pdf 的内置字体只覆盖 Latin-1，替换掉画不出来的字符
    for bad, good in (("≤", "<="), ("≥", ">="), ("→", "->"), ("←", "<-"),
                      ("−", "-"), ("≈", "~"), ("⇒", "=>"), ("·", "-"),
                      ("│", "|"), ("─", "-"), ("┌", "+"), ("┐", "+"),
                      ("└", "+"), ("┘", "+"), ("▼", "v"), ("▲", "^"),
                      ("▶", ">"), ("◀", "<"), ("…", "...")):
        text = text.replace(bad, good)

    # 第一行是标题，单独提出来
    lines = text.split("\n")
    title = "Debris flow automaton"
    if lines[0].startswith("# "):
        title = lines[0][2:].strip()
        text = "\n".join(lines[1:])

    html_body = markdown.markdown(
        text,
        extensions=["tables", "fenced_code", "sane_lists"],
    )

    html = f"""<html><head><meta charset="utf-8"><style>{CSS}</style></head>
<body><h1>{title}</h1>{html_body}</body></html>"""

    with open(OUT, "wb") as f:
        status = pisa.CreatePDF(html, dest=f, encoding="utf-8")

    if status.err:
        print("PDF finished with", status.err, "errors")
    print(OUT, round(os.path.getsize(OUT) / 1024, 0), "KB")


if __name__ == "__main__":
    main()
