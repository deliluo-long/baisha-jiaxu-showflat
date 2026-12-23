# -*- coding: utf-8 -*-
"""Build web-ready JPEG copies and a labelled contact sheet from final renders."""
import os
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RENDERS = os.path.join(ROOT, "renders")

SHOTS = [
    ("01_hero_living", "01  客厅", "LIVING ROOM"),
    ("02_kitchen_dining", "02  开放餐厨", "KITCHEN & DINING"),
    ("03_dining_detail", "03  餐桌近景", "DINING DETAIL"),
    ("04_master_bedroom", "04  主卧", "MASTER BEDROOM"),
    ("05_secondary_bedroom", "05  次卧", "SECONDARY BEDROOM"),
    ("06_study_nook", "06  书房角", "STUDY NOOK"),
    ("07_bathroom", "07  卫生间", "BATHROOM"),
    ("08_cutaway_plan", "08  俯视剖切", "CUTAWAY PLAN"),
    ("09_cutaway_iso", "09  轴测剖切", "CUTAWAY ISOMETRIC"),
]

CN = r"C:\Windows\Fonts\msyh.ttc"
CN_B = r"C:\Windows\Fonts\msyhbd.ttc"
EN = r"C:\Windows\Fonts\segoeui.ttf"
EN_B = r"C:\Windows\Fonts\segoeuib.ttf"


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.truetype(CN, size)


# JPEG copies for convenient sharing; original PNGs are preserved untouched.
for stem, _, _ in SHOTS:
    src = os.path.join(RENDERS, stem + ".png")
    dst = os.path.join(RENDERS, stem + ".jpg")
    im = Image.open(src).convert("RGB")
    if im.width > 1600:
        im.thumbnail((1600, 1600), Image.LANCZOS)
    im.save(dst, "JPEG", quality=94, subsampling=0, optimize=True, progressive=True)
    print("JPG", os.path.basename(dst), os.path.getsize(dst))

# Contact sheet — 3 × 3 editorial grid including the cutaway isometric.
W = 2400
bg = (21, 18, 15)

# restrained editorial header
cream = (244, 236, 224)
sand = (192, 169, 137)
sage = (149, 165, 136)
muted = (147, 137, 123)
line = (58, 50, 41)

x0, y0 = 82, 218
gap_x = 28
cols = 3
tw = (W - 2 * x0 - gap_x * (cols - 1)) // cols
ph = 472
label_h = 40
row_gap = 34
th = ph + label_h
rows = (len(SHOTS) + cols - 1) // cols
last_bottom = y0 + (rows - 1) * (th + row_gap) + th
line_y = last_bottom + 34
H = line_y + 104
canvas = Image.new("RGB", (W, H), bg)
d = ImageDraw.Draw(canvas)
d.text((82, 54), "BAISHA JIAXU  /  SPATIAL RECONSTRUCTION", font=font(EN, 25), fill=sand)
d.text((78, 92), "白沙珈序 · 样板间", font=font(CN_B, 70), fill=cream)
d.text((W - 82, 82), "VISUAL REPORT", font=font(EN_B, 26), fill=sand, anchor="ra")
d.text((W - 82, 122), "9 VIEWS  /  102–103 m²", font=font(EN, 23), fill=muted, anchor="ra")
d.line((82, 190, W - 82, 190), fill=line, width=2)

for i, (stem, cn, en) in enumerate(SHOTS):
    col = i % cols
    row = i // cols
    x = x0 + col * (tw + gap_x)
    y = y0 + row * (th + row_gap)
    im = Image.open(os.path.join(RENDERS, stem + ".jpg")).convert("RGB")
    # all views fit inside the same tile; square plan is centred in a warm matte.
    tile_bg = (29, 25, 21)
    panel = Image.new("RGB", (tw, ph), tile_bg)
    # For the square top view, intentionally use a taller crop without cropping any of the plan.
    if stem in ("08_cutaway_plan", "09_cutaway_iso"):
        fit = ImageOps.contain(im, (tw, ph), Image.LANCZOS)
        panel.paste(fit, ((tw - fit.width) // 2, (ph - fit.height) // 2))
    else:
        fit = ImageOps.fit(im, (tw, ph), Image.LANCZOS, centering=(0.5, 0.5))
        panel.paste(fit, (0, 0))
    canvas.paste(panel, (x, y))
    d.rectangle((x, y + ph, x + tw - 1, y + ph + 39), fill=(26, 22, 18))
    d.text((x + 15, y + ph + 3), cn, font=font(CN_B, 25), fill=cream)
    d.text((x + tw - 14, y + ph + 9), en, font=font(EN, 17), fill=muted, anchor="ra")

d.line((82, line_y, W - 82, line_y), fill=line, width=2)
d.text((82, line_y + 18), "WARM MINIMALISM  /  OAK · TRAVERTINE · BOUCLÉ", font=font(EN, 22), fill=sand)
d.text((W - 82, line_y + 18), "Concept reconstruction · Based on floor plan & reference imagery", font=font(EN, 22), fill=muted, anchor="ra")

out = os.path.join(RENDERS, "00_contact_sheet.jpg")
canvas.save(out, "JPEG", quality=93, subsampling=0, optimize=True)
print("CONTACT SHEET", out, os.path.getsize(out))
