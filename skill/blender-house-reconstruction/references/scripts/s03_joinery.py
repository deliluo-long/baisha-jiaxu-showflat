"""Stage 03 - bespoke joinery, kitchen, feature wall, study shelves, wardrobes."""
import bpy, sys, importlib, math, os, random
from mathutils import Vector
sys.path.insert(0, os.path.dirname(__file__))
import bs_common
importlib.reload(bs_common)
from bs_common import *

setup_materials()
random.seed(17)
TEX = os.path.join(ROOT, "assets", "textures")
for matname, fn in [
    ("art_green_1", "art_green_1.png"), ("art_green_2", "art_green_2.png"),
    ("art_green_master", "art_green_master.png"), ("art_ink_study", "art_ink_study.png"),
    ("art_ink_soft", "art_ink_soft.png"), ("art_master_abs", "art_master_abstract.png"),
    ("art_rose_abs", "art_rose_abstract.png"), ("art_pegboard", "art_pegboard.png"),
]:
    image_mat(matname, os.path.join(TEX, fn), roughness=0.70)

m, nt, bs = make_mat("feature_rose", "#C9B5A8", roughness=0.87)
noise_mix(m, "#BBA699", "#D9C6BA", scale=4.2, detail=3.4, distortion=0.6,
          lo=0.28, hi=0.72, bump=0.08, bump_dist=0.0028)

CAB = "Bespoke_joinery"
KIT = "Kitchen"
STUDY = "Study_joinery"
ART = "Artworks"


def art_panel(name, center, width, height, mat, facing="+x", depth=0.024,
              frame="oak_warm", frame_w=0.032, coll=ART, no_frame=False):
    x, y, z = center
    if facing in ("+x", "-x"):
        U=(0,1,0); V=(0,0,1); N=(1,0,0) if facing=="+x" else (-1,0,0)
    elif facing in ("+y", "-y"):
        U=(1,0,0) if facing=="-y" else (-1,0,0); V=(0,0,1); N=(0,1,0) if facing=="+y" else (0,-1,0)
    else:
        U=(1,0,0); V=(0,1,0); N=(0,0,1)
    cx,cy,cz = x+N[0]*depth, y+N[1]*depth, z+N[2]*depth
    verts=[]; uvs=[]
    for vv in (-1,1):
        for uu in (-1,1):
            verts.append((cx + U[0]*uu*width/2 + V[0]*vv*height/2,
                          cy + U[1]*uu*width/2 + V[1]*vv*height/2,
                          cz + U[2]*uu*width/2 + V[2]*vv*height/2))
            uvs.append((0 if uu<0 else 1, 0 if vv<0 else 1))
    me=bpy.data.meshes.new(name+"_panelmesh")
    me.from_pydata(verts,[],[(0,1,3,2)]); me.update()
    uv=me.uv_layers.new(name="UVMap")
    for li,l in enumerate(me.loops):
        uv.data[li].uv=uvs[l.vertex_index]
    ob=bpy.data.objects.new(name+"_image",me)
    collection(coll).objects.link(ob)
    ob.data.materials.append(MAT[mat] if isinstance(mat,str) else mat)
    if no_frame: return ob
    bw, bh = width, height; f=frame_w; zc=z
    if facing in ("+x","-x"):
        px=x+N[0]*depth*0.55
        for i,(zz,hh) in enumerate([(z-bh/2-f/2,f),(z+bh/2+f/2,f)]):
            box(name+"_frame_h%d"%i,(px,y,zz),(depth*1.35,bw+2*f,hh),"oak_warm" if frame=="oak_warm" else frame,bevel=0.006,coll=coll)
        for i,(yy,ww) in enumerate([(y-bw/2-f/2,f),(y+bw/2+f/2,f)]):
            box(name+"_frame_v%d"%i,(px,yy,z),(depth*1.35,ww,bh+2*f),"oak_warm" if frame=="oak_warm" else frame,bevel=0.006,coll=coll)
    elif facing in ("+y","-y"):
        py=y+N[1]*depth*0.55
        for i,zz in enumerate([z-bh/2-f/2,z+bh/2+f/2]):
            box(name+"_frame_h%d"%i,(x,py,zz),(bw+2*f,depth*1.35,f),"oak_warm" if frame=="oak_warm" else frame,bevel=0.006,coll=coll)
        for i,xx in enumerate([x-bw/2-f/2,x+bw/2+f/2]):
            box(name+"_frame_v%d"%i,(xx,py,z),(f,depth*1.35,bh+2*f),"oak_warm" if frame=="oak_warm" else frame,bevel=0.006,coll=coll)
    return ob


