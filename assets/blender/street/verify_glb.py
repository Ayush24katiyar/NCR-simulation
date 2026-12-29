"""Fresh-process GLB verification for the street-commerce props.

Usage:
  blender --background --factory-startup --python-exit-code 1 \
      --python assets/blender/street/verify_glb.py -- assets/exported/street/<prop>.glb

Checks the raw GLB JSON chunk and a Blender re-import of the same file, then
asserts the recorded expectations for that asset (objects, triangle count,
materials, glTF-axis bounds, identity transforms, sibling .blend/preview) and
exits non-zero on any mismatch.
"""

import json
import os
import struct
import sys

import bpy
from mathutils import Vector

EXPECTED = {
    "shopfront_row": {
        "objects": ["Shopfront_AC", "Shopfront_Awnings", "Shopfront_Roof", "Shopfront_Shell",
                    "Shopfront_Shutters", "Shopfront_Signs"],
        "triangles": 1796,
        "materials": ["Ac_White", "Awning_Green", "Awning_Red", "Awning_Stripe", "Awning_Yellow",
                      "Emissive_Sign", "Emissive_Tube", "Glass", "Metal", "Plaster", "Plaster_Dark",
                      "Plaster_Trim", "Plinth", "Shutter", "Shutter_Dark", "Sign", "Sign_Cream",
                      "Sign_Green", "Sign_Red", "Sign_Yellow", "Tank_Black"],
        "emissive": {"Emissive_Sign": 3.0, "Emissive_Tube": 6.0},
        "gltf_min": [-6.0, 0.0, -2.0],
        "gltf_max": [6.0, 4.2, 2.0],
    },
    "auto_stand": {
        "objects": ["AutoStand_BayMark", "AutoStand_Bench", "AutoStand_Bollards", "AutoStand_Gantry"],
        "triangles": 528,
        "materials": ["Bench_Wood", "Emissive_Sign", "Metal", "Sign_Black", "Sign_Yellow", "Steel_Paint"],
        "emissive": {"Emissive_Sign": 4.0},
        "gltf_min": [-4.5, 0.0, -1.26],
        "gltf_max": [4.5, 2.4, 1.25],
    },
    "paan_cart": {
        "objects": ["PaanCart_Body", "PaanCart_Bulbs", "PaanCart_Case", "PaanCart_Jars",
                    "PaanCart_Sign", "PaanCart_Umbrella", "PaanCart_Wheels"],
        "triangles": 770,
        "materials": ["Cart_Amber", "Cart_Green", "Cart_Red", "Cart_Yellow", "Emissive_Bulb",
                      "Emissive_Sign", "Glass", "Steel", "Steel_Dark", "Tire"],
        "emissive": {"Emissive_Bulb": 8.0, "Emissive_Sign": 3.2},
        "gltf_min": [-1.1, 0.0, -0.68],
        "gltf_max": [1.1, 2.2, 0.68],
    },
    "hoarding": {
        "objects": ["Hoarding_Billboard", "Hoarding_Poster", "Hoarding_Posts"],
        "triangles": 439,
        "materials": ["Concrete_Footing", "Emissive_Lamp", "Emissive_Poster", "Frame_Steel",
                      "Frame_Steel_Dark", "Poster_Cream", "Poster_Green", "Poster_Navy",
                      "Poster_Saffron", "Poster_Sky", "Poster_Teal", "Poster_Terracotta"],
        "emissive": {"Emissive_Lamp": 6.0, "Emissive_Poster": 1.8},
        "gltf_min": [-3.58, 0.0, -0.75],
        "gltf_max": [3.58, 7.58, 0.61],
    },
}


