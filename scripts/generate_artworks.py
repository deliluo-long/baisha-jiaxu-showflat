"""Generate original painted-style artwork textures for the reconstructed flat."""
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import numpy as np, random, os, math

ROOT = r"E:\github_star_project\ai_model_demo\baisha_jiaxu_sample"
OUT = os.path.join(ROOT, "assets", "textures")
os.makedirs(OUT, exist_ok=True)
rng = random.Random(24)


def canvas(w, h, top=(246, 239, 224), bot=(231, 222, 203)):
    # warm handmade paper with crossed soft washes
    arr = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        arr[:, :, c] = np.linspace(top[c], bot[c], h)[:, None]
    noise = np.random.default_rng(5).normal(0, 5.3, (h, w, 1)).astype(np.float32)
    arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB").convert("RGBA")


def wash(im, box, color, alpha=85, blur=35):
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse(box, fill=color + (alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    return Image.alpha_composite(im, layer)


def leaf(draw, p0, p1, width, color, curve=40):
    # two quadratic bezier edges make a pointed organic leaf
    x0, y0 = p0; x1, y1 = p1
    mx, my = (x0+x1)/2, (y0+y1)/2
    dx, dy = x1-x0, y1-y0
    ln = max(1, math.hypot(dx, dy))
    nx, ny = -dy/ln, dx/ln
    c0 = (mx + nx*(width+curve), my + ny*(width+curve))
    c1 = (mx - nx*(width-curve), my - ny*(width-curve))
    pts = []
    for c, rev in ((c0, False), (c1, True)):
        for i in range(13):
            t = i/12
            bx = (1-t)**2*x0 + 2*(1-t)*t*c[0] + t*t*x1
            by = (1-t)**2*y0 + 2*(1-t)*t*c[1] + t*t*y1
            pts.append((bx, by))
    if not rev:
        pts = pts + [pts[-1]]
    else:
        pts = list(reversed(pts))
    draw.polygon(pts, fill=color)


def paint_green(w, h, name, variant=0):
    im = canvas(w, h, (244, 238, 224), (230, 222, 204))
    im = wash(im, (-w*0.2, h*0.25, w*0.75, h*0.9), (151, 167, 139), 72, 55)
    im = wash(im, (w*0.3, -h*0.1, w*1.3, h*0.58), (215, 198, 171), 90, 65)
    im = wash(im, (w*0.4, h*0.55, w*1.2, h*1.1), (173, 188, 152), 50, 70)
    d = ImageDraw.Draw(im, "RGBA")
    # gestural olive branches
    for b in range(3):
        x0 = w*(0.32 + 0.15*b + rng.uniform(-.04, .04)); y0 = h*1.02
        x3 = w*(0.41 + 0.08*b + rng.uniform(-.08,.08)); y3 = h*rng.uniform(.01,.2)
        c1 = (w*(0.18+0.15*b), h*(.70-.11*b)); c2=(w*(.68-.08*b), h*(.43-.08*b))
        pts=[]
        for i in range(55):
            t=i/54
            x=(1-t)**3*x0+3*(1-t)**2*t*c1[0]+3*(1-t)*t*t*c2[0]+t**3*x3
            y=(1-t)**3*y0+3*(1-t)**2*t*c1[1]+3*(1-t)*t*t*c2[1]+t**3*y3
            pts.append((x,y))
        d.line(pts, fill=(63, 83, 63, 175), width=max(3,int(w*0.006)), joint="curve")
        for k in range(4,50,4):
            x,y=pts[k]
            side=1 if (k//4+b)%2 else -1
            length=rng.uniform(.08,.17)*w
            ex=x+side*length; ey=y-rng.uniform(.01,.07)*h
            col=rng.choice([(73,101,71,170),(97,122,88,160),(148,163,127,150),(53,83,65,155)])
            leaf(d,(x,y),(ex,ey), width=length*rng.uniform(.22,.36), color=col, curve=length*rng.uniform(-.12,.12))
    # dry brush copper warmth
    for k in range(4):
        xx=w*rng.uniform(.1,.9); yy=h*rng.uniform(.08,.9)
        layer=Image.new("RGBA", im.size, (0,0,0,0)); dd=ImageDraw.Draw(layer)
        dd.arc((xx-w*.10, yy-h*.05, xx+w*.11, yy+h*.07), 180, 350, fill=(171,118,82,70), width=int(w*.013))
        layer=layer.filter(ImageFilter.GaussianBlur(2.5)); im=Image.alpha_composite(im,layer); d=ImageDraw.Draw(im,"RGBA")
    # paper grain
    a=np.array(im).astype(np.float32)
    grain=np.random.default_rng(variant+2).normal(0,3.8,(h,w,1))
    a[:,:,:3]=np.clip(a[:,:,:3]+grain,0,255)
    Image.fromarray(a.astype(np.uint8),"RGBA").convert("RGB").save(os.path.join(OUT,name), quality=95)


def paint_ink(w, h, name, variant=0):
    im=canvas(w,h,(242,235,220),(225,214,195))
    im=wash(im,(w*.1,h*.32,w*.95,h*.95),(146,137,119),70,60)
    im=wash(im,(w*.28,h*.05,w*1.3,h*.55),(189,170,141),75,55)
    d=ImageDraw.Draw(im,"RGBA")
    # open calligraphic swoops and expressive charcoal strokes
    for b in range(4 if variant%2==0 else 3):
        x0=w*rng.uniform(.15,.6); y0=h*rng.uniform(.15,.65)
        dx=w*rng.uniform(.12,.36); dy=h*rng.uniform(-.15,.2)
        pts=[]
        for i in range(64):
            t=i/63
            ang=t*math.pi*1.35
            x=x0+dx*t+math.cos(ang+b)*w*.15*(1-.3*t)
            y=y0+dy*t+math.sin(ang*1.15+b)*h*.23*(1-.2*t)
            pts.append((x,y))
        # vary pressure in short loops
        for seg in range(0,60,3):
            sub=pts[seg:seg+4]
            wid=int(w*(.006+.018*rng.random()))
            col=rng.choice([(39,40,38,165),(78,71,61,130),(107,92,76,125)])
            d.line(sub,fill=col,width=wid,joint="curve")
    # warm vermilion seal and subtle gold leaf dots
    sx=w*rng.uniform(.18,.30); sy=h*rng.uniform(.14,.26)
    d.rectangle((sx,sy,sx+w*.052,sy+w*.052),outline=(164,69,47,170),width=max(2,int(w*.007)))
    d.line((sx+6,sy+6,sx+w*.03,sy+w*.034),fill=(177,73,48,160),width=3)
    for k in range(5):
        px=w*rng.uniform(.38,.9); py=h*rng.uniform(.25,.8)
        d.ellipse((px,py,px+w*.007,py+w*.007),fill=(175,132,76,165))
    a=np.array(im).astype(np.float32)
    grain=np.random.default_rng(variant+11).normal(0,4.2,(h,w,1)); a[:,:,:3]=np.clip(a[:,:,:3]+grain,0,255)
    Image.fromarray(a.astype(np.uint8),"RGBA").convert("RGB").save(os.path.join(OUT,name),quality=95)


def paint_abstract(w,h,name,palette,variant=0):
    im=canvas(w,h,(243,235,222),(227,217,202))
    # layered translucent block/wash composition reminiscent of contemporary studios
    for i,(box,color,alpha,blur) in enumerate(palette):
        im=wash(im,box,color,alpha,blur)
    d=ImageDraw.Draw(im,"RGBA")
    for k in range(4):
        x=w*rng.uniform(.10,.85); y=h*rng.uniform(.10,.8)
        rr=w*rng.uniform(.018,.07)
        col=rng.choice([(111,92,76,90),(151,123,102,85),(234,223,204,160),(173,153,130,100)])
        d.ellipse((x-rr,y-rr,x+rr,y+rr),fill=col)
    a=np.array(im).astype(np.float32)
    grain=np.random.default_rng(variant+15).normal(0,3.3,(h,w,1)); a[:,:,:3]=np.clip(a[:,:,:3]+grain,0,255)
    Image.fromarray(a.astype(np.uint8),"RGBA").convert("RGB").save(os.path.join(OUT,name),quality=95)


def paint_pegboard(w,h,name):
    im=Image.new("RGB",(w,h),(117,143,127)); d=ImageDraw.Draw(im)
    # subtle sage pegboard with pin-board cards
    for yy in range(18,h,28):
        for xx in range(18,w,28): d.ellipse((xx,yy,xx+2.1,yy+2.1),fill=(93,116,102))
    cards=[(40,52,150,215,(239,232,212),-4),(205,46,155,170,(220,197,175),5),(78,260,171,192,(240,232,213),3),
           (274,236,131,180,(235,212,193),-7),(170,425,124,97,(230,232,212),2)]
    for i,(x,y,cw,ch,col,ang) in enumerate(cards):
        t=Image.new("RGB",(cw,ch),col); td=ImageDraw.Draw(t)
        if i%2==0:
            for k in range(7):
                yy=22+k*23
                td.line((16,yy,cw-18,yy),fill=(109,119,108),width=3)
        else:
            td.ellipse((cw*.12,ch*.12,cw*.88,ch*.66),fill=(161,155,122))
            td.rectangle((cw*.16,ch*.52,cw*.82,ch*.92),fill=(170,142,120))
        t=t.rotate(ang,expand=True,fillcolor=(117,143,127))
        im.paste(t,(x,y))
        d=ImageDraw.Draw(im)
        d.ellipse((x+cw*.45,y+5,x+cw*.45+7,y+12),fill=(115,79,55))
    # small yellow sticky
    d.rectangle((292,380,334,401),fill=(217,183,95))
    im.save(os.path.join(OUT,name),quality=94)


paint_green(760,1040,"art_green_1.png",1)
paint_green(760,1040,"art_green_2.png",2)
paint_green(760,1040,"art_green_master.png",3)
paint_ink(880,1120,"art_ink_study.png",0)
paint_ink(880,1120,"art_ink_soft.png",1)
paint_abstract(900,680,"art_master_abstract.png",[
    ((40,60,560,410),(189,163,139),125,52),
    ((350,240,850,650),(144,125,111),100,45),
    ((270,80,470,530),(224,205,185),145,45),
    ((60,340,650,640),(167,132,112),95,58),
    ((540,150,830,590),(219,190,158),125,52),
],3)
paint_abstract(900,680,"art_rose_abstract.png",[
    ((60,40,520,410),(180,140,132),130,50),
    ((300,250,820,620),(204,168,150),125,48),
    ((210,100,480,570),(232,210,197),130,55),
    ((500,160,850,560),(168,143,127),100,55),
],8)
paint_pegboard(460,560,"art_pegboard.png")
print("generated artworks in", OUT)
