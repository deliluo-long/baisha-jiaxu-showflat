"""Bespoke furniture, soft furnishing and botanical styling for the Baisha Jiaxu show-flat."""
import math, random
from bs_common import *

setup_materials()
random.seed(23)
FUR = "Furniture"
SOFT = "Soft_furnishings"
DEC = "Decor"
RUG = "Rugs"

# extra texture-less studio mats
for nm, col, ro, co in [
    ("lamp_shade", "#F4E4CB", 0.82, 0.0),
    ("linen_light", "#DED2BF", 0.92, 0.0),
    ("velvet_olive", "#6E735D", 0.92, 0.0),
]:
    if nm not in MAT:
        make_mat(nm, col, roughness=ro, coat=co)


def lamp_table(name, x, y, z, shade="lamp_shade", h=0.46):
    cyl(name + "_foot", (x, y, z + .015), .075, .035, "brass", verts=24, bevel=.012, coll=DEC)
    cyl(name + "_neck", (x, y, z + .06), .035, h * .35, "ceramic_sand", verts=24, bevel=.04, coll=DEC)
    cyl(name + "_stem", (x, y, z + h * .42), .013, h * .38, "brass", verts=16, coll=DEC)
    cyl(name + "_shade", (x, y, z + h * .77), .155, .20, shade, verts=32, radius2=.115, bevel=.02, coll=DEC)
    sphere(name + "_glow", (x, y, z + h * .72), .075, "led_soft", scale=(1, 1, 1.2), sub=1, coll=DEC)


def vase(d, name, x, y, z, mat="ceramic_sand", r=.10, h=.33):
    cyl(name + "_belly", (x, y, z + h * .34), r, h * .68, mat, verts=28, radius2=r * .55, bevel=.03, coll=DEC)
    cyl(name + "_neck", (x, y, z + h * .80), r * .36, h * .33, mat, verts=24, bevel=.015, coll=DEC)
    cyl(name + "_lip", (x, y, z + h * .985), r * .46, .028, mat, verts=24, bevel=.008, coll=DEC)


def branch_spray(name, pos, n=8, spread=.45, height=.6, flowers=True, mat_leaf="leaf_sage"):
    bx, by, bz = pos
    for i in range(n):
        a = (-.75 + 1.5 * i / max(1, n - 1)) + random.uniform(-.1, .1)
        reach = spread * random.uniform(.55, 1.05)
        tx, ty, tz = bx + math.sin(a) * reach, by + math.cos(a) * reach * .62, bz + height * random.uniform(.60, 1.0)
        dx, dy, dz = tx - bx, ty - by, tz - bz
        L = max(.05, math.sqrt(dx * dx + dy * dy + dz * dz))
        ob = cyl(name + "_stem_%d" % i, ((bx + tx) / 2, (by + ty) / 2, (bz + tz) / 2), .0065, L, "stem",
                 verts=8, coll=DEC)
        ob.rotation_euler = (math.atan2(math.sqrt(dx * dx + dy * dy), dz), 0,
                             math.atan2(dx, -dy) if abs(dx) + abs(dy) > 1e-5 else 0)
        for j in range(4):
            f = .30 + j * .17
            lx, ly, lz = bx + dx * f, by + dy * f, bz + dz * f
            leaf = sphere(name + "_leaf_%d_%d" % (i, j), (lx, ly, lz), random.uniform(.055, .085),
                          mat_leaf if (i + j) % 2 else "leaf_green",
                          scale=(1.5, .55, .16), sub=1, coll=DEC)
            leaf.rotation_euler = (random.uniform(-.8, .8), random.uniform(-.7, .7),
                                   random.uniform(-2.5, 2.5))
        if flowers:
            fc = random.choice(["flower_cream", "flower_cream", "flower_rose", "flower_yellow"])
            for k in range(3):
                sphere(name + "_bloom_%d_%d" % (i, k), (tx + random.uniform(-.05, .05),
                       ty + random.uniform(-.04, .04), tz + random.uniform(-.05, .05)),
                       random.uniform(.042, .060), fc, scale=(1, 1, .85), sub=1, coll=DEC)


def table_flowers(name, x, y, z, tall=False):
    vase("0", name + "_vase", x, y, z, "ceramic_cream", r=.095 if tall else .08, h=.33 if tall else .24)
    branch_spray(name, (x, y, z + .22), n=11 if tall else 8, spread=.38 if tall else .27,
                 height=.72 if tall else .42, flowers=True, mat_leaf="leaf_sage" if tall else "leaf_green")


def book_stack(name, x, y, z, n=3, w=.29, d=.20, pal=None):
    pal = pal or ["book_cream", "book_sand", "book_ink", "book_rose"]
    for i in range(n):
        box(name + "_%d" % i, (x + random.uniform(-.012, .012), y + random.uniform(-.01, .01), z + .019 + i * .037),
            (w - i * .025, d - i * .012, .033), pal[i % len(pal)], bevel=.008, segments=2,
            rot=(0, 0, math.radians(random.uniform(-10, 10))), coll=DEC)