def glb_json_chunk(path):
    with open(path, "rb") as handle:
        data = handle.read()
    magic, version, total_length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2:
        raise ValueError("Not a glTF 2.0 binary: %s" % path)
    if total_length != len(data):
        raise ValueError("GLB length header %d != file size %d" % (total_length, len(data)))
    chunk_length, chunk_type = struct.unpack_from("<I4s", data, 12)
    if chunk_type != b"JSON":
        raise ValueError("First GLB chunk is not JSON")
    return json.loads(data[20:20 + chunk_length].decode("utf-8")), total_length


def png_dimensions(path):
    with open(path, "rb") as handle:
        header = handle.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Not a PNG: %s" % path)
    width, height = struct.unpack(">II", header[16:24])
    return [width, height]


def close(a, b, tol=1e-4):
    return abs(a - b) <= tol


def main():
    argv = sys.argv
    if "--" not in argv or len(argv) < argv.index("--") + 2:
        raise SystemExit("Usage: verify_glb.py -- <path-to-prop.glb>")
    glb_path = os.path.abspath(argv[argv.index("--") + 1])
    street_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.abspath(os.path.join(street_dir, "..", "..", ".."))
    stem = os.path.splitext(os.path.basename(glb_path))[0]
    if stem not in EXPECTED:
        raise SystemExit("No expectation table entry for %r" % stem)
    expected = EXPECTED[stem]
    blend_path = os.path.join(street_dir, stem + ".blend")
    preview_path = os.path.join(street_dir, stem + "_preview.png")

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
    raw_emissive = {}
    for material in raw.get("materials", []):
        entry = {"name": material.get("name")}
        if "emissiveFactor" in material:
            entry["emissiveFactor"] = material["emissiveFactor"]
            raw_emissive[material["name"]] = 1.0
        strength = material.get("extensions", {}).get("KHR_materials_emissive_strength", {})
        if "emissiveStrength" in strength:
            entry["emissiveStrength"] = strength["emissiveStrength"]
            raw_emissive[material["name"]] = strength["emissiveStrength"]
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

    # Blender import axes: X = glTF X, Y = -glTF Z, Z = glTF Y.
    gltf_min = [mins.x, mins.z, -maxs.y]
    gltf_max = [maxs.x, maxs.z, -mins.y]
    dims = maxs - mins
    max_transform_delta = 0.0
    for obj in mesh_objects:
        for row in range(4):
            for col in range(4):
                expected_value = 1.0 if row == col else 0.0
                max_transform_delta = max(max_transform_delta,
                                          abs(obj.matrix_world[row][col] - expected_value))

    png_dims = png_dimensions(preview_path) if os.path.isfile(preview_path) else None
    summary = {
        "glb": glb_path,
        "glb_bytes": file_size,
        "glb_declared_bytes": declared_length,
        "asset": raw.get("asset"),
        "extensionsUsed": raw.get("extensionsUsed", []),
        "glb_node_names": sorted(node.get("name") for node in raw.get("nodes", [])),
        "glb_camera_count": len(raw.get("cameras", [])),
        "glb_image_count": len(raw.get("images", [])),
        "glb_texture_count": len(raw.get("textures", [])),
        "glb_animation_count": len(raw.get("animations", [])),
        "glb_skin_count": len(raw.get("skins", [])),
        "glb_materials": raw_materials,
        "glb_emissive_strengths": raw_emissive,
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
        "gltf_bounds_min_xyz": [round(value, 4) for value in gltf_min],
        "gltf_bounds_max_xyz": [round(value, 4) for value in gltf_max],
        "gltf_axes_width_x_height_y_depth_z": [round(dims.x, 4), round(dims.z, 4), round(dims.y, 4)],
        "all_object_transforms_identity": max_transform_delta < 1e-5,
        "max_transform_delta": round(max_transform_delta, 8),
        "blend_path": blend_path,
        "blend_exists": os.path.isfile(blend_path),
        "blend_bytes": os.path.getsize(blend_path) if os.path.isfile(blend_path) else None,
        "preview_path": preview_path,
        "preview_exists": os.path.isfile(preview_path),
        "preview_bytes": os.path.getsize(preview_path) if os.path.isfile(preview_path) else None,
        "preview_dimensions": png_dims,
    }

    failures = []

    def check(condition, message):
        if not condition:
            failures.append(message)

    check((raw.get("asset") or {}).get("version") == "2.0", "asset.version is not 2.0")
    check(file_size == declared_length, "GLB byte size != header length")
    check(sorted(node.get("name") for node in raw.get("nodes", [])) == expected["objects"],
          "raw node names differ from expectations: %r" % summary["glb_node_names"])
    check([obj.name for obj in mesh_objects] == expected["objects"],
          "imported mesh names differ from expectations")
    check(not other_objects, "unexpected non-mesh objects: %r" % [o.name for o in other_objects])
    check(not raw.get("cameras"), "GLB contains cameras")
    check(not raw.get("images") and not raw.get("textures"), "GLB contains images/textures")
    check(not raw.get("animations") and not raw.get("skins"), "GLB contains animations/skins")
    check(not raw_transform_nodes, "raw glTF nodes carry transforms: %r" % raw_transform_nodes)
    check(max_transform_delta < 1e-5, "imported objects are not identity transforms")
    check(raw_triangles == total_triangles == expected["triangles"],
          "triangle mismatch raw=%d imported=%d expected=%d"
          % (raw_triangles, total_triangles, expected["triangles"]))
    check(sorted(all_materials) == expected["materials"],
          "material set differs: %r" % sorted(all_materials))
    check(sorted(raw_emissive) == sorted(expected["emissive"]),
          "emissive material set differs: %r" % sorted(raw_emissive))
    for name, strength in expected["emissive"].items():
        check(name in raw_emissive and close(raw_emissive[name], strength, 1e-3),
              "emissive strength for %s: %r != %r" % (name, raw_emissive.get(name), strength))
    for axis in range(3):
        check(close(raw_mins[axis], expected["gltf_min"][axis], 1e-3),
              "raw glTF min axis %d: %r != %r" % (axis, raw_mins[axis], expected["gltf_min"][axis]))
        check(close(raw_maxs[axis], expected["gltf_max"][axis], 1e-3),
              "raw glTF max axis %d: %r != %r" % (axis, raw_maxs[axis], expected["gltf_max"][axis]))
        check(close(gltf_min[axis], expected["gltf_min"][axis], 1e-3),
              "imported glTF min axis %d: %r != %r" % (axis, gltf_min[axis], expected["gltf_min"][axis]))
        check(close(gltf_max[axis], expected["gltf_max"][axis], 1e-3),
              "imported glTF max axis %d: %r != %r" % (axis, gltf_max[axis], expected["gltf_max"][axis]))
    check(close(raw_mins[1], 0.0, 1e-3), "asset is not grounded at Y=0 in glTF space")
    check(os.path.isfile(blend_path), "sibling .blend missing: %s" % blend_path)
    check(os.path.isfile(preview_path), "preview PNG missing: %s" % preview_path)
    check(png_dims == [960, 640], "preview dimensions %r != [960, 640]" % (png_dims,))
    check(sorted(raw.get("extensionsUsed", [])) == ["KHR_materials_emissive_strength"],
          "unexpected extensionsUsed: %r" % raw.get("extensionsUsed", []))
    check(len(raw.get("buffers", [])) == 1 and "uri" not in raw.get("buffers", [{}])[0],
          "GLB should embed a single binary buffer")
    summary["failures"] = failures

    print("VERIFY_JSON_BEGIN")
    print(json.dumps(summary, indent=2))
    print("VERIFY_JSON_END")
    if failures:
        print("VERIFY_FAILED", stem)
        for failure in failures:
            print("  -", failure)
        raise SystemExit(1)
    print("VERIFY_OK", stem, "tris=%d" % total_triangles, "bytes=%d" % file_size)


if __name__ == "__main__":
    main()
