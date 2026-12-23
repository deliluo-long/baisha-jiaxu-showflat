"""Shared helpers for the Baisha Jiaxu show-flat reconstruction (Blender 4.5)."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Euler

ROOT = r"E:\github_star_project\ai_model_demo\baisha_jiaxu_sample"
BLEND = os.path.join(ROOT, "baisha_jiaxu_model.blend")
MAT = {}
COL = {}


def rgb(v):
    def ch(x):
        x /= 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    if isinstance(v, str):
        h = v.lstrip("#")
        return tuple(ch(int(h[i:i + 2], 16)) for i in (0, 2, 4)) + (1.0,)
    if len(v) == 4:
        return tuple(v)
    return tuple(v) + (1.0,)


def reset_scene():
    # Do NOT call read_factory_settings() inside an MCP execute: it unloads the
    # addon and kills the bridge. Clear data directly instead.
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials,
                       bpy.data.cameras, bpy.data.lights, bpy.data.images):
        for block in list(datablocks):
            try:
                datablocks.remove(block)
            except Exception:
                pass
    for w in list(bpy.data.worlds):
        try:
            bpy.data.worlds.remove(w)
        except Exception:
            pass
    MAT.clear()
    COL.clear()
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    return sc


def collection(name):
    if name in COL and COL[name].name in bpy.data.collections:
        return COL[name]
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    COL[name] = c
    return c


def _link(obj, coll):
    c = collection(coll) if isinstance(coll, str) else coll
    if obj.name not in c.objects:
        c.objects.link(obj)
    return obj


def make_mat(name, base, roughness=0.5, metallic=0.0, coat=0.0,
             coat_roughness=0.12, sheen=0.0, ior=1.45, transmission=0.0,
             alpha=1.0, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (560, 0)
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled"); bs.location = (220, 0)
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    bs.inputs["Base Color"].default_value = rgb(base)
    bs.inputs["Roughness"].default_value = roughness
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["IOR"].default_value = ior
    bs.inputs["Alpha"].default_value = alpha
    bs.inputs["Transmission Weight"].default_value = transmission
    bs.inputs["Coat Weight"].default_value = coat
    bs.inputs["Coat Roughness"].default_value = coat_roughness
    bs.inputs["Sheen Weight"].default_value = sheen
    bs.inputs["Sheen Roughness"].default_value = 0.5
    if emission is not None:
        bs.inputs["Emission Color"].default_value = rgb(emission)
        bs.inputs["Emission Strength"].default_value = emission_strength
    mat.use_backface_culling = False
    MAT[name] = mat
    return mat, nt, bs


def bsdf(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def noise_mix(mat, c_low, c_high, scale=8.0, detail=4.0, distortion=0.35,
              mapping=(1.0, 1.0, 1.0), lo=0.32, hi=0.68, bump=0.12,
              bump_dist=0.0025, noise_rough=0.55):
    nt = mat.node_tree; bs = bsdf(mat)
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-960, 0)
    mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-780, 0)
    mp.inputs["Scale"].default_value = mapping
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.location = (-580, 0)
    ns.inputs["Scale"].default_value = scale
    ns.inputs["Detail"].default_value = detail
    ns.inputs["Roughness"].default_value = noise_rough
    ns.inputs["Distortion"].default_value = distortion
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.location = (-320, 80)
    rp.color_ramp.elements[0].position = lo
    rp.color_ramp.elements[0].color = rgb(c_low)
    rp.color_ramp.elements[1].position = hi
    rp.color_ramp.elements[1].color = rgb(c_high)
    rp.color_ramp.interpolation = "EASE"
    nt.links.new(ns.outputs["Fac"], rp.inputs["Fac"])
    nt.links.new(rp.outputs["Color"], bs.inputs["Base Color"])
    if bump > 0:
        bp = nt.nodes.new("ShaderNodeBump"); bp.location = (-20, -150)
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = bump_dist
        nt.links.new(ns.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bs.inputs["Normal"])
    return ns, rp


def tile_mix(mat, c1, c2, grout, width=0.8, height=0.8, mortar=0.007,
             bump=0.18, offset=0.0, rotation=(0.0, 0.0, 0.0)):
    nt = mat.node_tree; bs = bsdf(mat)
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-920, 20)
    mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-730, 20)
    mp.inputs["Rotation"].default_value = rotation
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    br = nt.nodes.new("ShaderNodeTexBrick"); br.location = (-500, 20)
    br.offset = offset
    br.offset_frequency = 2
    br.squash = 1.0
    br.inputs["Color1"].default_value = rgb(c1)
    br.inputs["Color2"].default_value = rgb(c2)
    br.inputs["Mortar"].default_value = rgb(grout)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = mortar
    br.inputs["Mortar Smooth"].default_value = 0.35
    br.inputs["Bias"].default_value = -0.05
    br.inputs["Brick Width"].default_value = width
    br.inputs["Row Height"].default_value = height
    nt.links.new(mp.outputs["Vector"], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], bs.inputs["Base Color"])
    if bump > 0:
        bp = nt.nodes.new("ShaderNodeBump"); bp.location = (-20, -130)
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.0013
        nt.links.new(br.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bs.inputs["Normal"])
    return br


def image_mat(name, path, roughness=0.62):
    mat, nt, bs = make_mat(name, "#E6DECD", roughness=roughness)
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.location = (-420, 80)
    tex.image = bpy.data.images.load(path, check_existing=True)
    tex.image.colorspace_settings.name = "sRGB"
    nt.links.new(tex.outputs["Color"], bs.inputs["Base Color"])
    return mat


def setup_materials():
    # --- architectural finishes ---
    m, nt, bs = make_mat("wall_ivory", "#E3D8C8", roughness=0.86)
    noise_mix(m, "#D9CDBC", "#EFE4D4", scale=3.2, detail=4.2, distortion=0.5,
              lo=0.24, hi=0.78, bump=0.05, bump_dist=0.0025)
    m, nt, bs = make_mat("ceiling_ivory", "#F0E8DB", roughness=0.88)
    noise_mix(m, "#E9E0D2", "#FAF3E8", scale=2.0, detail=2.5, distortion=0.2,
              lo=0.25, hi=0.75, bump=0.025, bump_dist=0.002)
    m, nt, bs = make_mat("floor_porcelain", "#C9BAAA", roughness=0.24, coat=0.24,
                         coat_roughness=0.10)
    tile_mix(m, "#C5B5A3", "#D7C8B6", "#9C8D7C", width=1.2, height=1.2, mortar=0.006, bump=0.12)
    m, nt, bs = make_mat("floor_oak", "#9A795B", roughness=0.44, coat=0.08)
    tile_mix(m, "#8C6C50", "#AE8968", "#6D5340", width=1.05, height=0.16, mortar=0.002, bump=0.19, offset=0.45)
    m, nt, bs = make_mat("floor_bath", "#B8AA9A", roughness=0.28, coat=0.20)
    tile_mix(m, "#B6A794", "#C9B9A5", "#8D7F70", width=0.9, height=0.9, mortar=0.008, bump=0.14)
    m, nt, bs = make_mat("floor_balcony", "#BFB4A6", roughness=0.48)
    tile_mix(m, "#B9AD9E", "#CFC3B3", "#918677", width=0.6, height=0.6, mortar=0.006, bump=0.18)
    m, nt, bs = make_mat("concrete", "#8C8580", roughness=0.85)
    m, nt, bs = make_mat("bath_stone", "#B7A797", roughness=0.32, coat=0.16)
    noise_mix(m, "#A99A8C", "#CBBDAA", scale=3.5, detail=5.0, distortion=1.2,
              lo=0.32, hi=0.68, bump=0.09, bump_dist=0.0018)
    m, nt, bs = make_mat("bath_stone_light", "#C8BAA9", roughness=0.30, coat=0.16)
    noise_mix(m, "#B8A898", "#D8CBBB", scale=3.2, detail=4.0, distortion=0.9,
              lo=0.30, hi=0.70, bump=0.06, bump_dist=0.0015)

    # --- joinery, metals ---
    for nm, lo, hi, rough, coat, mp, scale, bump in [
        ("oak_light", "#B8946F", "#D2AE88", 0.43, 0.08, (2.4, 0.45, 1.8), 5.5, 0.10),
        ("oak_warm", "#9A7654", "#BE9771", 0.42, 0.10, (2.3, 0.5, 1.9), 5.8, 0.12),
        ("oak_dark", "#5A402F", "#805B40", 0.40, 0.12, (2.0, 0.45, 2.4), 5.1, 0.12),
        ("walnut_dark", "#2E211B", "#543A2B", 0.35, 0.20, (2.0, 0.4, 2.2), 5.0, 0.11),
    ]:
        m, nt, bs = make_mat(nm, lo, roughness=rough, coat=coat)
        noise_mix(m, lo, hi, scale=scale, detail=4.2, distortion=0.45,
                  mapping=mp, lo=0.30, hi=0.70, bump=bump, bump_dist=0.002)
    m, nt, bs = make_mat("cabinet_cream", "#D9CDBA", roughness=0.36, coat=0.18,
                         coat_roughness=0.18)
    noise_mix(m, "#D2C5B3", "#E4D9C7", scale=3.8, detail=2.2, distortion=0.2,
              lo=0.35, hi=0.65, bump=0.035, bump_dist=0.0015)
    m, nt, bs = make_mat("cabinet_greige", "#A99A8A", roughness=0.32, coat=0.2)
    noise_mix(m, "#A19485", "#B9AB9C", scale=4.0, detail=2.3, distortion=0.2,
              lo=0.35, hi=0.65, bump=0.035, bump_dist=0.0015)
    m, nt, bs = make_mat("plinth_dark", "#242322", roughness=0.45, metallic=0.3)
    m, nt, bs = make_mat("black_metal", "#111416", roughness=0.28, metallic=0.65)
    m, nt, bs = make_mat("black_glass", "#070A0C", roughness=0.10, coat=0.35,
                         coat_roughness=0.08)
    m, nt, bs = make_mat("brass", "#C3A06A", roughness=0.25, metallic=1.0)
    m, nt, bs = make_mat("champagne", "#C8B18D", roughness=0.32, metallic=0.82)
    m, nt, bs = make_mat("chrome", "#D2D4D3", roughness=0.12, metallic=1.0)
    m, nt, bs = make_mat("mirror", "#D6D6D2", roughness=0.045, metallic=1.0)
    m, nt, bs = make_mat("ceramic_white", "#F0ECE3", roughness=0.16, coat=0.32,
                         coat_roughness=0.07)
    m, nt, bs = make_mat("ceramic_sand", "#D8C9B3", roughness=0.38)
    m, nt, bs = make_mat("ceramic_cream", "#E7D8BF", roughness=0.30, coat=0.18)
    m, nt, bs = make_mat("ceramic_sage", "#889984", roughness=0.4)
    m, nt, bs = make_mat("ceramic_terracotta", "#B1785A", roughness=0.55)
    m, nt, bs = make_mat("quartz_cream", "#E3D8C6", roughness=0.20, coat=0.25,
                         coat_roughness=0.08)
    noise_mix(m, "#C8BDAA", "#F3ECDD", scale=4.2, detail=6.5, distortion=2.6,
              lo=0.34, hi=0.65, bump=0.04, bump_dist=0.0012)
    m, nt, bs = make_mat("stone_dining", "#DED3C3", roughness=0.21, coat=0.24)
    noise_mix(m, "#C4B7A3", "#F0E7D7", scale=3.9, detail=6.3, distortion=2.5,
              lo=0.32, hi=0.68, bump=0.045, bump_dist=0.0012)

    # --- textiles ---
    for nm, lo, hi, rough, sheen, scale, bump in [
        ("fabric_cream", "#D8CEBD", "#EBE2D2", 0.90, 0.32, 94, 0.35),
        ("fabric_oat", "#BAAD98", "#D1C4AE", 0.93, 0.25, 90, 0.38),
        ("fabric_rose", "#BC9D94", "#D7B9AF", 0.92, 0.30, 98, 0.34),
        ("fabric_taupe", "#8E8075", "#AA9B8C", 0.92, 0.24, 92, 0.36),
        ("fabric_sage", "#728476", "#94A597", 0.89, 0.30, 88, 0.34),
        ("fabric_mocha", "#5C473B", "#806557", 0.88, 0.25, 90, 0.36),
        ("fabric_white", "#E9E2D6", "#FAF5EA", 0.92, 0.30, 95, 0.33),
        ("rug_cream", "#D6C8B3", "#E5D8C3", 0.98, 0.18, 32, 0.55),
        ("rug_taupe", "#A99A89", "#C4B5A3", 0.98, 0.20, 35, 0.55),
        ("rug_rose", "#B6A39A", "#D0BAB0", 0.98, 0.18, 40, 0.5),
    ]:
        m, nt, bs = make_mat(nm, lo, roughness=rough, sheen=sheen)
        noise_mix(m, lo, hi, scale=scale, detail=2.5, distortion=0.2, lo=0.28, hi=0.72,
                  bump=bump, bump_dist=0.0035)
    m, nt, bs = make_mat("leather_taupe", "#716155",roughness=0.58)
    noise_mix(m, "#5E4F45", "#86766A", scale=120, detail=2.0, distortion=0.15,
              lo=0.3, hi=0.7, bump=0.22, bump_dist=0.002)
    m, nt, bs = make_mat("sheer_white", "#F7F2E9", roughness=0.88, sheen=0.25, alpha=0.62)
    m, nt, bs = make_mat("drape_taupe", "#9E8F82", roughness=0.85, sheen=0.18)
    noise_mix(m, "#8B7C70", "#B4A392", scale=55, detail=2.0, distortion=0.18,
              lo=0.25, hi=0.75, bump=0.22, bump_dist=0.0022)
    m, nt, bs = make_mat("drape_cream", "#D8CCBA", roughness=0.88, sheen=0.18)
    noise_mix(m, "#CEC0AE", "#EDE2D0", scale=60, detail=2.0, distortion=0.15,
              lo=0.25, hi=0.75, bump=0.2, bump_dist=0.0022)

    # --- glass, greenery, small decor ---
    m, nt, bs = make_mat("glass_clear", "#E8F5F3", roughness=0.025, ior=1.46,
                         transmission=1.0, coat=0.12)
    m, nt, bs = make_mat("glass_frost", "#E4EEE9", roughness=0.3, transmission=0.62)
    m, nt, bs = make_mat("glass_smoke", "#6A645D", roughness=0.07, transmission=0.65)
    m, nt, bs = make_mat("water", "#A5D0CD", roughness=0.05, transmission=0.9, ior=1.33)
    m, nt, bs = make_mat("leaf_green", "#4D7446", roughness=0.58)
    noise_mix(m, "#355A38", "#72915A", scale=20, detail=3.0, distortion=0.5,
              lo=0.3, hi=0.7, bump=0.28, bump_dist=0.0025)
    m, nt, bs = make_mat("leaf_sage", "#83977D", roughness=0.62)
    noise_mix(m, "#6D836B", "#A5B7A0", scale=24, detail=2.8, distortion=0.5,
              lo=0.3, hi=0.7, bump=0.24, bump_dist=0.002)
    m, nt, bs = make_mat("stem", "#633F2F", roughness=0.72)
    m, nt, bs = make_mat("flower_cream", "#F0EADF", roughness=0.72, sheen=0.3)
    noise_mix(m, "#DDD4C4", "#FFF9EF", scale=58, detail=2.0, distortion=0.2,
              lo=0.25, hi=0.75, bump=0.25, bump_dist=0.002)
    m, nt, bs = make_mat("flower_rose", "#D7AFA4", roughness=0.72, sheen=0.3)
    m, nt, bs = make_mat("flower_yellow", "#D6AC4E", roughness=0.62)
    m, nt, bs = make_mat("soil", "#3F3128", roughness=0.95)
    m, nt, bs = make_mat("food_bread", "#C58D5F", roughness=0.72)
    m, nt, bs = make_mat("food_cream", "#E6D1AF", roughness=0.72)
    m, nt, bs = make_mat("food_red", "#8E4A40", roughness=0.48)
    m, nt, bs = make_mat("book_green", "#536354", roughness=0.66)
    m, nt, bs = make_mat("book_sage", "#7F9481", roughness=0.68)
    m, nt, bs = make_mat("book_rose", "#B18B7D", roughness=0.68)
    m, nt, bs = make_mat("book_sand", "#D4C2A5", roughness=0.70)
    m, nt, bs = make_mat("book_cream", "#E6DCC8", roughness=0.72)
    m, nt, bs = make_mat("book_ink", "#273137", roughness=0.62)
    m, nt, bs = make_mat("book_terra", "#9A6045", roughness=0.70)
    m, nt, bs = make_mat("paper_white", "#F4EEE2", roughness=0.85)
    m, nt, bs = make_mat("peg_green", "#768E7D", roughness=0.76)
    m, nt, bs = make_mat("candle_wax", "#EEE4D2", roughness=0.60, coat=0.14)
    m, nt, bs = make_mat("blackboard", "#1C2422", roughness=0.72)
    m, nt, bs = make_mat("gold_soft", "#B28C4F", roughness=0.26, metallic=0.9)

    # emissive sources
    make_mat("led_warm", "#FFE3BF", roughness=0.4, emission=(1.0, 0.70, 0.43), emission_strength=14.0)
    make_mat("led_soft", "#FFEAD0", roughness=0.4, emission=(1.0, 0.80, 0.60), emission_strength=8.0)
    make_mat("downlight", "#FFF2DC", roughness=0.35, emission=(1.0, 0.83, 0.65), emission_strength=24.0)
    make_mat("sky_glow", "#FFFFFF", roughness=0.5, emission=(0.83, 0.93, 1.0), emission_strength=1.4)
    return MAT


def box(name, loc, size, mat=None, bevel=0.0, segments=2, rot=(0, 0, 0),
        coll="Architecture"):
    me = bpy.data.meshes.new(name + "_mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    _link(ob, coll)
    ob.location = loc
    ob.rotation_euler = Euler(rot, "XYZ")
    if mat is not None:
        me.materials.append(MAT[mat] if isinstance(mat, str) else mat)
    if bevel > 0:
        md = ob.modifiers.new("soft_edges", "BEVEL")
        md.width = bevel; md.segments = segments
        md.limit_method = "ANGLE"; md.angle_limit = math.radians(35)
        try:
            md.harden_normals = True
        except Exception:
            pass
        for p in me.polygons:
            p.use_smooth = True
        wn = ob.modifiers.new("weighted_normals", "WEIGHTED_NORMAL")
        wn.keep_sharp = True
    return ob


def cyl(name, loc, radius, depth, mat=None, verts=24, rot=(0, 0, 0),
        radius2=None, bevel=0.0, segments=2, coll="Furniture"):
    me = bpy.data.meshes.new(name + "_mesh")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts,
                          radius1=radius, radius2=(radius if radius2 is None else radius2),
                          depth=depth)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); _link(ob, coll)
    ob.location = loc; ob.rotation_euler = Euler(rot, "XYZ")
    if mat is not None:
        me.materials.append(MAT[mat] if isinstance(mat, str) else mat)
    for p in me.polygons:
        p.use_smooth = True
    if bevel > 0:
        md = ob.modifiers.new("soft_edges", "BEVEL"); md.width = bevel
        md.segments = segments
    return ob


def sphere(name, loc, radius, mat=None, scale=(1, 1, 1), sub=2, coll="Decor"):
    me = bpy.data.meshes.new(name + "_mesh")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=radius)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); _link(ob, coll)
    ob.location = loc; ob.scale = scale
    if mat is not None:
        me.materials.append(MAT[mat] if isinstance(mat, str) else mat)
    for p in me.polygons:
        p.use_smooth = True
    return ob


def plane_wave_curtain(name, x0, x1, y, z0, z1, mat, amp=0.035, folds=10,
                       axis="x", coll="Soft_furnishings"):
    """Wavy vertical curtain sheet. Axis x means width runs along X at constant Y."""
    nx = max(32, folds * 6); nz = 4
    verts = []; faces = []
    for i in range(nx + 1):
        t = i / nx
        u = x0 + (x1 - x0) * t
        w = amp * math.sin(t * folds * 2 * math.pi) + 0.012 * math.sin(t * folds * 5.3 * math.pi)
        for j in range(nz + 1):
            z = z0 + (z1 - z0) * j / nz
            if axis == "x":
                verts.append((u, y + w, z))
            else:
                verts.append((y + w, u, z))
    for i in range(nx):
        for j in range(nz):
            a = i * (nz + 1) + j
            faces.append((a, a + nz + 1, a + nz + 2, a + 1))
    me = bpy.data.meshes.new(name + "_mesh"); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me); _link(ob, coll)
    me.materials.append(MAT[mat] if isinstance(mat, str) else mat)
    for p in me.polygons:
        p.use_smooth = True
    return ob


def strip_light(name, loc, size, mat="led_warm", coll="Lighting", rot=(0, 0, 0)):
    return box(name, loc, size, mat, bevel=0, segments=1, rot=rot, coll=coll)


def save_blend():
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)


def clear_collection(name):
    c = bpy.data.collections.get(name)
    if c:
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)


def add_area(name, loc, target, energy, color, size, size_y=None):
    d = bpy.data.lights.new(name, "AREA"); d.energy = energy; d.color = color
    d.shape = "RECTANGLE" if size_y else "DISK"
    d.size = size
    if size_y: d.size_y = size_y
    o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    return o


def add_point(name, loc, energy, color, radius=0.12):
    d = bpy.data.lights.new(name, "POINT"); d.energy = energy; d.color = color
    d.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.visible_camera = False
    return o


def add_spot(name, loc, target, energy, color, size_deg=60, blend=0.6, radius=0.09):
    d = bpy.data.lights.new(name, "SPOT"); d.energy = energy; d.color = color
    d.spot_size = math.radians(size_deg); d.spot_blend = blend
    d.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    return o
