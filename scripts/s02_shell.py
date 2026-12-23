"""Stage 02 - slabs, walls, window openings, glazing, doors and ceiling shells."""
import bpy, sys, importlib, math, os
from mathutils import Vector, Euler
sys.path.insert(0, os.path.dirname(__file__))
import bs_common
importlib.reload(bs_common)
from bs_common import *

setup_materials()
ARCH = "Architecture"
CEIL = "Ceilings"
GLAZ = "Glazing"
DOORS = "Doors"


def floor_rect(name, x0, x1, y0, y1, mat, z=0.0, thick=0.022, coll=ARCH):
    return box(name, ((x0+x1)/2, (y0+y1)/2, z-thick/2),
               (x1-x0, y1-y0, thick), mat, bevel=0.003, segments=1, coll=coll)


def wall_x(name, x0, x1, y, z0=0.0, z1=2.78, thick=0.14, mat="wall_ivory"):
    return box(name, ((x0+x1)/2, y, (z0+z1)/2), (x1-x0, thick, z1-z0), mat,
               bevel=0.004, segments=1, coll=ARCH)


def wall_y(name, x, y0, y1, z0=0.0, z1=2.78, thick=0.14, mat="wall_ivory"):
    return box(name, (x, (y0+y1)/2, (z0+z1)/2), (thick, y1-y0, z1-z0), mat,
               bevel=0.004, segments=1, coll=ARCH)


def window_x(name, x0, x1, y, z0, z1, mullions=1, frame="black_metal",
             thick=0.045, glass="glass_clear"):
    """Glazed opening in a wall running along X."""
    w = x1-x0; h = z1-z0; xc=(x0+x1)/2
    # glass sheet
    box(name+"_glass", (xc, y, (z0+z1)/2), (w-0.035, 0.010, h-0.035), glass,
        bevel=0.0, segments=1, coll=GLAZ)
    # frame: top/bottom and sides
    for i,(zz,sz) in enumerate([(z0+0.024,0.048),(z1-0.024,0.048)]):
        box(name+"_rail%d"%i, (xc,y,zz), (w, thick, sz), frame, bevel=0.006, coll=GLAZ)
    for i,xx in enumerate([x0+0.024,x1-0.024]):
        box(name+"_jamb%d"%i, (xx,y,(z0+z1)/2), (0.048,thick,h), frame, bevel=0.006, coll=GLAZ)
    if mullions:
        for i in range(1,mullions+1):
            xx = x0 + w*i/(mullions+1)
            box(name+"_mullion%d"%i, (xx,y,(z0+z1)/2), (0.034,thick,h), frame,
                bevel=0.004, coll=GLAZ)


def window_y(name, x, y0, y1, z0, z1, mullions=0, frame="black_metal",
             thick=0.045, glass="glass_clear"):
    """Glazed opening in a wall running along Y."""
    w=y1-y0; h=z1-z0; yc=(y0+y1)/2
    box(name+"_glass", (x,yc,(z0+z1)/2), (0.010,w-0.035,h-0.035), glass,
        bevel=0.0, segments=1, coll=GLAZ)
    for i,(zz,sz) in enumerate([(z0+0.024,0.048),(z1-0.024,0.048)]):
        box(name+"_rail%d"%i, (x,yc,zz), (thick,w,sz), frame, bevel=0.006, coll=GLAZ)
    for i,yy in enumerate([y0+0.024,y1-0.024]):
        box(name+"_jamb%d"%i, (x,yy,(z0+z1)/2), (thick,0.048,h), frame, bevel=0.006, coll=GLAZ)
    if mullions:
        for i in range(1,mullions+1):
            yy=y0+w*i/(mullions+1)
            box(name+"_mullion%d"%i, (x,yy,(z0+z1)/2), (thick,0.034,h), frame,
                bevel=0.004, coll=GLAZ)


def door_frame_x(name, x0, x1, y, h=2.15, thick=0.14, mat="oak_warm"):
    # side jambs and head
    for i,xx in enumerate([x0-0.025,x1+0.025]):
        box(name+"_jamb%d"%i, (xx,y,h/2), (0.055,thick+0.02,h), mat, bevel=0.006, coll=DOORS)
    box(name+"_head", ((x0+x1)/2,y,h+0.025), (x1-x0+0.11,thick+0.02,0.055), mat, bevel=0.006, coll=DOORS)


