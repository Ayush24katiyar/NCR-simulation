"""Fresh-process GLB verification for the low-poly props.

Usage:
  blender --background --factory-startup --python-exit-code 1 \
      --python assets/blender/props/verify_glb.py -- assets/exported/props/<prop>.glb
"""

import json
import os
import struct
import sys

import bpy
from mathutils import Vector


def glb_json_chunk(path):
    with open(path, "rb") as handle:
        data = handle.read()
    magic, version, total_length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2:
        raise ValueError("Not a glTF 2.0 binary: %s" % path)
    chunk_length, chunk_type = struct.unpack_from("<I4s", data, 12)
    if chunk_type != b"JSON":
        raise ValueError("First GLB chunk is not JSON")
    return json.loads(data[20:20 + chunk_length].decode("utf-8")), total_length


def main():
    argv = sys.argv
    if "--" not in argv or len(argv) < argv.index("--") + 2:
        raise SystemExit("Usage: verify_glb.py -- <path-to-prop.glb>")
    glb_path = os.path.abspath(argv[argv.index("--") + 1])
    known_root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
    stem = os.path.splitext(os.path.basename(glb_path))[0]
    blend_path = os.path.join(known_root, "assets", "blender", "props", stem + ".blend")
    preview_path = os.path.join(known_root, "assets", "blender", "props", stem + "_preview.png")

    raw, declared_length = glb_json_chunk(glb_path)
    file_size = os.path.getsize(glb_path)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    result = bpy.ops.import_scene.gltf(filepath=glb_path)
    if "FINISHED" not in result:
        raise RuntimeError("glTF import did not finish: %r" % (result,))

    mesh_objects = sorted((obj for obj in bpy.context.scene.objects if obj.type == "MESH"),
                          key=lambda obj: obj.name)
    other_objects = sorted((obj for obj in bpy.context.scene.objects if obj.type != "MESH"),
                           key=lambda obj: obj.name)

    bpy.context.view_layer.update()
    mins = Vector((float("inf"),) * 3)
    maxs = Vector((float("-inf"),) * 3)
    object_rows = []
    total_triangles = 0
    all_materials = set()
    for obj in mesh_objects:
        for corner in obj.bound_box:
            world = obj.matrix_world @ Vector(corner)
            for axis in range(3):
                mins[axis] = min(mins[axis], world[axis])
                maxs[axis] = max(maxs[axis], world[axis])
        mesh = obj.data
        triangles = sum(max(0, len(poly.vertices) - 2) for poly in mesh.polygons)
        total_triangles += triangles
        mats = sorted({slot.material.name for slot in obj.material_slots if slot.material})
        all_materials.update(mats)
        object_rows.append({
            "name": obj.name,
            "triangles": triangles,
            "vertices_imported": len(mesh.vertices),
            "materials": mats,
            "location": [round(value, 5) for value in obj.location],
            "scale": [round(value, 5) for value in obj.scale],
        })

    raw_materials = []
    for material in raw.get("materials", []):
        entry = {"name": material.get("name")}
        if "emissiveFactor" in material:
            entry["emissiveFactor"] = material["emissiveFactor"]
        strength = material.get("extensions", {}).get("KHR_materials_emissive_strength", {})
        if "emissiveStrength" in strength:
            entry["emissiveStrength"] = strength["emissiveStrength"]
        raw_materials.append(entry)

    raw_mins = [float("inf")] * 3
    raw_maxs = [float("-inf")] * 3
    raw_triangles = 0
    for mesh in raw.get("meshes", []):
        for primitive in mesh.get("primitives", []):
            accessor = raw["accessors"][primitive["attributes"]["POSITION"]]
            for axis in range(3):
                raw_mins[axis] = min(raw_mins[axis], accessor["min"][axis])
                raw_maxs[axis] = max(raw_maxs[axis], accessor["max"][axis])
            indices = primitive.get("indices")
            if indices is not None:
                raw_triangles += raw["accessors"][indices]["count"] // 3
    raw_transform_nodes = []
    for node in raw.get("nodes", []):
        transform = {key: node[key] for key in ("matrix", "translation", "rotation", "scale")
                     if key in node}
        if transform:
            raw_transform_nodes.append({"name": node.get("name"), **transform})

    dims = maxs - mins
    max_transform_delta = 0.0
    for obj in mesh_objects:
        for row in range(4):
            for col in range(4):
                expected = 1.0 if row == col else 0.0
                max_transform_delta = max(max_transform_delta,
                                          abs(obj.matrix_world[row][col] - expected))
    summary = {
        "glb": glb_path,
        "glb_bytes": file_size,
        "glb_declared_bytes": declared_length,
        "asset": raw.get("asset"),
        "extensionsUsed": raw.get("extensionsUsed", []),
        "glb_node_names": [node.get("name") for node in raw.get("nodes", [])],
        "glb_camera_count": len(raw.get("cameras", [])),
        "glb_image_count": len(raw.get("images", [])),
        "glb_materials": raw_materials,
        "glb_raw_triangles": raw_triangles,
        "glb_raw_bounds_min_xyz_gltf": [round(value, 4) for value in raw_mins],
        "glb_raw_bounds_max_xyz_gltf": [round(value, 4) for value in raw_maxs],
        "glb_raw_dimensions_xyz_gltf_width_height_depth": [
            round(raw_maxs[0] - raw_mins[0], 4),
            round(raw_maxs[1] - raw_mins[1], 4),
            round(raw_maxs[2] - raw_mins[2], 4),
        ],
        "glb_raw_nodes_with_transforms": raw_transform_nodes,
        "import_result": sorted(result),
        "imported_non_mesh_objects": [obj.name for obj in other_objects],
        "imported_object_count": len(mesh_objects) + len(other_objects),
        "imported_objects": object_rows,
        "imported_material_names": sorted(all_materials),
        "total_triangles": total_triangles,
        "blender_bounds_min_xyz": [round(value, 4) for value in mins],
        "blender_bounds_max_xyz": [round(value, 4) for value in maxs],
        "width_m_x": round(dims.x, 4),
        "depth_m_blender_y": round(dims.y, 4),
        "height_m_z": round(dims.z, 4),
        "gltf_axes_width_x_height_y_depth_z": [round(dims.x, 4), round(dims.z, 4), round(dims.y, 4)],
        "all_object_transforms_identity": max_transform_delta < 1e-5,
        "max_transform_delta": round(max_transform_delta, 8),
        "blend_path": blend_path,
        "blend_exists": os.path.isfile(blend_path),
        "blend_bytes": os.path.getsize(blend_path) if os.path.isfile(blend_path) else None,
        "preview_path": preview_path,
        "preview_exists": os.path.isfile(preview_path),
        "preview_bytes": os.path.getsize(preview_path) if os.path.isfile(preview_path) else None,
    }
    print("VERIFY_JSON_BEGIN")
    print(json.dumps(summary, indent=2))
    print("VERIFY_JSON_END")

    if other_objects:
        raise AssertionError("Unexpected non-mesh objects imported: %r" % [o.name for o in other_objects])
    if raw.get("cameras") or raw.get("images"):
        raise AssertionError("GLB should contain no cameras or images")


if __name__ == "__main__":
    main()