def make_bed(name, cx, cy, width, length, head_mat="fabric_oat", duvet="fabric_cream", accent=("fabric_sage", "fabric_rose")):
    # Head is toward +Y (north).
    box(name + "_base", (cx, cy, .21), (width + .12, length + .06, .28), "fabric_oat", bevel=.12, segments=4, coll=FUR)
    box(name + "_head", (cx, cy + length / 2 + .06, .78), (width + .24, .16, 1.25), head_mat,
        bevel=.09, segments=4, coll=FUR)
    box(name + "_mattress", (cx, cy, .50), (width, length, .26), "fabric_white", bevel=.10, segments=4, coll=SOFT)
    # puffy duvet: lower and upper padded quilt panels
    box(name + "_duvet_lower", (cx, cy - length * .15, .685), (width + .07, length * .60, .13), duvet,
        bevel=.10, segments=4, coll=SOFT)
    box(name + "_duvet_upper", (cx, cy + length * .115, .70), (width + .06, length * .21, .11), duvet,
        bevel=.10, segments=4, coll=SOFT)
    box(name + "_sheet_fold", (cx, cy + length * .245, .743), (width + .05, .30, .065), "fabric_white",
        bevel=.065, segments=3, coll=SOFT)
    # generous pillows with contrast cushions
    for s in (-1, 1):
        p = sphere(name + "_pillow_%s" % ("L" if s < 0 else "R"),
                   (cx + s * width * .255, cy + length * .335, .777), .26,
                   "fabric_white", scale=(width * .44, .68, .37), sub=2, coll=SOFT)
        p.rotation_euler = (math.radians(-12), 0, math.radians(s * 4))
        q = sphere(name + "_cushion_%s" % ("L" if s < 0 else "R"),
                   (cx + s * width * .20, cy + length * .235, .82), .18,
                   accent[0] if s < 0 else accent[1], scale=(1.1, .50, .74), sub=2, coll=SOFT)
        q.rotation_euler = (math.radians(-22), math.radians(s * 7), math.radians(s * 18))
    throw = box(name + "_throw", (cx - width * .05, cy - length * .30, .76), (width * .69, .46, .035),
                accent[1], bevel=.035, segments=3, rot=(0, 0, math.radians(-8)), coll=SOFT)


def nightstand(name, x, y, top_z=.67, on_left=False):
    box(name + "_body", (x, y, .33), (.48, .42, .50), "oak_light", bevel=.035, segments=3, coll=FUR)
    box(name + "_top", (x, y, .60), (.52, .46, .04), "quartz_cream", bevel=.018, segments=2, coll=FUR)
    box(name + "_drawer", (x, y - .215, .40), (.42, .025, .23), "cabinet_cream", bevel=.012, segments=2, coll=FUR)
    box(name + "_pull", (x, y - .235, .40), (.16, .02, .018), "brass", bevel=.006, coll=FUR)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl(name + "_leg_%s%s" % (sx, sy), (x + sx * .16, y + sy * .14, .11), .022, .18, "oak_dark",
                verts=14, bevel=.01, coll=FUR)
    lamp_table(name + "_lamp", x, y, .62, h=.47)


def dining_chair(name, x, y):
    # Faces +X. Back is on the west side.
    box(name + "_seat", (x, y, .485), (.54, .52, .15), "fabric_cream", bevel=.13, segments=4, coll=FUR)
    back = box(name + "_back", (x - .235, y, .80), (.16, .59, .59), "fabric_cream", bevel=.12, segments=4,
               rot=(0, math.radians(-10), 0), coll=FUR)
    for s in (-1, 1):
        box(name + "_arm_%s" % s, (x + .015, y + s * .295, .67), (.46, .10, .21), "fabric_cream",
            bevel=.10, segments=3, rot=(0, math.radians(-5), 0), coll=FUR)
        for t in (-1, 1):
            cyl(name + "_leg_%s%s" % (s, t), (x + t * .18, y + s * .19, .235), .025, .40, "brass",
                verts=16, bevel=.012, coll=FUR, radius2=.018)
    box(name + "_apron", (x, y, .405), (.44, .45, .03), "fabric_cream", bevel=.02, coll=FUR)


def club_chair(name, x, y, mat="velvet_olive"):
    # Faces +X.
    box(name + "_base", (x, y, .23), (.92, .92, .22), mat, bevel=.09, segments=3, coll=FUR)
    box(name + "_seat", (x + .05, y, .43), (.74, .72, .20), "fabric_cream", bevel=.13, segments=4, coll=SOFT)
    box(name + "_back", (x - .33, y, .70), (.25, .92, .62), mat, bevel=.15, segments=4,
        rot=(0, math.radians(-12), 0), coll=FUR)
    for s in (-1, 1):
        box(name + "_arm_%s" % s, (x - .04, y + s * .43, .57), (.82, .16, .34), mat, bevel=.12, segments=3, coll=FUR)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl(name + "_leg_%s%s" % (sx, sy), (x + sx * .32, y + sy * .32, .10), .024, .16, "brass",
                verts=16, bevel=.012, coll=FUR)
    p = sphere(name + "_pillow", (x - .12, y + .12, .68), .19, "fabric_rose", scale=(.6, 1.0, .85), sub=2, coll=SOFT)
    p.rotation_euler = (math.radians(12), math.radians(-14), 0)