def drawer_front_x(name, x, yc, zc, w, h, mat="cabinet_cream", handle=True, handle_mat="brass"):
    box(name+"_front",(x,yc,zc),(0.024,w,h),mat,bevel=0.012,segments=2,coll=CAB)
    if handle:
        box(name+"_pull",(x+0.018,yc,zc+0.01),(0.018,min(0.20,w*0.34),0.016),handle_mat,
            bevel=0.008,segments=1,coll=CAB)


def drawer_front_y(name, xc, y, zc, w, h, mat="cabinet_cream", handle=True):
    box(name+"_front",(xc,y,zc),(w,0.024,h),mat,bevel=0.012,segments=2,coll=CAB)
    if handle:
        box(name+"_pull",(xc,y-0.018,zc+0.01),(min(0.22,w*0.35),0.018,0.016),"brass",
            bevel=0.008,segments=1,coll=CAB)


# ===========================================================================
# 1. LIVING FEATURE WALL (west wall) -- the warm, layered heart of the room
# ===========================================================================
box("feature_rose_backdrop",(0.228,3.42,1.36),(0.026,3.68,2.70),"feature_rose",bevel=0.006,coll=CAB)
# slim vertical oak-and-brass inlay lines at edges
for i,(yy,mat) in enumerate([(1.57,"oak_warm"),(5.24,"oak_warm")]):
    box("feature_wall_edge_%d"%i,(0.26,yy,1.35),(0.035,0.022,2.66),mat,bevel=0.004,coll=CAB)

# Low floating media/storage console
box("console_carcass",(0.46,3.04,0.302),(.38,2.50,.466),"oak_warm",bevel=0.016,coll=CAB)
box("console_top",(0.475,3.04,0.568),(.455,2.54,.046),"quartz_cream",bevel=0.022,segments=3,coll=CAB)
box("console_shadow_plinth",(0.50,3.04,0.045),(.29,2.42,.065),"plinth_dark",bevel=0.01,coll=CAB)
box("console_led",(0.705,3.04,0.533),(0.012,2.35,.016),"led_warm",bevel=0,coll=CAB)
ys=[1.80,2.30,2.79,3.28,3.78,4.27]
for i in range(5):
    yy=(ys[i]+ys[i+1])/2; ww=ys[i+1]-ys[i]-0.02
    drawer_front_x("console_top_drawer_%d"%i,0.668,yy,0.365,ww,0.30)
    drawer_front_x("console_base_drawer_%d"%i,0.668,yy,0.175,ww,0.073,handle=False)
    # slim brass pulls on base drawers
    box("console_base_pull_%d"%i,(0.688,yy,0.185),(.016,.15,.012),"brass",bevel=0.006,segments=1,coll=CAB)
    if i>0:
        box("console_oak_divider_%d"%i,(0.678,ys[i],0.30),(.022,.022,.445),"oak_warm",bevel=0.006,coll=CAB)
# top ornament plinth under art: small oak ledger shelf
box("console_art_plinth",(0.50,2.87,0.615),(.30,.80,.05),"oak_light",bevel=0.014,coll=CAB)

# Two tall botanical pieces above the console
art_panel("feature_art_left",(0.252,2.55,1.80),0.57,0.86,"art_green_1","+x",depth=0.02,
          frame="brass",frame_w=0.022)
art_panel("feature_art_right",(0.252,3.22,1.80),0.57,0.86,"art_green_2","+x",depth=0.02,
          frame="brass",frame_w=0.022)

# Fluted warm-oak portal sliver between console and display shelves
for i in range(7):
    box("feature_flute_%d"%i,(0.266,3.61+i*0.058,1.36),(.035,.026,2.66),"oak_warm",
        bevel=0.008,segments=1,coll=CAB)

# Tall illuminated display shelf, north section of feature wall
box("display_back",(0.27,4.86,1.38),(.035,.94,2.70),"oak_light",bevel=0.008,coll=CAB)
box("display_base_carcass",(0.44,4.86,0.355),(.40,.95,.57),"cabinet_cream",bevel=0.014,coll=CAB)
box("display_base_top",(0.455,4.86,0.655),(.46,1.00,.04),"quartz_cream",bevel=0.015,coll=CAB)
for i,xx in enumerate([0.672,0.672]):
    pass