def swing_door(name, hinge, width, angle_deg, mat="oak_light", thick=0.042, height=2.11, z0=0.015):
    """Door hinge in XY, leaf initially along +X, rotated about Z."""
    a = math.radians(angle_deg)
    cx = hinge[0] + math.cos(a)*width/2
    cy = hinge[1] + math.sin(a)*width/2
    leaf = box(name, (cx,cy,z0+height/2), (width,thick,height), mat, bevel=0.015,
               segments=2, rot=(0,0,a), coll=DOORS)
    # thin inset mouldings and vertical brushed pull
    for s in (-1,1):
        panel_cx = cx + (-math.sin(a))*s*0.0
        # decorative groove strips running along leaf
    hx = hinge[0] + math.cos(a)*0.09
    hy = hinge[1] + math.sin(a)*0.09
    cyl(name+"_pull", (hx - math.sin(a)*0.04, hy + math.cos(a)*0.04, 1.00), 0.012, 0.20,
        "brass", verts=12, coll=DOORS)
    return leaf


# ---------------------------------------------------------------------------
# Floor slabs and finishes
# ---------------------------------------------------------------------------
floor_rect("slab_living", 0.1, 11.1, 0.1, 9.04, "concrete", z=-0.035, thick=0.15)
floor_rect("slab_foyer", 0.1, 2.62, 9.04, 10.18, "concrete", z=-0.035, thick=0.15)
floor_rect("slab_service", 2.62, 5.40, 9.04, 10.16, "concrete", z=-0.035, thick=0.15)

# public zones - polished warm porcelain
floor_rect("floor_ldk_study", 0.20, 7.47, 1.30, 9.03, "floor_porcelain", z=0.002)
floor_rect("floor_entry_dining", 0.20, 4.50, 5.58, 10.16, "floor_porcelain", z=0.003)
floor_rect("floor_corridor", 4.50, 10.95, 5.54, 5.62, "floor_porcelain", z=0.002)
# room-specific finishes
floor_rect("floor_master", 7.56, 10.93, 1.31, 5.51, "floor_oak", z=0.005)
floor_rect("floor_bedroom2", 6.41, 9.34, 5.61, 8.97, "floor_oak", z=0.005)
floor_rect("floor_bath_public", 4.62, 6.24, 5.61, 8.97, "floor_bath", z=0.004)
floor_rect("floor_bath_master", 9.49, 10.93, 5.61, 8.97, "floor_bath", z=0.004)
floor_rect("floor_balcony_south", 0.20, 7.42, 0.20, 1.28, "floor_balcony", z=0.003)
floor_rect("floor_service", 2.68, 5.34, 9.10, 10.10, "floor_balcony", z=0.003)
floor_rect("floor_lobby", 0.22, 2.50, 10.22, 12.00, "floor_balcony", z=0.0)

# exterior wall faces the outer footprint. South (y=0.10) is mostly glazing.
# Living + study: floor-to-ceiling sliding glass wall behind sheer curtains.
box("south_glass_header", (3.81, 0.10, 2.67), (7.30, 0.22, 0.22), "wall_ivory", bevel=0.005, coll=ARCH)
box("south_glass_threshold", (3.81, 0.10, 0.035), (7.30, 0.22, 0.07), "cabinet_cream", bevel=0.01, coll=ARCH)
# four sliding glass bays
for i in range(4):
    x0 = 0.20 + i*1.795
    window_x("south_slider_%d"%i, x0, x0+1.795, 0.115, 0.06, 2.58, mullions=0,
             frame="champagne", thick=0.05, glass="glass_clear")
# master bedroom south (not full height)
box("south_master_wall_left", (7.80, 0.10, 1.39), (0.70, 0.22, 2.78), "wall_ivory", bevel=0.004, coll=ARCH)
box("south_master_wall_right", (10.70, 0.10, 1.39), (0.34, 0.22, 2.78), "wall_ivory", bevel=0.004, coll=ARCH)
box("south_master_sill", (9.40, 0.10, 0.155), (2.26, 0.22, 0.29), "cabinet_cream", bevel=0.004, coll=ARCH)
box("south_master_head", (9.40, 0.10, 2.665), (2.26, 0.22, 0.21), "wall_ivory", bevel=0.004, coll=ARCH)
window_x("south_master_window", 8.29, 10.51, 0.115, 0.30, 2.56, mullions=1,
         frame="champagne", thick=0.05)