def task_chair(name, x, y):
    # Faces -Y toward desk.
    cyl(name + "_star", (x, y, .38), .30, .045, "brass", verts=18, bevel=.015, coll=FUR)
    for i in range(5):
        a = 2 * math.pi * i / 5
        # short radial feet
        cyl(name + "_leg_%d" % i, (x + math.cos(a) * .21, y + math.sin(a) * .21, .25), .028, .27, "brass",
            verts=14, coll=FUR, radius2=.018)
    box(name + "_seat", (x, y, .55), (.56, .56, .16), "linen_light", bevel=.15, segments=4, coll=FUR)
    box(name + "_back", (x, y + .275, .88), (.54, .14, .56), "linen_light", bevel=.13, segments=4,
        rot=(math.radians(-8), 0, 0), coll=FUR)
    for s in (-1, 1):
        box(name + "_arm_%s" % s, (x + s * .31, y, .71), (.055, .41, .045), "brass", bevel=.02, coll=FUR)
        cyl(name + "_armpost_%s" % s, (x + s * .31, y + .12, .60), .022, .2, "brass", verts=14, coll=FUR)


def simple_side_table(name, x, y, r=.31, h=.48):
    cyl(name + "_top", (x, y, h), r, .045, "stone_dining", verts=40, bevel=.03, coll=FUR)
    cyl(name + "_stem", (x, y, h * .52), r * .34, h * .90, "brass", verts=24, radius2=r * .55, bevel=.025, coll=FUR)
    cyl(name + "_foot", (x, y, .035), r * .74, .035, "brass", verts=30, bevel=.014, coll=FUR)


def rug_rect(name, x, y, w, d, mat="rug_cream", z=.028, rot=0, border=None):
    box(name, (x, y, z), (w, d, .027), mat, bevel=.035, segments=3, rot=(0, 0, rot), coll=RUG)
    if border:
        box(name + "_inner", (x, y, z + .015), (w - .22, d - .22, .014), border, bevel=.025, segments=2,
            rot=(0, 0, rot), coll=RUG)
        box(name + "_centre", (x, y, z + .025), (w - .42, d - .42, .011), mat, bevel=.02, segments=2,
            rot=(0, 0, rot), coll=RUG)


def bowl_of_fruit(name, x, y, z):
    # shallow pedestal bowl
    cyl(name + "_bowl", (x, y, z + .035), .20, .085, "ceramic_cream", verts=36, radius2=.16, bevel=.025, coll=DEC)
    for i in range(7):
        a = 2.1 * i + .4
        rr = .10 if i else 0
        sphere(name + "_fruit_%d" % i, (x + math.cos(a) * rr, y + math.sin(a) * rr, z + .094 + .018 * (i % 2)), .047,
               ["food_bread", "food_cream", "flower_rose", "leaf_green"][i % 4], scale=(1, 1, .9), sub=2, coll=DEC)


# ---------------------------------------------------------------- living / dining
rug_rect("living_rug", 3.65, 2.78, 3.72, 2.85, "rug_cream", rot=math.radians(-5), border="rug_taupe")
rug_rect("living_rug_accent", 3.65, 2.78, 3.0, 2.15, "rug_rose", z=.045, rot=math.radians(-5))

# Long sculptural sofa, facing west toward the feature console.
sx0, sy0 = 4.77, 2.86
box("sofa_base", (sx0, sy0, .24), (1.05, 2.90, .30), "fabric_cream", bevel=.14, segments=5, coll=FUR)
box("sofa_back", (sx0 + .37, sy0, .69), (.25, 2.72, .69), "fabric_cream", bevel=.14, segments=5,
    rot=(0, math.radians(4), 0), coll=FUR)
for i, yy in enumerate((sy0 - .86, sy0, sy0 + .86)):
    box("sofa_seat_%d" % i, (sx0 - .12, yy, .46), (.72, .82, .22), "fabric_cream", bevel=.15, segments=5, coll=SOFT)
    box("sofa_backpad_%d" % i, (sx0 + .18, yy, .72), (.25, .80, .50), "fabric_cream", bevel=.13, segments=4,
        rot=(0, math.radians(9), 0), coll=SOFT)
for s in (-1, 1):
    box("sofa_arm_%s" % s, (sx0 - .02, sy0 + s * 1.36, .51), (.92, .30, .46), "fabric_cream", bevel=.14,
        segments=5, coll=FUR)
