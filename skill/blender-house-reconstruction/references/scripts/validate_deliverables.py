# -*- coding: utf-8 -*-
"""Final integrity checks for the Baisha Jiaxu deliverable folder."""
import json
import os
import re
import struct
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
problems = []

required = [
    "index.html", "README.md", "baisha_jiaxu_model.blend", "baisha_jiaxu_model.glb",
    "renders/00_contact_sheet.jpg", "analysis/model_stats.json", "analysis/render_manifest.json",
]
for rel in required:
    p = ROOT / rel
    if not p.exists() or p.stat().st_size == 0:
        problems.append("MISSING " + rel)
    else:
        print("OK  %-36s %10d bytes" % (rel, p.stat().st_size))

# Renders: verify both formats, dimensions, and manifest consistency.
manifest = json.loads((ROOT / "analysis" / "render_manifest.json").read_text(encoding="utf-8"))
for shot in manifest["shots"]:
    for key in ("file_png", "file_jpg"):
        p = ROOT / "renders" / shot[key]
        with Image.open(p) as im:
            im.verify()
        with Image.open(p) as im:
            if list(im.size) != [shot["width"], shot["height"]]:
                problems.append("SIZE %s %s" % (shot[key], im.size))
print("OK  manifest: %d shots" % len(manifest["shots"]))
with Image.open(ROOT / "renders" / "00_contact_sheet.jpg") as im:
    print("OK  contact sheet", im.size, im.mode)

# README relative links must resolve.
readme = (ROOT / "README.md").read_text(encoding="utf-8")
links = re.findall(r"\[[^\]]+\]\(([^)]+)\)", readme)
for link in links:
    if link.startswith(("http://", "https://", "#", "mailto:")):
        continue
    target = ROOT / link.rstrip("/")
    if not target.exists():
        problems.append("README LINK " + link)
print("OK  README links checked:", len(links))

# HTML must be self-contained; all real file links must resolve.
html = (ROOT / "index.html").read_text(encoding="utf-8")
if "{{IMG:" in html:
    problems.append("unresolved template token")
n_data = len(re.findall(r'src="data:image/jpeg;base64,', html))
print("OK  embedded JPEG occurrences:", n_data)
for link in re.findall(r'(?:href|src)="([^"]+)"', html):
    if link.startswith(("data:", "#", "http://", "https://", "mailto:")):
        continue
    if not (ROOT / link).exists():
        problems.append("HTML LINK " + link)

# glTF 2.0 header and JSON chunk.
with open(ROOT / "baisha_jiaxu_model.glb", "rb") as fh:
    magic, version, total = struct.unpack("<4sII", fh.read(12))
    chunk_len, chunk_type = struct.unpack("<II", fh.read(8))
    doc = json.loads(fh.read(chunk_len).decode("utf-8"))
if magic != b"glTF" or version != 2 or total != (ROOT / "baisha_jiaxu_model.glb").stat().st_size:
    problems.append("GLB header mismatch")
print("OK  GLB 2.0 header; meshes=%d nodes=%d materials=%d textures=%d images=%d cameras=%d animations=%d" % (
    len(doc.get("meshes", [])), len(doc.get("nodes", [])), len(doc.get("materials", [])),
    len(doc.get("textures", [])), len(doc.get("images", [])), len(doc.get("cameras", [])), len(doc.get("animations", []))))
print("    extensionsUsed:", doc.get("extensionsUsed", []))
if doc.get("cameras") or doc.get("animations"):
    problems.append("GLB contains cameras or animations contrary to mesh-only export")

# Editable .blend signature.
with open(ROOT / "baisha_jiaxu_model.blend", "rb") as fh:
    sig = fh.read(12)
if not sig.startswith(b"BLENDER"):
    problems.append("BLEND signature missing")
print("OK  BLEND signature:", sig.decode("ascii", "replace").strip())

# No draft renders in final renders folder.
for p in (ROOT / "renders").iterdir():
    if p.name.startswith("preview"):
        problems.append("DRAFT IN RENDERS: " + p.name)

if problems:
    print("FAILED")
    for item in problems:
        print(" -", item)
    sys.exit(1)
print("ALL CHECKS PASSED")