# two base doors (south & north) with a shadow gap
for i,yy in enumerate([4.63,5.09]):
    drawer_front_x("display_base_door_%d"%i,0.654,yy,0.365,0.44,0.50,mat="cabinet_cream")
# shelf side cheeks
for i,yy in enumerate([4.39,5.33]):
    box("display_cheek_%d"%i,(0.45,yy,1.44),(.40,.035,2.66),"oak_light",bevel=0.010,coll=CAB)
for i,zz in enumerate([0.80,1.17,1.62,2.06,2.49]):
    box("display_shelf_%d"%i,(0.445,4.86,zz),(.38,.91,.036),"oak_light",bevel=0.010,coll=CAB)
    if i>0:
        box("display_shelf_led_%d"%i,(0.62,4.86,zz-.035),(.014,.80,.012),"led_warm",bevel=0,coll=CAB)
for i,yy in enumerate([4.76,5.01]):
    box("display_vertical_%d"%i,(0.45,yy,1.63),(.35,.026,1.94),"oak_light",bevel=0.006,coll=CAB)

# Decor on feature wall shelves -------------------------------------------------
# helper local stacks of books as small coloured blocks
def bookrow(prefix, base, y0, z0, count, along="y", direction=1, x=0.49, wdepth=.22,
            hlim=(.16,.26), wlim=(.022,.045), matset=None, coll=CAB):
    mats=matset or ["book_cream","book_sage","book_rose","book_sand","book_ink","book_terra","book_green"]
    pos=y0 if along=="y" else x
    for i in range(count):
        th=random.uniform(*wlim); hh=random.uniform(*hlim); dep=random.uniform(.15,.23)
        mm=random.choice(mats)
        if along=="y":
            box(prefix+"_%02d"%i,(x+random.uniform(-.015,.015),pos+direction*th/2,z0+hh/2),
                (dep,th,hh),mm,bevel=0.004,segments=1,coll=coll)
        else:
            box(prefix+"_%02d"%i,(pos+direction*th/2,y0,z0+hh/2),(th,dep,hh),mm,
                bevel=0.004,segments=1,coll=coll)
        pos+=direction*(th+.003)

# one round white sculpture & ceramics on the upper display
sphere("display_ceramic_ball",(0.45,4.56,1.03),0.087,"ceramic_white",scale=(1,.88,.95),sub=2,coll=CAB)
cyl("display_ceramic_vase_1",(0.48,4.98,0.94),.042,.19,"ceramic_sand",verts=18,bevel=.008,coll=CAB)
cyl("display_ceramic_vase_1_neck",(0.48,4.98,1.07),.018,.09,"ceramic_sand",verts=14,coll=CAB)
sphere("display_small_orb",(0.42,5.14,0.88),.058,"brass",scale=(1,1,.86),sub=2,coll=CAB)
bookrow("display_books_top",0.40,4.91,2.505,8,along="y",direction=1,x=0.47,wdepth=.2,hlim=(.15,.27),wlim=(.025,.046),coll=CAB)
bookrow("display_books_mid",0.42,4.46,2.07,7,along="y",direction=1,x=0.46,wdepth=.21,hlim=(.15,.25),wlim=(.026,.05),coll=CAB)
art_panel("display_small_frame",(0.287,4.68,2.27),.22,.29,"art_ink_soft","+x",depth=.004,frame="brass",frame_w=.016,coll=CAB)
cyl("display_vase_tall",(0.47,4.87,1.79),.045,.37,"ceramic_sage",verts=20,bevel=.01,coll=CAB)
for i in range(3):
    sphere("display_stem_leaf_%d"%i,(0.47+random.uniform(-.06,.06),4.87+random.uniform(-.05,.05),2.04+i*.035),
           .06,"leaf_green",scale=(.6,1,.45),sub=1,coll=CAB)

# ===========================================================================
# 2. STUDY / DEN -- full-height shelving behind the sofa
# ===========================================================================
SX=7.38; SY0=1.44; SY1=4.22
box("study_shelf_backboard",(SX-0.035,2.83,1.34),(.035,2.78,2.66),"oak_light",bevel=0.008,coll=STUDY)
box("study_credenza_carcass",(SX-0.215,2.83,0.37),(.38,2.76,.60),"cabinet_cream",bevel=0.014,coll=STUDY)
box("study_credenza_top",(SX-0.25,2.83,0.705),(.45,2.82,.044),"oak_light",bevel=0.015,coll=STUDY)
box("study_toe_kick",(SX-0.22,2.83,0.055),(.25,2.69,.07),"plinth_dark",bevel=.006,coll=STUDY)
for i in range(4):
    yy=1.79+i*.70
    box("study_credenza_front_%d"%i,(SX-0.417,yy,0.39),(.028,.665,.53),"cabinet_cream",bevel=0.012,coll=STUDY)
    box("study_credenza_pull_%d"%i,(SX-0.44,yy,0.60),(.02,.22,.016),"brass",bevel=.008,segments=1,coll=STUDY)