for i, (yy, mat) in enumerate(((sy0 - .90, "fabric_sage"), (sy0 - .50, "fabric_rose"),
                               (sy0 + .22, "fabric_oat"), (sy0 + .78, "leather_taupe"))):
    p = sphere("sofa_pillow_%d" % i, (sx0 - .18 + .08 * (i % 2), yy, .69), .23, mat,
               scale=(.60, 1.0, 1.08), sub=2, coll=SOFT)
    p.rotation_euler = (math.radians(-13), math.radians(8 - 5 * i), math.radians(6 * (i - 1)))
box("sofa_throw", (sx0 - .35, sy0 + 1.03, .55), (.045, .62, .56), "fabric_oat", bevel=.06, segments=4,
    rot=(0, math.radians(-7), 0), coll=SOFT)
for sx in (-1, 1):
    for sy in (-1, 1):
        cyl("sofa_leg_%s%s" % (sx, sy), (sx0 + sx * .37, sy0 + sy * 1.18, .085), .035, .17, "brass",
            verts=20, bevel=.016, coll=FUR)

# Coffee table: two sculptural stone pebbles.
ct = sphere("coffee_table_top_large", (3.55, 2.74, .405), .72, "quartz_cream",
            scale=(1.0, 1.35, .085), sub=3, coll=FUR)
cyl("coffee_table_base_large", (3.55, 2.74, .20), .26, .34, "ceramic_sand", verts=36, radius2=.16, bevel=.04, coll=FUR)
cyl("coffee_table_base_foot", (3.55, 2.74, .035), .32, .035, "brass", verts=36, bevel=.02, coll=FUR)
ct2 = sphere("coffee_table_top_small", (2.75, 3.33, .365), .43, "stone_dining",
             scale=(1.0, 1.0, .10), sub=3, coll=FUR)
cyl("coffee_table_base_small", (2.75, 3.33, .19), .14, .32, "brass", verts=28, bevel=.03, coll=FUR)
book_stack("coffee_books", 3.26, 2.66, .444, n=3, w=.34, d=.25, pal=["book_cream", "book_rose", "book_sage"])
vase("1", "coffee_vase", 3.74, 2.96, .452, "ceramic_sage", r=.075, h=.26)
branch_spray("coffee_vase", (3.74, 2.96, .68), n=6, spread=.25, height=.42, flowers=True, mat_leaf="leaf_sage")
bowl_of_fruit("coffee_fruit", 2.75, 3.33, .391)
box("coffee_tray", (2.75, 3.31, .40), (.26, .38, .025), "brass", bevel=.05, segments=2, coll=DEC)

# Reading club chair by the south window
club_chair("reading_chair", 1.57, 1.25, "velvet_olive")
simple_side_table("reading_side", .77, 1.28)
book_stack("reading_books", .77, 1.28, .51, n=2, w=.24, d=.18, pal=["book_ink", "book_cream"])

# Large olive tree in a hand-thrown planter near the window
cyl("olive_planter", (.71, 2.85, .29), .25, .52, "ceramic_sand", verts=32, radius2=.30, bevel=.035, coll=DEC)
cyl("olive_soil", (.71, 2.85, .555), .27, .026, "soil", verts=32, coll=DEC)
cyl("olive_trunk", (.71, 2.85, 1.04), .036, .96, "stem", verts=16, radius2=.025, bevel=.01, coll=DEC)
for i in range(11):
    a = i * 2.39996
    r = .21 + .15 * ((i % 4) / 3)
    zz = 1.22 + .077 * i
    x2, y2 = .71 + math.cos(a) * r, 2.85 + math.sin(a) * r
    cyl("olive_twig_%d" % i, ((.71 + x2) / 2, (2.85 + y2) / 2, (1.0 + zz) / 2), .009,
        math.sqrt((x2 - .71) ** 2 + (y2 - 2.85) ** 2 + (zz - 1.0) ** 2), "stem", verts=10, coll=DEC)
    for j in range(7):
        aa = i * 1.7 + j * 2.1
        rr = .07 + .11 * ((j * 3 % 5) / 5)
        lx, ly, lz = x2 + math.cos(aa) * rr, y2 + math.sin(aa) * rr, zz + .12 * math.sin(j * 1.5)
        ob = sphere("olive_leaf_%d_%d" % (i, j), (lx, ly, lz), random.uniform(.055, .075),
                    "leaf_sage" if (i + j) % 3 else "leaf_green", scale=(1.5, .42, .28), sub=1, coll=DEC)
        ob.rotation_euler = (random.uniform(-.9, .9), random.uniform(-.8, .8), random.uniform(0, 3.1))

