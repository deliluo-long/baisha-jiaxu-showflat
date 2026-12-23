"""Write scene stats, a colour-capable mesh-only GLB, and save a presentable viewport."""
import bpy, json, os

ROOT = r"E:\github_star_project\ai_model_demo\baisha_jiaxu_sample"
scene = bpy.context.scene
meshes = [o for o in scene.objects if o.type == "MESH"]
lights = [o for o in scene.objects if o.type == "LIGHT"]
cams = [o for o in scene.objects if o.type == "CAMERA"]


def surface_node(mat):
    tree = getattr(mat, "node_tree", None)
    if not tree:
        return None
    nodes = [n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"]
    for n in nodes:
        for l in n.outputs[0].links:
            if l.to_node.type == "OUTPUT_MATERIAL":
                return n
    return nodes[0] if nodes else None


def base_color(mat):
    n = surface_node(mat)
    return tuple(n.inputs["Base Color"].default_value) if n else (0.6, 0.5, 0.4, 1.0)


# ---------------------------------------------------------------------------
# 1) Make the saved .blend open as a presentation: camera view, material preview.
#    Also fill the Material viewport colour from each Principled fallback, so
#    solid view is no longer a grey-block preview.
# ---------------------------------------------------------------------------
for mat in bpy.data.materials:
    if mat.use_nodes and mat.node_tree:
        c = base_color(mat)
        mat.diffuse_color = (c[0], c[1], c[2], 1.0)

try:
    wm = bpy.context.window_manager
    if wm.windows:
        wm.windows[0].workspace = bpy.data.workspaces.get("Layout", wm.windows[0].workspace)
except Exception as exc:
    print("workspace switch skipped:", exc)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            for space in area.spaces:
                if space.type == "VIEW_3D":
                    try:
                        space.shading.type = "MATERIAL"
                        space.shading.use_scene_world = True
                        space.shading.use_scene_lights = True
                        space.overlay.show_overlays = False
                        if space.region_3d:
                            space.region_3d.view_perspective = "CAMERA"
                    except Exception as exc:
                        print("viewport setting skipped:", exc)

scene.camera = bpy.data.objects.get("CAM_01_living") or scene.camera
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "baisha_jiaxu_model.blend"))
print("SAVED presentation viewport + editable scene")

# ---------------------------------------------------------------------------
# 2) GLB: glTF cannot represent Blender's Noise -> ColorRamp / Brick -> Base
#    Color shaders. The exporter silently drops those links and previously
#    produced a white baseColor. For export only, swap in copies that keep a
#    sampled fallback colour as a plain Base Color and preserve image textures.
#    The original procedural materials in the .blend are untouched.
# ---------------------------------------------------------------------------
for mat in list(bpy.data.materials):
    if mat.name.endswith("__gltf_export"):
        bpy.data.materials.remove(mat)

swaps = {}
export_links_cut = []
for mat in list(bpy.data.materials):
    if mat.name.endswith("__gltf_export"):
        continue
    safe = mat.copy()
    safe.name = mat.name + "__gltf_export"
    if safe.node_tree:
        for n in safe.node_tree.nodes:
            if n.type != "BSDF_PRINCIPLED":
                continue
            bc = n.inputs["Base Color"]
            if bc.is_linked:
                src = bc.links[0].from_node.type
                if src != "TEX_IMAGE":
                    export_links_cut.append(mat.name)
                    for l in list(bc.links):
                        safe.node_tree.links.remove(l)
            normal = n.inputs.get("Normal")
            if normal and normal.is_linked:
                for l in list(normal.links):
                    safe.node_tree.links.remove(l)
    swaps[mat] = safe

restore = []
for obj in meshes:
    for idx, slot in enumerate(obj.material_slots):
        old = slot.material
        if old in swaps:
            restore.append((obj, idx, old))
            slot.material = swaps[old]

print("GLB export material fallbacks:", len(export_links_cut), "procedural links cut;", len(swaps), "safe copies")

bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
out = os.path.join(ROOT, "baisha_jiaxu_model.glb")
try:
    bpy.ops.export_scene.gltf(
        filepath=out,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_cameras=False,
        export_lights=False,
        export_extras=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
    )
finally:
    # Always put the original procedural materials back and remove the copies.
    for obj, idx, old in restore:
        obj.material_slots[idx].material = old
    for safe in swaps.values():
        bpy.data.materials.remove(safe)
    bpy.ops.object.select_all(action="DESELECT")

# ---------------------------------------------------------------------------
# 3) Stats + lightweight GLB validation.
# ---------------------------------------------------------------------------
stats = {
    "project": "白沙珈序 102–103㎡ 样板间 · 三维重建",
    "source_scale": "概念级重建；尺寸由户型图对照与图像推断，非测绘/施工数据",
    "mesh_objects": len(meshes),
    "vertices": sum(len(o.data.vertices) for o in meshes),
    "polygons": sum(len(o.data.polygons) for o in meshes),
    "material_slots_in_file": len(bpy.data.materials),
    "lights": len(lights),
    "cameras": len(cams),
    "collections": {c.name: len(c.objects) for c in bpy.data.collections},
    "render_shots": 8,
    "images_png": 8,
    "glb_export": "baisha_jiaxu_model.glb",
    "blend_export": "baisha_jiaxu_model.blend",
    "glb_export_material_mode": "PBR colour fallback + image textures; no Blender procedural Node shaders",
    "glb_fallback_materials": len(export_links_cut),
}
stats["glb_bytes"] = os.path.getsize(out)

# Parse the JSON chunk: every material must now carry a colour factor or base texture.
import struct
with open(out, "rb") as fh:
    fh.seek(12)
    chunk_len, _ = struct.unpack("<II", fh.read(8))
    doc = json.loads(fh.read(chunk_len).decode("utf-8"))
no_colour = []
for m in doc.get("materials", []):
    pbr = m.get("pbrMetallicRoughness", {})
    if "baseColorFactor" not in pbr and "baseColorTexture" not in pbr:
        no_colour.append(m.get("name", "<unnamed>"))
stats["glb_materials"] = len(doc.get("materials", []))
stats["glb_textures"] = len(doc.get("textures", []))
stats["glb_materials_without_colour"] = no_colour
print("GLB post-check:", stats["glb_materials"], "materials,", stats["glb_textures"], "textures; no colour:", no_colour)

with open(os.path.join(ROOT, "analysis", "model_stats.json"), "w", encoding="utf-8", newline="\n") as fh:
    json.dump(stats, fh, ensure_ascii=False, indent=2)
    fh.write("\n")
print(json.dumps(stats, ensure_ascii=False, indent=2))