# shelves and uprights
for i,xx in enumerate([SX-1.00]):
    pass
for i,yy in enumerate([1.44,2.11,2.78,3.47,4.22]):
    box("study_upright_%d"%i,(SX-0.165,yy,1.68),(.34,.045,2.03),"oak_light",bevel=0.010,coll=STUDY)
for i,zz in enumerate([0.76,1.20,1.65,2.10,2.52]):
    box("study_shelf_%d"%i,(SX-0.16,2.83,zz),(.386,2.75,.036),"oak_light",bevel=0.010,coll=STUDY)
    if i>0:
        box("study_shelf_led_%d"%i,(SX-0.375,2.83,zz-.034),(.015,2.60,.012),"led_warm",bevel=0,coll=STUDY)

# cream cabinet back panels in lower open area + pegboard in centre bay
box("study_pegboard_frame",(SX-0.077,2.465,1.88),(.025,.61,.75),"oak_warm",bevel=0.006,coll=STUDY)
art_panel("study_pegboard",(SX-0.061,2.465,1.88),.56,.68,"art_pegboard","-x",depth=0.0,no_frame=True,coll=STUDY)
# a warm narrow accent cabinet in the top-left bay (_c1: y1.44-2.11)
box("study_cubby_accent",(SX-0.056,1.78,1.42),(.028,.58,.70),"cabinet_cream",bevel=.008,coll=STUDY)
# small decorative tables/trays in shelves

# books on the study shelves: varied clusters and lying stacks
def shelf_books(tag, y0, y1, zbase, seed, x=SX-0.20, n=10, hlim=(.16,.27)):
    rr=random.Random(seed)
    yy=y0+rr.uniform(.02,.06)
    mats=["book_cream","book_sage","book_rose","book_sand","book_ink","book_terra","book_green"]
    for i in range(n):
        th=rr.uniform(.025,.052); hh=rr.uniform(*hlim); dep=rr.uniform(.14,.19)
        if yy+th>y1-.03: break
        ob=box("study_%s_book_%02d"%(tag,i),(x+rr.uniform(-.025,.025),yy+th/2,zbase+hh/2),(dep,th,hh),
               rr.choice(mats),bevel=.003,segments=1,coll=STUDY)
        yy+=th+.0025

shelf_books("s2l",1.50,2.05,1.23,10,n=12,hlim=(.17,.29))
shelf_books("s2c",2.14,2.74,1.23,13,n=13,hlim=(.18,.26))
shelf_books("s2r",2.82,3.41,1.23,21,n=9,hlim=(.16,.28))
shelf_books("s2rr",3.50,4.16,1.23,24,n=14,hlim=(.18,.27))
shelf_books("s3l",1.50,2.05,1.68,30,n=12,hlim=(.16,.24))
shelf_books("s3r",2.82,3.4,1.68,35,n=11,hlim=(.16,.25))
shelf_books("s3rr",3.52,4.16,1.68,38,n=11,hlim=(.16,.25))
shelf_books("s4c",1.48,2.03,2.13,44,n=12,hlim=(.14,.24))
shelf_books("s4r",2.85,3.42,2.13,46,n=13,hlim=(.15,.27))
shelf_books("s4rr",3.51,4.15,2.13,49,n=9,hlim=(.14,.23))
shelf_books("s5l",1.5,2.05,2.555,52,n=10,hlim=(.15,.24))
shelf_books("s5rr",3.5,4.15,2.555,56,n=12,hlim=(.15,.24))

# objects on the study shelving -- trays, vases, frames, sculpture
box("study_tray_s2l",(SX-0.22,1.72,1.235),(.25,.33,.025),"oak_warm",bevel=.01,coll=STUDY)
cyl("study_tray_cup",(SX-0.23,1.64,1.31),.035,.10,"ceramic_white",verts=18,bevel=.006,coll=STUDY)
art_panel("study_frame_s3l",(SX-0.085,1.72,1.90),.27,.33,"art_ink_study","-x",depth=.003,
          frame="oak_light",frame_w=.014,coll=STUDY)