# West exterior wall, with a small black-framed kitchen window near sink.
wall_y("west_wall_low", 0.10, 0.0, 7.95, 0.0, 2.78, 0.22)
wall_y("west_wall_sill", 0.10, 7.95, 8.85, 0.0, 1.05, 0.22)
wall_y("west_wall_header", 0.10, 7.95, 8.85, 2.40, 2.78, 0.22)
wall_y("west_wall_high", 0.10, 8.85, 10.18, 0.0, 2.78, 0.22)
window_y("west_kitchen_window", 0.10, 7.96, 8.84, 1.05, 2.40, mullions=1,
         frame="black_metal", thick=0.055)
# West wall next to lobby / lift shaft (kept solid)
wall_y("west_wall_lobby", 0.10, 10.18, 14.25, 0.0, 2.90, 0.22)

# East outer wall.
wall_y("east_wall", 11.0, 0.0, 9.04, 0.0, 2.78, 0.22)

# Main northern exterior wall (x >= 4.50), broken by public-bath slit,
# bedroom window, and master-bath slit.
wall_x("north_wall_4_5", 4.50, 5.18, 9.07, 0, 2.78, 0.16)
wall_x("north_wall_bath1_sill", 5.18, 5.62, 9.07, 0, 1.48, 0.16)
wall_x("north_wall_bath1_head", 5.18, 5.62, 9.07, 2.32, 2.78, 0.16)
wall_x("north_wall_5_62", 5.62, 6.72, 9.07, 0, 2.78, 0.16)
wall_x("north_wall_bed2_sill", 6.72, 8.50, 9.07, 0, 0.45, 0.16)
wall_x("north_wall_bed2_head", 6.72, 8.50, 9.07, 2.45, 2.78, 0.16)
wall_x("north_wall_8_5", 8.50, 10.07, 9.07, 0, 2.78, 0.16)
wall_x("north_wall_bath2_sill", 10.07, 10.54, 9.07, 0, 1.45, 0.16)
wall_x("north_wall_bath2_head", 10.07, 10.54, 9.07, 2.32, 2.78, 0.16)
wall_x("north_wall_10_54", 10.54, 11.0, 9.07, 0, 2.78, 0.16)
window_x("bed2_north_window", 6.73, 8.49, 9.07, 0.45, 2.45, mullions=1,
         frame="champagne", thick=0.07)
window_x("bath1_high_window", 5.19, 5.61, 9.07, 1.48, 2.32, mullions=0,
         frame="black_metal", thick=0.05, glass="glass_frost")
window_x("bath2_high_window", 10.08, 10.53, 9.07, 1.45, 2.32, mullions=0,
         frame="black_metal", thick=0.05, glass="glass_frost")

# Kitchen's north glazing to service balcony: wide black-framed folding/sliding bay.
box("kitchen_balcony_header", (3.58, 9.035, 2.645), (1.95, 0.14, 0.27), "wall_ivory", bevel=0.004, coll=ARCH)
box("kitchen_balcony_jamb_w", (2.64, 9.035, 1.39), (0.10, 0.14, 2.78), "wall_ivory", bevel=0.004, coll=ARCH)
box("kitchen_balcony_jamb_e", (4.50, 9.035, 1.39), (0.10, 0.14, 2.78), "wall_ivory", bevel=0.004, coll=ARCH)
for i in range(3):
    a = 2.76 + i*0.56
    window_x("balcony_fold_glass_%d"%i, a, a+0.56, 9.04, 0.05, 2.51, mullions=0,
             frame="black_metal", thick=0.042, glass="glass_clear")
box("kitchen_balcony_rail", (3.57, 9.04, 3.525), (1.70, 0.055, 0.045), "black_metal", bevel=0.003, coll=GLAZ)

# Service balcony shell: glazed north end and white heavy frames.
box("service_low_plinth", (4.01, 10.13, 0.43), (2.76, 0.13, 0.86), "wall_ivory", bevel=0.006, coll=ARCH)
box("service_header", (4.01, 10.13, 2.665), (2.76, 0.16, 0.24), "wall_ivory", bevel=0.005, coll=ARCH)
for i in range(4):
    a=2.68+i*0.67
    window_x("service_north_win_%d"%i, a, a+0.67, 10.13, 0.86, 2.55, mullions=0,
             frame="cabinet_cream", thick=0.055, glass="glass_clear")
wall_y("service_east_wall", 5.38, 9.04, 10.16, 0.0, 2.78, 0.14)
wall_y("service_west_wall", 2.63, 9.05, 10.16, 0.0, 2.78, 0.14)