# Dining rug, table and seating
rug_rect("dining_rug", 2.42, 6.77, 2.9, 2.62, "rug_rose", z=.027, border="rug_cream")
TAV = (2.37, 6.77, .805)  # top surface
box("dining_top", (2.37, 6.77, .747), (1.04, 2.30, .075), "stone_dining", bevel=.34, segments=6, coll=FUR)
box("dining_oak_inlay", (2.37, 6.77, .700), (.88, 2.12, .030), "oak_warm", bevel=.30, segments=5, coll=FUR)
for yy in (6.04, 7.50):
    cyl("dining_pedestal_%0.2f" % yy, (2.37, yy, .355), .18, .66, "oak_warm", verts=36, radius2=.28, bevel=.045, coll=FUR)
    cyl("dining_pedestal_base_%0.2f" % yy, (2.37, yy, .045), .31, .065, "oak_dark", verts=36, bevel=.024, coll=FUR)
box("dining_plinth_link", (2.37, 6.77, .145), (.58, 1.87, .09), "oak_warm", bevel=.045, segments=3, coll=FUR)
for yy in (5.98, 6.80, 7.56):
    dining_chair("dining_chair_%0.2f" % yy, 1.57, yy)
# Curved fitted banquette on the east side.
box("banquette_plinth", (3.095, 6.78, .20), (.45, 2.12, .34), "oak_warm", bevel=.07, segments=3, coll=FUR)
box("banquette_seat", (3.095, 6.78, .43), (.49, 2.12, .18), "fabric_oat", bevel=.11, segments=4, coll=SOFT)
box("banquette_back", (3.30, 6.78, .71), (.12, 2.12, .56), "fabric_oat", bevel=.09, segments=4,
    rot=(0, math.radians(-8), 0), coll=SOFT)
for i, yy in enumerate((6.32, 7.24)):
    p = sphere("banquette_cushion_%d" % i, (3.125, yy, .65), .22, "fabric_rose" if i else "fabric_sage",
               scale=(.55, 1.05, .9), sub=2, coll=SOFT)
    p.rotation_euler = (math.radians(-14), 0, math.radians(8))

# place settings: six shallow plates, bowls and tumblers
for i, (xx, yy) in enumerate(((1.99, 5.97), (1.99, 6.77), (1.99, 7.57), (2.76, 5.98), (2.76, 6.77), (2.76, 7.57))):
    cyl("plate_%d" % i, (xx, yy, .837), .125, .022, "ceramic_white", verts=36, bevel=.018, coll=DEC)
    cyl("plate_inner_%d" % i, (xx, yy, .851), .095, .009, "ceramic_cream", verts=36, bevel=.012, coll=DEC)
    cyl("bowl_%d" % i, (xx + (.05 if xx > 2.4 else -.04), yy + .10, .872), .056, .064, "ceramic_sand",
        verts=28, radius2=.075, bevel=.015, coll=DEC)
    cyl("tumbler_%d" % i, (xx + (.13 if xx < 2.4 else -.13), yy - .10, .875), .027, .10, "glass_clear",
        verts=24, bevel=.008, coll=DEC)
box("table_runner", (2.37, 6.77, .798), (.30, 1.72, .012), "linen_light", bevel=.006, segments=2, coll=SOFT)
table_flowers("dining_flowers", 2.37, 6.77, .80, tall=True)
for i, yy in enumerate((6.22, 7.28)):
    cyl("dining_candle_%d" % i, (2.58, yy, .865), .027, .13, "candle_wax", verts=20, bevel=.01, coll=DEC)
    cylinder = cyl("dining_candlewick_%d" % i, (2.58, yy, .937), .006, .022, "book_ink", verts=10, coll=DEC)
    sphere("dining_flame_%d" % i, (2.58, yy, .963), .022, "led_warm", scale=(.7, .7, 1.5), sub=1, coll=DEC)

# sculptural brass-and-glass chandelier above the table
for i in range(12):
    a = i * math.pi / 6
    r = .47 if i % 3 else .57
    x, y = 2.37 + math.cos(a) * r, 6.77 + math.sin(a) * r
    zz = 2.26 + .10 * math.sin(i * 1.7)
    cyl("chandelier_glass_%d" % i, (x, y, zz), .022, .30 + .10 * (i % 3), "glass_clear",
        verts=20, bevel=.02, coll=DEC)
    sphere("chandelier_glow_%d" % i, (x, y, zz - .02), .032, "led_soft", scale=(.9, .9, 1.35), sub=1, coll=DEC)
    cyl("chandelier_wire_%d" % i, (x, y, (2.58 + zz) / 2), .004, 2.58 - zz, "brass", verts=8, coll=DEC)
cyl("chandelier_ceiling_plate", (2.37, 6.77, 2.584), .21, .032, "brass", verts=36, bevel=.012, coll=DEC)
cyl("chandelier_ring", (2.37, 6.77, 2.37), .38, .025, "brass", verts=40, coll=DEC)

