#!/usr/bin/env python3
"""Audit a GLB's world-space bounds and derive Cesium ENU placement values.

Run:
    python inspect_glb_geo.py house.glb --yaw-degrees -90 --lift-meters 0.25

What this does:
  * reads the glTF 2.0 JSON chunk and composes every node's matrix/TRS;
  * transforms POSITION accessor bounding boxes with those node transforms;
  * reports the real world-space bounding box in glTF coordinates (metres);
  * converts that box to the placement values used by cesium_geo_placement.js.

What this does NOT do:
  * prove that the reconstructed geometry equals the real building;
  * convert BD-09/GCJ-02 to WGS 84 or verify an anchor;
  * apply terrain height or replace the display-only liftMeters value.
"""
import argparse
import json
import math
import struct
import sys
from pathlib import Path


class GlbError(ValueError):
    pass


def read_glb_json(path):
    data = Path(path).read_bytes()
    if len(data) < 20:
        raise GlbError("file is too small to be a GLB")
    magic, version, total_length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF":
        raise GlbError("not a binary glTF (missing glTF magic)")
    if version != 2:
        raise GlbError("only glTF 2.0 GLB is supported (found version %s)" % version)
    end = min(len(data), total_length) if total_length else len(data)
    offset = 12
    while offset + 8 <= end:
        chunk_length, chunk_type = struct.unpack_from("<I4s", data, offset)
        start = offset + 8
        stop = start + chunk_length
        if stop > end:
            raise GlbError("truncated GLB chunk")
        if chunk_type == b"JSON":
            raw = data[start:stop].rstrip(b" \t\r\n\x00")
            return json.loads(raw.decode("utf-8"))
        offset = stop
    raise GlbError("GLB has no JSON chunk")


def identity():
    return [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ]


def multiply(a, b):
    return [
        [sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)]
        for r in range(4)
    ]


def node_local_matrix(node):
    if "matrix" in node:
        flat = node["matrix"]
        if len(flat) != 16:
            raise GlbError("node matrix must have 16 values")
        # glTF stores matrices in column-major order.
        return [[float(flat[c * 4 + r]) for c in range(4)] for r in range(4)]

    tx, ty, tz = node.get("translation", [0.0, 0.0, 0.0])
    qx, qy, qz, qw = node.get("rotation", [0.0, 0.0, 0.0, 1.0])
    sx, sy, sz = node.get("scale", [1.0, 1.0, 1.0])
    norm = math.sqrt(qx * qx + qy * qy + qz * qz + qw * qw)
    if norm == 0:
        raise GlbError("node has a zero-length rotation quaternion")
    x, y, z, w = qx / norm, qy / norm, qz / norm, qw / norm

    # T * R * S, row-major internally.
    return [
        [(1 - 2 * (y * y + z * z)) * sx, 2 * (x * y - z * w) * sy, 2 * (x * z + y * w) * sz, tx],
        [2 * (x * y + z * w) * sx, (1 - 2 * (x * x + z * z)) * sy, 2 * (y * z - x * w) * sz, ty],
        [2 * (x * z - y * w) * sx, 2 * (y * z + x * w) * sy, (1 - 2 * (x * x + y * y)) * sz, tz],
        [0.0, 0.0, 0.0, 1.0],
    ]


def transform_point(matrix, point):
    x, y, z = point
    return [
        matrix[r][0] * x + matrix[r][1] * y + matrix[r][2] * z + matrix[r][3]
        for r in range(3)
    ]


def scene_roots(doc):
    scenes = doc.get("scenes") or []
    if scenes:
        scene_index = int(doc.get("scene", 0))
        if scene_index < 0 or scene_index >= len(scenes):
            raise GlbError("default scene index is out of range")
        return scene_index, list(scenes[scene_index].get("nodes", []))

    referenced = set()
    for node in doc.get("nodes", []):
        referenced.update(node.get("children", []))
    return None, [i for i in range(len(doc.get("nodes", []))) if i not in referenced]


def world_bounds(doc):
    nodes = doc.get("nodes", [])
    meshes = doc.get("meshes", [])
    accessors = doc.get("accessors", [])
    roots_scene, roots = scene_roots(doc)
    lo = [float("inf")] * 3
    hi = [float("-inf")] * 3
    visited = 0
    mesh_nodes = 0
    scaled_nodes = set()

    def visit(index, parent, path):
        nonlocal visited, mesh_nodes
        if index < 0 or index >= len(nodes):
            raise GlbError("node index is out of range: %s" % index)
        if index in path:
            raise GlbError("node hierarchy contains a cycle at node %s" % index)
        node = nodes[index]
        matrix = multiply(parent, node_local_matrix(node))
        visited += 1
        scale = node.get("scale", [1.0, 1.0, 1.0])
        if any(abs(float(value) - 1.0) > 1e-6 for value in scale):
            scaled_nodes.add(index)
        if "mesh" in node:
            mesh_nodes += 1
            mesh_index = int(node["mesh"])
            if mesh_index < 0 or mesh_index >= len(meshes):
                raise GlbError("mesh index is out of range: %s" % mesh_index)
            for primitive in meshes[mesh_index].get("primitives", []):
                accessor_index = primitive.get("attributes", {}).get("POSITION")
                if accessor_index is None:
                    continue
                accessor = accessors[int(accessor_index)]
                if "min" not in accessor or "max" not in accessor:
                    raise GlbError(
                        "POSITION accessor %s has no min/max; re-export or extend this script"
                        % accessor_index
                    )
                amin, amax = accessor["min"], accessor["max"]
                for x in (amin[0], amax[0]):
                    for y in (amin[1], amax[1]):
                        for z in (amin[2], amax[2]):
                            point = transform_point(matrix, (x, y, z))
                            for axis in range(3):
                                lo[axis] = min(lo[axis], point[axis])
                                hi[axis] = max(hi[axis], point[axis])
        for child in node.get("children", []):
            visit(int(child), matrix, path | {index})

    for root in roots:
        visit(int(root), identity(), set())
    if visited == 0 or not (math.isfinite(lo[0]) and math.isfinite(hi[0])):
        raise GlbError("scene contains no mesh POSITION data")
    return {
        "sceneIndex": roots_scene,
        "nodeCount": visited,
        "meshNodeCount": mesh_nodes,
        "nodesWithNonUnitScale": len(scaled_nodes),
        "min": lo,
        "max": hi,
        "size": [hi[i] - lo[i] for i in range(3)],
    }