# Lift lobby, shaft outer walls and entrance.
box("lobby_east_wall", (2.53, 11.16, 1.44), (0.20, 2.88, 2.88), "wall_ivory", bevel=0.005, coll=ARCH)
box("lobby_north_wall", (1.32, 14.14, 1.45), (2.42, 0.22, 2.90), "wall_ivory", bevel=0.005, coll=ARCH)
box("lobby_south_header", (1.32, 10.19, 2.70), (2.45, 0.24, 0.17), "wall_ivory", bevel=0.004, coll=ARCH)
box("lobby_south_jamb_w", (0.29, 10.19, 1.35), (0.24, 0.24, 2.70), "wall_ivory", bevel=0.004, coll=ARCH)
box("lobby_south_jamb_e", (2.25, 10.19, 1.35), (0.55, 0.24, 2.70), "wall_ivory", bevel=0.004, coll=ARCH)
box("lift_front_wall", (1.32, 12.06, 1.39), (2.46, 0.14, 2.78), "bath_stone", bevel=0.006, coll=ARCH)
box("lift_door_left", (0.97, 11.972, 1.08), (0.55, 0.04, 2.12), "champagne", bevel=0.018, coll=ARCH)
box("lift_door_right", (1.57, 11.972, 1.08), (0.55, 0.04, 2.12), "champagne", bevel=0.018, coll=ARCH)
box("lift_door_seam", (1.27, 11.946, 1.09), (0.012, 0.012, 2.10), "black_metal", coll=ARCH)
box("lift_door_frame_top", (1.27, 11.96, 2.20), (1.20, 0.075, 0.09), "black_metal", bevel=0.015, coll=ARCH)

# dark fluted pivot entrance door, parked open into the lobby
ent_angle = math.radians(102)
pivot = (0.73, 10.20)
door_w = 1.08
cx = pivot[0] + math.cos(ent_angle)*door_w/2
cy = pivot[1] + math.sin(ent_angle)*door_w/2
box("pivot_entry_door", (cx, cy, 1.24), (door_w, 0.065, 2.46), "walnut_dark",
    bevel=0.012, segments=2, rot=(0,0,ent_angle), coll=DOORS)
# fluted strips on the door, as children at small offsets along its local normal
for k in range(9):
    off = (k-4)*0.108
    lx = cx - math.sin(ent_angle)*off
    ly = cy + math.cos(ent_angle)*off
    box("entry_door_flute_%d"%k, (lx,ly,1.24), (0.046,0.025,2.34), "walnut_dark",
        bevel=0.012, rot=(0,0,ent_angle), coll=DOORS)
box("entry_door_pull", (pivot[0]+math.cos(ent_angle)*0.85, pivot[1]+math.sin(ent_angle)*0.85, 1.24),
    (0.035,0.50,0.035), "brass", bevel=0.012, rot=(0,0,ent_angle), coll=DOORS)

# Interior partitions with real openings.
# horizontal spine y=5.54
for nm,(a,b) in enumerate([(4.50,5.10),(5.93,6.78),(7.60,9.93),(10.74,11.0)],1):
    wall_x("spine_full_%d"%nm, a, b, 5.54, 0, 2.78, 0.14)
for nm,(a,b) in enumerate([(5.10,5.93),(6.78,7.60),(9.93,10.74)],1):
    wall_x("spine_header_%d"%nm, a, b, 5.54, 2.15, 2.78, 0.14)
wall_y("kitchen_bath_wall", 4.55, 5.61, 9.00, 0, 2.78, 0.14)
wall_y("bath_bed2_wall", 6.32, 5.61, 9.00, 0, 2.78, 0.14)
wall_y("bed2_masterbath_wall", 9.43, 5.61, 9.00, 0, 2.78, 0.14)
# study / master vertical wall with door opening y=4.18..5.08
wall_y("study_master_wall_low", 7.49, 1.30, 4.18, 0, 2.78, 0.16)
wall_y("study_master_wall_top", 7.49, 5.08, 5.54, 0, 2.78, 0.16)
wall_y("study_master_header", 7.49, 4.18, 5.08, 2.15, 2.78, 0.16)