cyl("study_vase_s3c",(SX-0.20,2.33,1.82),.048,.26,"ceramic_cream" if False else "ceramic_sand",verts=20,bevel=.008,coll=STUDY)
sphere("study_orb_s4rr",(SX-0.20,3.78,2.25),.085,"ceramic_sage",scale=(1,1,.93),sub=2,coll=STUDY)
cyl("study_planter_top",(SX-0.19,1.73,2.60),.055,.10,"ceramic_sand",verts=18,bevel=.01,coll=STUDY)
for i in range(5):
    sphere("study_top_plant_%d"%i,(SX-0.19+random.uniform(-.06,.06),1.73+random.uniform(-.06,.06),2.69+random.uniform(0,.07)),
           .075,"leaf_green",scale=(.55,1,.45),sub=1,coll=STUDY)
art_panel("study_frame_s4r",(SX-0.083,3.22,2.36),.35,.42,"art_ink_soft","-x",depth=.006,
          frame="oak_warm",frame_w=.015,coll=STUDY)
# warm ceramics on top of credenza
for i,(yy,rr,hh,mat) in enumerate([(1.68,.06,.30,"ceramic_sand"),(1.84,.04,.19,"ceramic_sage"),(3.90,.05,.24,"ceramic_white")]):
    cyl("study_credenza_vase_%d"%i,(SX-0.29,yy,.71+hh/2),rr,hh,mat,verts=24,bevel=.012,coll=STUDY)
    cyl("study_credenza_neck_%d"%i,(SX-0.29,yy,.71+hh+.02),rr*.45,.09,mat,verts=20,bevel=.008,coll=STUDY)
box("study_credenza_books",(SX-0.27,3.48,0.795),(.20,.30,.075),"book_cream",bevel=.008,coll=STUDY)
box("study_credenza_books2",(SX-0.27,3.49,0.855),(.19,.28,.05),"book_green",bevel=.008,coll=STUDY)

# ===========================================================================
# 3. OPEN U-SHAPED KITCHEN
# ===========================================================================
# Footprint: west run + north run + tall eastern appliance bank.
Z=.91
# toe kicks and carcasses
box("kit_west_plinth",(0.50,7.79,0.055),(.52,2.32,.085),"plinth_dark",bevel=.008,coll=KIT)
box("kit_west_carcass",(0.535,7.79,0.49),(.60,2.36,.79),"cabinet_cream",bevel=.014,coll=KIT)
box("kit_west_counter",(0.555,7.765,Z),(.66,2.44,.050),"quartz_cream",bevel=0.020,segments=3,coll=KIT)
box("kit_west_backsplash",(0.226,7.79,1.16),(.018,2.34,.50),"bath_stone_light",bevel=.002,coll=KIT)
# west fronts, bays along y
wy=[6.62,7.19,7.76,8.33,8.92]
for i in range(4):
    yc=(wy[i]+wy[i+1])/2; ww=wy[i+1]-wy[i]-.018
    box("kit_west_door_%d"%i,(0.845,yc,0.555),(.025,ww,.60),"cabinet_cream",bevel=.012,coll=KIT)
    box("kit_west_top_drawer_%d"%i,(0.845,yc,0.835),(.025,ww,.115),"cabinet_cream",bevel=.010,coll=KIT)
    box("kit_west_pull_%d"%i,(0.872,yc,0.78),(.016,.20,.017),"brass",bevel=.007,coll=KIT)

box("kit_north_plinth",(2.42,8.72,0.055),(3.16,.49,.085),"plinth_dark",bevel=.008,coll=KIT)
box("kit_north_carcass",(2.42,8.71,0.49),(3.16,.56,.79),"cabinet_cream",bevel=.014,coll=KIT)
box("kit_north_counter",(2.42,8.685,Z),(3.23,.63,.050),"quartz_cream",bevel=0.020,segments=3,coll=KIT)
box("kit_north_backsplash",(2.41,8.982,1.17),(3.17,.018,.49),"bath_stone_light",bevel=.002,coll=KIT)
nx=[0.84,1.36,1.89,2.42,2.95,3.48,4.00]
for i in range(len(nx)-1):
    xc=(nx[i]+nx[i+1])/2; ww=nx[i+1]-nx[i]-.018
    box("kit_north_door_%d"%i,(xc,8.412,0.555),(ww,.025,.60),"cabinet_cream",bevel=.012,coll=KIT)
    box("kit_north_top_drawer_%d"%i,(xc,8.412,0.835),(ww,.025,.115),"cabinet_cream",bevel=.010,coll=KIT)
    box("kit_north_pull_%d"%i,(xc,8.386,0.90),(.20,.016,.017),"brass",bevel=.007,coll=KIT)

