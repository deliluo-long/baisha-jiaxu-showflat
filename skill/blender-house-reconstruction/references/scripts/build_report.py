# -*- coding: utf-8 -*-
"""Assemble the self-contained presentation report from the HTML template and JPEG renders."""
import base64
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(ROOT, "scripts", "report_template.html")
OUTPUT = os.path.join(ROOT, "index.html")
RENDERS = os.path.join(ROOT, "renders")

with open(TEMPLATE, "r", encoding="utf-8") as fh:
    html = fh.read()

tokens = set(re.findall(r"\{\{IMG:([^}]+)\}\}", html))
missing = []
for name in sorted(tokens):
    path = os.path.join(RENDERS, name + ".jpg")
    if not os.path.exists(path):
        missing.append(path)
        continue
    with open(path, "rb") as fh:
        payload = base64.b64encode(fh.read()).decode("ascii")
    html = html.replace("{{IMG:" + name + "}}", "data:image/jpeg;base64," + payload)
    print("embedded", name + ".jpg", len(payload) // 1024, "kB base64")

if missing:
    raise RuntimeError("Missing report images: " + ", ".join(missing))
if "{{IMG:" in html:
    raise RuntimeError("Unresolved image token remains in report")

with open(OUTPUT, "w", encoding="utf-8", newline="\n") as fh:
    fh.write(html)
print("REPORT", OUTPUT, len(html.encode("utf-8")), "bytes")