# ---------------------------------------------------------------- study
box("study_desk_top", (6.30, 1.14, .735), (1.88, .72, .075), "oak_warm", bevel=.13, segments=4, coll=FUR)
box("study_desk_soft_edge", (6.30, 1.14, .685), (1.74, .60, .035), "oak_light", bevel=.12, segments=3, coll=FUR)
for xx in (5.60, 7.00):
    cyl("study_desk_leg_%0.2f" % xx, (xx, 1.14, .36), .055, .68, "brass", verts=24, radius2=.035, bevel=.02, coll=FUR)
    box("study_desk_foot_%0.2f" % xx, (xx, 1.14, .025), (.11, .54, .05), "brass", bevel=.025, coll=FUR)
task_chair("study_chair", 6.32, 1.87)
book_stack("study_open_books", 5.98, 1.11, .776, n=2, w=.32, d=.25, pal=["book_cream", "book_ink"])
box("study_laptop_base", (6.55, 1.08, .779), (.38, .26, .018), "black_metal", bevel=.01, segments=2, coll=DEC)
box("study_laptop_screen", (6.55, 1.205, .884), (.38, .018, .24), "black_glass", bevel=.012, segments=2,
    rot=(math.radians(-15), 0, 0), coll=DEC)
cyl("study_lamp_base", (7.04, 1.34, .787), .073, .035, "brass", verts=24, bevel=.012, coll=DEC)
cyl("study_lamp_stem", (7.04, 1.34, .92), .012, .26, "brass", verts=16, coll=DEC)
cyl("study_lamp_shade", (7.04, 1.34, 1.10), .13, .18, "lamp_shade", verts=32, radius2=.08, bevel=.02, coll=DEC)
sphere("study_lamp_glow", (7.04, 1.34, 1.07), .052, "led_soft", sub=1, coll=DEC)
vase("2", "study_pen_cup", 5.57, 1.31, .78, "ceramic_sage", r=.043, h=.11)
for i in range(3):
    cyl("study_pencil_%d" % i, (5.57 + (i - 1) * .016, 1.31 + (i - 1) * .01, .89), .007, .18,
        ["oak_light", "brass", "book_ink"][i], verts=8, coll=DEC)

# ---------------------------------------------------------------- bedroom 2
rug_rect("bed2_rug", 7.67, 7.18, 2.24, 1.92, "rug_cream", z=.028, border="rug_rose")
make_bed("bed2", 7.62, 7.26, 1.55, 2.00, "fabric_mocha", "fabric_oat", ("fabric_sage", "fabric_rose"))
nightstand("bed2_ns", 8.60, 8.45, on_left=False)
# small sculpture and tray on dresser
vase("3", "bed2_dresser_vase", 6.65, 7.62, .92, "ceramic_cream", r=.09, h=.28)
branch_spray("bed2_dresser_vase", (6.65, 7.62, 1.1), n=5, spread=.23, height=.42, flowers=True, mat_leaf="leaf_sage")
cyl("bed2_dresser_tray", (6.65, 8.06, .922), .11, .022, "brass", verts=28, bevel=.008, coll=DEC)
box("bed2_dresser_book", (6.65, 8.07, .955), (.21, .16, .035), "book_cream", bevel=.01, coll=DEC)

# ---------------------------------------------------------------- master suite
rug_rect("master_rug", 9.42, 2.55, 3.15, 2.68, "rug_taupe", z=.027, border="rug_cream")
make_bed("master", 9.48, 2.55, 1.85, 2.12, "fabric_cream", "fabric_cream", ("fabric_rose", "fabric_taupe"))
nightstand("master_ns_l", 8.29, 3.54, on_left=True)
nightstand("master_ns_r", 10.57, 3.54, on_left=False)
# cushioned boudoir stool + folded linen at foot
box("master_bench", (9.48, 1.17, .245), (1.36, .44, .22), "fabric_rose", bevel=.10, segments=4, coll=FUR)
for xx in (8.94, 10.02):
    for yy in (1.02, 1.32):
        cyl("master_bench_leg_%0.2f_%0.2f" % (xx, yy), (xx, yy, .065), .026, .13, "brass", verts=16, bevel=.01, coll=FUR)
box("master_bench_linen", (9.72, 1.17, .385), (.46, .36, .075), "fabric_white", bevel=.04, segments=3,
    rot=(0, 0, math.radians(8)), coll=SOFT)
vase("4", "master_dresser_vase", 8.02, 4.15, .05, "ceramic_white", r=.07, h=.22) if False else None
table_flowers("master_bedside", 10.57, 3.54, .62, tall=False)