# upper cabinets to ceiling, with appliance hood
for i in range(6):
    xc=0.911+i*.378
    box("kit_upper_carcass_%d"%i,(xc,8.81,2.03),(.370,.37,1.25),"cabinet_cream",bevel=.012,coll=KIT)
    box("kit_upper_front_%d"%i,(xc,8.612,2.03),(.356,.026,1.226),"cabinet_greige",bevel=.010,coll=KIT)
    box("kit_upper_grip_%d"%i,(xc,8.585,1.455),(.22,.015,.016),"brass",bevel=.005,coll=KIT)
# side slim upper at right of hood
box("kit_upper_right",(3.955,8.81,2.03),(.32,.37,1.25),"cabinet_cream",bevel=.012,coll=KIT)
box("kit_upper_right_front",(3.955,8.612,2.03),(.306,.026,1.226),"cabinet_greige",bevel=.010,coll=KIT)
# integrated slim black extractor
box("kit_hood",(3.50,8.61,1.475),(.72,.36,.058),"black_metal",bevel=.018,segments=2,coll=KIT)
box("kit_hood_glass_underside",(3.50,8.61,1.440),(.64,.25,.008),"black_glass",bevel=.003,coll=KIT)
for i,xx in enumerate([3.08,3.36,3.64,3.92]):
    box("kit_downlight_%d"%i,(xx,8.62,1.409),(.27,.022,.012),"led_warm",bevel=0,coll=KIT)
# under-cabinet glow strips
for i,xx in enumerate([1.24,2.24,3.95]):
    box("kit_upper_led_%d"%i,(xx,8.61,1.418),(.62,.017,.014),"led_warm",bevel=0,coll=KIT)

# hugging quartz backsplash
box("kit_sink_basin_rim",(0.52,8.27,0.939),(.35,.54,.02),"black_metal",bevel=.02,coll=KIT)
box("kit_sink_basin",(0.505,8.27,0.928),(.29,.48,.012),"plinth_dark",bevel=.018,coll=KIT)
# faucet: riser + horizontal spout + tip
cyl("kit_faucet_riser",(0.285,8.27,1.17),.019,.44,"chrome",verts=24,rot=(0,0,0),coll=KIT)
cyl("kit_faucet_elbow",(0.365,8.27,1.39),.035,.095,"chrome",verts=24,rot=(0,math.radians(90),0),coll=KIT)
cyl("kit_faucet_spout",(0.475,8.27,1.43),.017,.24,"chrome",verts=24,rot=(0,math.radians(82),0),coll=KIT)
cyl("kit_faucet_aerator",(0.60,8.27,1.40),.022,.075,"chrome",verts=24,coll=KIT)

# induction hob and cookware
box("kit_hob_glass",(3.49,8.675,.944),(.72,.39,.016),"black_glass",bevel=.02,coll=KIT)
for i,(xx,yy) in enumerate([(3.28,8.58),(3.56,8.58),(3.28,8.75),(3.56,8.75)]):
    cyl("kit_hob_zone_%d"%i,(xx,yy,.953),.060,.004,"black_metal",verts=24,coll=KIT)
for i,(xx,yy,rr) in enumerate([(3.31,8.68,.128),(3.66,8.68,.108)]):
    cyl("kit_pot_body_%d"%i,(xx,yy,1.005),rr,.10,"ceramic_cream",verts=28,bevel=.018,coll=KIT)
    cyl("kit_pot_lid_%d"%i,(xx,yy,1.060),rr*.96,.016,"ceramic_sand",verts=28,bevel=.012,coll=KIT)
    sphere("kit_pot_knob_%d"%i,(xx,yy,1.084),.023,"brass",scale=(1,1,.55),sub=2,coll=KIT)
    for s in (-1,1):
        box("kit_pot_handle_%d_%d"%(i,s),(xx+s*(rr+.025),yy,1.02),(.055,.024,.024),"ceramic_sand",bevel=.009,coll=KIT)