# Door frames and leaves.
door_frame_x("public_bath_door_frame", 5.10, 5.93, 5.54, 2.15, 0.14, "oak_warm")
swing_door("public_bath_door", (5.12,5.50), 0.79, -74, "cabinet_cream")
door_frame_x("bed2_door_frame", 6.78, 7.60, 5.54, 2.15, 0.14, "oak_warm")
swing_door("bed2_door", (7.58,5.50), 0.79, -108, "oak_light")
door_frame_x("master_bath_door_frame", 9.93, 10.74, 5.54, 2.15, 0.14, "oak_warm")
swing_door("master_bath_door", (10.72,5.50), 0.78, 111, "cabinet_cream")
# master entry door: in X=7.49 wall, hinge at (7.49,5.06), closed direction -Y
# use swing_door about +X then rotate whole local geometry via explicit placement
door_frame_x("master_door_frame_tmp", 4.18, 5.08, 7.49, 2.15, 0.16, "oak_warm")
# (the temp helper is X-oriented, hide it; master frame built correctly below)
for o in list(bpy.data.collections[DOORS].objects):
    if o.name.startswith("master_door_frame_tmp"):
        bpy.data.objects.remove(o, do_unlink=True)
for i,yy in enumerate([4.18-0.025,5.08+0.025]):
    box("master_door_frame_jamb%d"%i, (7.49,yy,1.075),(0.18,0.055,2.15),"oak_warm",bevel=0.006,coll=DOORS)
box("master_door_frame_head",(7.49,4.63,2.175),(0.18,0.95,0.055),"oak_warm",bevel=0.006,coll=DOORS)
swing_door("master_entry_door",(7.49,5.05),0.82,-128,"walnut_dark")

# Baseboards (simple skirting runs, kept clear of glazed bays and doors)
for nm,loc,size in [
    ("skirt_living_w",(0.22,3.79,0.065),(0.035,4.82,0.13)),
    ("skirt_master_w",(7.57,3.37,0.065),(0.03,4.10,0.13)),
    ("skirt_master_e",(10.93,3.4,0.065),(0.03,4.20,0.13)),
    ("skirt_bed2_w",(6.40,7.3,0.065),(0.03,3.35,0.13)),
    ("skirt_bed2_e",(9.34,7.3,0.065),(0.03,3.35,0.13)),
    ("skirt_spine",(8.0,5.48,0.07),(5.7,0.025,0.14)),
    ("skirt_bath_spine",(5.48,5.47,0.065),(1.74,0.025,0.13)),
]:
    box(nm, loc, size, "cabinet_cream", bevel=0.006, coll=ARCH)

# Flat ceiling slabs with slight shadow-gap border made from two levels.
for nm,c,sz in [
    ("ceil_main",(5.55,4.60,2.845),(11.0,8.92,0.13)),
    ("ceil_foyer",(1.40,9.60,2.845),(2.50,1.18,0.13)),
    ("ceil_service",(4.01,9.60,2.845),(2.78,1.14,0.13)),
    ("ceil_lobby",(1.32,11.05,2.91),(2.44,1.72,0.13)),
    ("ceil_lift",(1.32,13.08,2.91),(2.44,2.12,0.13)),
]:
    box(nm,c,sz,"ceiling_ivory",bevel=0.008,segments=1,coll=CEIL)

# Recessed warm coves as slim emissive strips around the main open living room.
for nm,loc,sz in [
    ("cove_living_s",(3.78,1.44,2.755),(6.7,0.03,0.022)),
    ("cove_living_n",(3.78,5.03,2.755),(6.5,0.03,0.022)),
    ("cove_living_w",(0.33,3.22,2.755),(0.03,3.55,0.022)),
    ("cove_living_e",(7.30,3.22,2.755),(0.03,3.55,0.022)),
    ("cove_master_n",(9.23,5.35,2.755),(3.25,0.03,0.022)),
    ("cove_master_w",(7.64,3.43,2.755),(0.03,3.70,0.022)),
    ("cove_master_s",(9.23,1.48,2.755),(3.25,0.03,0.022)),
    ("cove_bed2_n",(7.85,8.86,2.755),(2.80,0.03,0.022)),
    ("cove_bed2_s",(7.85,5.74,2.755),(2.80,0.03,0.022)),
    ("cove_foyer_w",(0.34,8.16,2.755),(0.03,2.0,0.022)),
    ("cove_foyer_e",(2.42,8.16,2.755),(0.03,2.0,0.022)),
]:
    box(nm,loc,sz,"led_warm",bevel=0,coll=CEIL)

save_blend()
print("SHELL DONE", len(bpy.data.objects), "objects", len(bpy.data.materials), "materials")