# ---------------------------------------------------------------- entry, public bath, master bath
# public bathroom
PBX0, PBX1, PBY0, PBY1 = 4.52, 6.20, 5.72, 8.88
box("pb_shower_tray", (5.35, 8.22, .041), (1.62, 1.38, .06), "bath_stone_light", bevel=.025, segments=3, coll=FUR)
box("pb_shower_drain", (5.35, 8.72, .078), (.72, .030, .012), "black_metal", bevel=.01, coll=FUR)
box("pb_shower_glass", (5.58, 7.55, 1.26), (.86, .018, 2.25), "glass_clear", bevel=.005, coll="Glazing")
box("pb_shower_glass_post", (6.02, 7.55, 1.27), (.035, .035, 2.31), "black_metal", bevel=.009, coll=FUR)
cyl("pb_rain_arm", (5.12, 8.73, 2.33), .018, .57, "brass", verts=16, rot=(math.radians(90), 0, 0), coll=FUR)
cyl("pb_rain_head", (5.12, 8.46, 2.34), .135, .035, "brass", verts=32, bevel=.018, coll=FUR)
cyl("pb_handrail", (4.65, 8.15, 1.66), .016, .93, "chrome", verts=16, coll=FUR)
cyl("pb_handheld", (4.69, 8.15, 1.83), .033, .23, "chrome", verts=24, rot=(math.radians(12), 0, 0), coll=FUR)
cyl("pb_shower_valve", (4.66, 8.15, 1.28), .065, .045, "chrome", verts=28, rot=(0, math.radians(90), 0), coll=FUR)
# vanity along west side, circular mirror, wall-hung toilet on east
box("pb_vanity_body", (4.83, 6.53, .44), (.48, .99, .77), "cabinet_cream", bevel=.025, segments=3, coll=FUR)
box("pb_vanity_top", (4.83, 6.53, .845), (.52, 1.03, .045), "quartz_cream", bevel=.025, segments=3, coll=FUR)
sphere("pb_basin", (4.84, 6.53, .878), .245, "ceramic_white", scale=(.82, 1.0, .18), sub=2, coll=FUR)
cyl("pb_basin_inner", (4.84, 6.53, .902), .15, .010, "water", verts=36, coll=FUR)
cyl("pb_faucet_base", (4.67, 6.53, .89), .025, .12, "brass", verts=20, coll=FUR)
cyl("pb_faucet_curve", (4.69, 6.53, .977), .015, .21, "brass", verts=16, rot=(0, math.radians(75), 0), coll=FUR)
cyl("pb_faucet_tip", (4.77, 6.53, .945), .015, .055, "brass", verts=16, coll=FUR)
cyl("pb_mirror", (4.565, 6.53, 1.56), .38, .024, "mirror", verts=56, rot=(0, math.radians(90), 0), coll=DEC)
cyl("pb_mirror_frame", (4.55, 6.53, 1.56), .405, .018, "brass", verts=56, rot=(0, math.radians(90), 0), coll=DEC)
# toilet
sphere("pb_toilet_bowl", (5.72, 7.02, .36), .30, "ceramic_white", scale=(1.0, .78, .62), sub=2, coll=FUR)
box("pb_toilet_tank", (5.95, 7.02, .55), (.20, .48, .57), "ceramic_white", bevel=.10, segments=4, coll=FUR)
box("pb_toilet_seat", (5.74, 7.02, .535), (.50, .46, .04), "ceramic_white", bevel=.11, segments=4, coll=FUR)
box("pb_toilet_top", (5.96, 7.02, .85), (.20, .42, .025), "brass", bevel=.06, segments=2, coll=FUR)
box("pb_towel_rail", (4.58, 7.10, 1.20), (.035, .50, .035), "brass", bevel=.01, coll=FUR)
box("pb_towel", (4.59, 7.10, 1.05), (.05, .40, .28), "fabric_white", bevel=.035, segments=3, coll=SOFT)
box("pb_bathmat", (5.45, 6.12, .031), (.50, .85, .024), "rug_taupe", bevel=.035, segments=2, coll=SOFT)