# tall fridge/appliance bank on east wall, facing west (-X)
box("kit_tall_carcass",(4.27,8.30,1.35),(.34,1.36,2.68),"cabinet_cream",bevel=.012,coll=KIT)
box("kit_tall_toe",(4.18,8.30,.055),(.19,1.30,.075),"plinth_dark",bevel=.005,coll=KIT)
# fronts (west face at x=4.10)
for i,yy in enumerate([7.81,8.28,8.78]):
    box("kit_tall_upper_%d"%i,(4.083,yy,1.98),(.028,.447,1.15),"cabinet_greige",bevel=.010,coll=KIT)
    box("kit_tall_lower_%d"%i,(4.083,yy,1.13),(.028,.447,1.50),"cabinet_greige",bevel=.010,coll=KIT)
    box("kit_tall_pull_%d"%i,(4.060,yy+.10,1.56),(.018,.015,.32),"brass",bevel=.006,coll=KIT)
# built-in oven in middle bay
box("kit_oven_trim",(4.057,8.05,1.30),(.032,.43,.52),"black_metal",bevel=.016,coll=KIT)
box("kit_oven_glass",(4.038,8.05,1.29),(.016,.36,.34),"black_glass",bevel=.02,coll=KIT)
box("kit_oven_handle",(4.00,8.05,1.50),(.025,.35,.027),"black_metal",bevel=.012,coll=KIT)

# Small floating oak shelves and decor above the west sink run
for i,zz in enumerate([1.62,2.04]):
    box("kit_west_shelf_%d"%i,(0.435,7.27,zz),(.30,1.34,.034),"oak_light",bevel=.012,coll=KIT)
    box("kit_west_shelf_led_%d"%i,(0.57,7.27,zz-.028),(.012,1.20,.012),"led_warm",bevel=0,coll=KIT)
for i,(yy,mat,rr,hh) in enumerate([(6.81,"ceramic_cream",.055,.23),(7.02,"ceramic_sage",.040,.15),(7.73,"ceramic_sand",.05,.20)]):
    cyl("kit_shelf_vase_%d"%i,(0.44,yy,1.64+hh/2),rr,hh,mat,verts=20,bevel=.012,coll=KIT)
# cookbooks and small board leaning on the counter
box("kit_cookbook",(0.38,6.87,1.04),(.06,.28,.34),"book_cream",bevel=.008,rot=(math.radians(8),0,0),coll=KIT)
box("kit_cookbook_cover",(0.338,6.87,1.045),(.012,.24,.30),"book_rose",bevel=.002,coll=KIT)
box("kit_oil_bottle",(0.38,8.74,1.04),(.065,.065,.24),"black_glass",bevel=.02,coll=KIT)
cyl("kit_oil_neck",(0.38,8.74,1.18),.022,.10,"black_metal",verts=16,coll=KIT)
for i in range(2):
    cyl("kit_glass_tumbler_%d"%i,(0.79+i*.10,8.82,1.04),.033,.15,"glass_clear",verts=24,bevel=.008,coll=KIT)
    # tiny water fill
    cyl("kit_glass_water_%d"%i,(0.79+i*.10,8.82,1.012),.025,.07,"water",verts=20,coll=KIT)

# ===========================================================================
# 4. WARDROBES & BUILT-INS IN BEDROOMS / ENTRY
# ===========================================================================
# --- Entry corridor: fluted dark-oak accent with floating metal console ---
for i in range(15):
    yy=9.17+i*.061
    box("entry_flute_%d"%i,(0.228,yy,1.36),(.028,.025,2.67),"walnut_dark",bevel=.006,segments=1,coll=CAB)
art_panel("entry_art",(0.255,9.66,1.76),.46,.64,"art_master_abs","+x",depth=.018,
          frame="brass",frame_w=.02,coll=CAB)
box("entry_console_top",(0.42,9.66,.86),(.34,.62,.038),"black_metal",bevel=.014,coll=CAB)
box("entry_console_shelf",(0.42,9.66,.47),(.26,.56,.025),"walnut_dark",bevel=.009,coll=CAB)
for i,(xx,yy) in enumerate([(0.29,9.39),(0.55,9.39),(0.29,9.93),(0.55,9.93)]):
    box("entry_console_leg_%d"%i,(xx,yy,.25),(.022,.022,.76),"black_metal",bevel=.006,coll=CAB)