def rounded(values, digits=6):
    return [round(float(value), digits) for value in values]


def placement_from_bounds(bounds, yaw_degrees=-90.0, lift_meters=0.25):
    """Map glTF world bounds to the module's ENU placement values.

    CesiumJS 1.148.1 with the default glTF orientation (up +Y, forward +Z)
    applies the effective axis correction (x, y, z) -> (z, x, y). The module
    then rotates the frame about local up by yawDegrees (default -90). So the
    centre used for centring must be rotated by the same yaw.
    """
    size_x, size_y, size_z = bounds["size"]
    center_x = (bounds["min"][0] + bounds["max"][0]) / 2.0
    center_y = (bounds["min"][1] + bounds["max"][1]) / 2.0
    center_z = (bounds["min"][2] + bounds["max"][2]) / 2.0

    # Pre-yaw ENU in CesiumJS 1.148.1: east=+glTF.z, north=+glTF.x, up=+glTF.y.
    pre_east, pre_north = center_z, center_x
    yaw = math.radians(yaw_degrees)
    cos_yaw, sin_yaw = math.cos(yaw), math.sin(yaw)
    center_east = cos_yaw * pre_east - sin_yaw * pre_north
    center_north = sin_yaw * pre_east + cos_yaw * pre_north

    return {
        "centerEastMeters": round(center_east, 6),
        "centerNorthMeters": round(center_north, 6),
        "liftMeters": round(float(lift_meters), 6),
        "yawDegrees": round(float(yaw_degrees), 6),
    }


def footprint_after_yaw(bounds, yaw_degrees):
    size_x, size_y, size_z = bounds["size"]
    yaw = math.radians(yaw_degrees)
    c, s = abs(math.cos(yaw)), abs(math.sin(yaw))
    # Pre-yaw horizontal extents: east=z size, north=x size.
    return {
        "eastWest": round(c * size_z + s * size_x, 4),
        "northSouth": round(s * size_z + c * size_x, 4),
        "height": round(size_y, 4),
    }


def inspect(path, yaw_degrees=-90.0, lift_meters=0.25):
    file_path = Path(path)
    doc = read_glb_json(file_path)
    asset = doc.get("asset", {})
    bounds = world_bounds(doc)
    placement = placement_from_bounds(bounds, yaw_degrees, lift_meters)
    return {
        "file": file_path.name,
        "gltfVersion": asset.get("version"),
        "generator": asset.get("generator"),
        "sceneIndex": bounds["sceneIndex"],
        "nodeCount": bounds["nodeCount"],
        "meshNodeCount": bounds["meshNodeCount"],
        "nodesWithNonUnitScale": bounds["nodesWithNonUnitScale"],
        "units": {
            "gltfLengthUnit": "metre",
            "scaleBasis": "assumes the model was authored and exported at metric size; not an as-built verification",
        },
        "worldBounds": {
            "min": rounded(bounds["min"]),
            "max": rounded(bounds["max"]),
            "size": rounded(bounds["size"]),
        },
        "placement": placement,
        "footprintMeters": footprint_after_yaw(bounds, yaw_degrees),
        "axisBasis": {
            "testedRuntime": "CesiumJS 1.148.1",
            "defaultYawMinus90": {"east": "+gltf.x", "north": "-gltf.z", "up": "+gltf.y"},
            "note": "Re-check the axis mapping after a Cesium upgrade or a non-default forwardAxis.",
        },
    }


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("glb", help="GLB file to inspect")
    parser.add_argument("--yaw-degrees", type=float, default=-90.0, help="yaw passed to cesium_geo_placement.js (default: -90)")
    parser.add_argument("--lift-meters", type=float, default=0.25, help="display-only vertical lift (default: 0.25)")
    parser.add_argument("--json-out", help="also write the audit as UTF-8 JSON")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    try:
        result = inspect(args.glb, args.yaw_degrees, args.lift_meters)
    except (OSError, GlbError, ValueError, KeyError, IndexError) as error:
        print("inspect_glb_geo: %s" % error, file=sys.stderr)
        return 2

    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.json_out:
        output = Path(args.json_out)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text, encoding="utf-8")
    print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