# master bath (x 9.56..10.92, y5.7..8.86)
box("mb_shower_tray", (10.18, 8.23, .040), (1.26, 1.22, .06), "bath_stone_light", bevel=.02, segments=3, coll=FUR)
box("mb_shower_glass", (10.23, 7.63, 1.24), (.88, .018, 2.20), "glass_clear", bevel=.005, coll="Glazing")
box("mb_shower_post", (10.66, 7.63, 1.25), (.032, .032, 2.27), "black_metal", bevel=.008, coll=FUR)
cyl("mb_rain_arm", (10.21, 8.73, 2.31), .015, .41, "brass", verts=16, rot=(math.radians(90), 0, 0), coll=FUR)
cyl("mb_rain_head", (10.21, 8.51, 2.32), .125, .03, "brass", verts=32, bevel=.017, coll=FUR)
cyl("mb_handrail", (9.72, 8.13, 1.65), .015, .90, "chrome", verts=16, coll=FUR)
cyl("mb_handheld", (9.76, 8.13, 1.82), .03, .22, "chrome", verts=24, rot=(math.radians(12), 0, 0), coll=FUR)
cyl("mb_shower_valve", (9.72, 8.13, 1.27), .053, .04, "chrome", verts=28, rot=(0, math.radians(90), 0), coll=FUR)
box("mb_vanity_body", (9.84, 6.55, .44), (.48, 1.00, .77), "cabinet_cream", bevel=.025, segments=3, coll=FUR)
box("mb_vanity_top", (9.84, 6.55, .845), (.52, 1.04, .045), "quartz_cream", bevel=.025, segments=3, coll=FUR)
sphere("mb_basin", (9.85, 6.55, .878), .245, "ceramic_white", scale=(.82, 1.0, .18), sub=2, coll=FUR)
cyl("mb_basin_inner", (9.85, 6.55, .902), .15, .010, "water", verts=36, coll=FUR)
cyl("mb_faucet_base", (9.68, 6.55, .89), .025, .12, "brass", verts=20, coll=FUR)
cyl("mb_faucet_curve", (9.70, 6.55, .977), .015, .21, "brass", verts=16, rot=(0, math.radians(75), 0), coll=FUR)
cyl("mb_faucet_tip", (9.78, 6.55, .945), .015, .055, "brass", verts=16, coll=FUR)
cyl("mb_mirror", (9.57, 6.55, 1.56), .36, .024, "mirror", verts=56, rot=(0, math.radians(90), 0), coll=DEC)
cyl("mb_mirror_frame", (9.555, 6.55, 1.56), .385, .018, "brass", verts=56, rot=(0, math.radians(90), 0), coll=DEC)
sphere("mb_toilet_bowl", (10.67, 7.10, .36), .28, "ceramic_white", scale=(.80, .95, .62), sub=2, coll=FUR)
box("mb_toilet_tank", (10.87, 7.10, .55), (.12, .46, .57), "ceramic_white", bevel=.08, segments=4, coll=FUR)
box("mb_toilet_seat", (10.67, 7.10, .534), (.45, .48, .04), "ceramic_white", bevel=.11, segments=4, coll=FUR)
box("mb_towel_rail", (9.64, 7.07, 1.15), (.035, .48, .035), "brass", bevel=.01, coll=FUR)
box("mb_towel", (9.65, 7.07, 1.00), (.05, .37, .27), "fabric_sage", bevel=.035, segments=3, coll=SOFT)
box("mb_bathmat", (10.13, 6.12, .031), (.46, .80, .024), "rug_taupe", bevel=.035, segments=2, coll=SOFT)

# ---------------------------------------------------------------- curtains & soft story
# South living / study sliding doors: generous sheer pinches at both ends, open in centre.
plane_wave_curtain("south_sheer_left", .31, 1.10, .275, .075, 2.56, "sheer_white", amp=.055, folds=9)
plane_wave_curtain("south_sheer_right", 6.20, 7.30, .275, .075, 2.56, "sheer_white", amp=.055, folds=10)
plane_wave_curtain("south_drape_left", .255, .68, .23, .055, 2.56, "drape_cream", amp=.045, folds=4)
plane_wave_curtain("south_drape_right", 6.82, 7.37, .23, .055, 2.56, "drape_cream", amp=.045, folds=5)
# master window
plane_wave_curtain("master_sheer_l", 8.02, 8.30, .285, .08, 2.54, "sheer_white", amp=.035, folds=4)
plane_wave_curtain("master_sheer_r", 10.37, 10.78, .285, .08, 2.54, "sheer_white", amp=.035, folds=5)
plane_wave_curtain("master_drape_l", 7.99, 8.18, .235, .07, 2.56, "drape_taupe", amp=.025, folds=2)
# bedroom 2 north window
plane_wave_curtain("bed2_sheer_l", 6.37, 6.70, 8.935, .08, 2.54, "sheer_white", amp=.035, folds=4, coll=SOFT)
plane_wave_curtain("bed2_sheer_r", 8.47, 8.80, 8.935, .08, 2.54, "sheer_white", amp=.035, folds=4, coll=SOFT)
plane_wave_curtain("bed2_drape_r", 8.61, 8.87, 8.90, .07, 2.56, "drape_cream", amp=.028, folds=3, coll=SOFT)
# service balcony linen curtains to screen laundry appliances
plane_wave_curtain("balcony_curtain", 2.70, 5.30, 9.96, .12, 2.50, "sheer_white", amp=.05, folds=15, coll=SOFT)

# entry bench cushion and round mirror-like console detail
box("entry_bench_cushion", (1.74, 10.04, .49), (1.10, .38, .11), "fabric_rose", bevel=.055, segments=3, coll=SOFT)
box("entry_bench_pillow", (1.85, 10.04, .61), (.22, .30, .20), "fabric_oat", bevel=.09, segments=3,
    rot=(0, 0, math.radians(-12)), coll=SOFT)

# a few extra objet on coffee and console not already placed in joinery stage
box("entry_console_book", (.39, 9.17, .86), (.21, .29, .04), "book_rose", bevel=.01, coll=DEC)
vase("5", "entry_console_ceramic", .39, 9.51, .83, "ceramic_sage", r=.10, h=.34)
branch_spray("entry_console_ceramic", (.39, 9.51, 1.08), n=7, spread=.28, height=.55, flowers=True, mat_leaf="leaf_green")

save_blend()
print("FURNITURE DONE", len(bpy.data.objects), "objects")