# shallow shoe/storage wall on the service-balcony side of the corridor
box("entry_storage_carcass",(2.455,9.60,1.35),(.26,1.02,2.58),"cabinet_cream",bevel=.012,coll=CAB)
for i,yy in enumerate([9.33,9.60,9.87]):
    box("entry_storage_door_%d"%i,(2.316,yy,1.36),(.025,.255,2.48),"cabinet_cream",bevel=.013,coll=CAB)
    box("entry_storage_pull_%d"%i,(2.29,yy+.08,1.35),(.016,.014,.30),"brass",bevel=.005,coll=CAB)
box("entry_storage_niche_shadow",(2.325,9.60,1.02),(.014,.78,.012),"oak_warm",bevel=.002,coll=CAB)

# --- Master wardrobe along west wall of master suite (x=7.56 .. 8.13) ---
box("master_wardrobe_carcass",(7.835,2.67,1.35),(.55,2.51,2.68),"cabinet_cream",bevel=.012,coll=CAB)
# modules with mixed cream doors + open oak display shelves
for i in range(4):
    yy=1.73+i*.60
    box("master_wardrobe_door_%d"%i,(8.125,yy,1.44),(.028,.58,2.39),"cabinet_cream",bevel=.013,coll=CAB)
    box("master_wardrobe_pull_%d"%i,(8.15,yy+.19,1.37),(.018,.015,.50),"brass",bevel=.006,coll=CAB)
# one open illuminated display column near the entrance (north end)
box("master_wardrobe_open_back",(8.10,4.32,1.44),(.025,.42,2.36),"oak_light",bevel=.008,coll=CAB)
for i,zz in enumerate([.85,1.34,1.82,2.30]):
    box("master_wardrobe_shelf_%d"%i,(8.02,4.32,zz),(.31,.45,.034),"oak_light",bevel=.01,coll=CAB)
    if i>0: box("master_wardrobe_led_%d"%i,(8.155,4.32,zz-.025),(.012,.35,.012),"led_warm",bevel=0,coll=CAB)
for i,(yy,zz,rr,hh,mat) in enumerate([(4.32,.91,.055,.24,"ceramic_sand"),(4.32,1.40,.042,.18,"ceramic_cream"),(4.32,1.91,.05,.20,"ceramic_sage")]):
    cyl("master_wardrobe_vase_%d"%i,(8.02,yy,zz+hh/2),rr*.7,hh,mat,verts=20,bevel=.012,coll=CAB)
for i,zz in enumerate([1.83,2.33]):
    box("master_wardrobe_books_%d"%i,(8.025,4.35,zz+0.02),(.17,.22,.055),"book_cream" if i==0 else "book_rose",bevel=.007,coll=CAB)
# vanity/dressing mirror near north of wardrobe
box("master_vanity_top",(7.80,4.77,.80),(.43,.36,.035),"oak_warm",bevel=.016,coll=CAB)
box("master_vanity_drawer",(7.80,4.77,.66),(.40,.34,.19),"cabinet_cream",bevel=.012,coll=CAB)
art_panel("master_vanity_mirror",(7.435,4.77,1.44),.43,.69,"mirror","+x",depth=.012,frame="brass",frame_w=.018,coll=CAB)

# The secondary-bedroom south wall holds the doorway, so the wardrobe is intentionally omitted.
# bedside shelves above a slim dresser along west wall north of door
box("bed2_dresser_carcass",(6.64,7.87,.48),(.38,1.25,.78),"oak_warm",bevel=.014,coll=CAB)
box("bed2_dresser_top",(6.66,7.87,.895),(.43,1.30,.045),"quartz_cream",bevel=.016,coll=CAB)
for i,yy in enumerate([7.49,7.87,8.25]):
    box("bed2_dresser_front_%d"%i,(6.842,yy,.49),(.026,.36,.67),"cabinet_cream",bevel=.012,coll=CAB)
    box("bed2_dresser_pull_%d"%i,(6.868,yy,.74),(.015,.15,.016),"brass",bevel=.007,coll=CAB)

# --- Lift lobby slim console + art for the entrance establishing shot ---
box("lobby_console_top",(2.23,11.31,.86),(.34,.72,.035),"black_metal",bevel=.014,coll=CAB)
for i,yy in enumerate([11.04,11.58]):
    box("lobby_console_leg_%d"%i,(2.23,yy,.44),(.26,.028,.80),"brass",bevel=.008,coll=CAB)
art_panel("lobby_art",(2.415,11.32,1.62),.50,.64,"art_green_master","-x",depth=.02,frame="walnut_dark",frame_w=.025,coll=CAB)

save_blend()
print("JOINERY DONE", len(bpy.data.objects), "objects")
