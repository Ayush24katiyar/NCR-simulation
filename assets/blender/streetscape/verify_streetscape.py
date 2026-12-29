"""Fresh-process GLB verification for the streetscape assets.

Usage (one fresh Blender process per asset):
  blender --background --factory-startup --python-exit-code 1 \
      --python assets/blender/streetscape/verify_streetscape.py -- \
      assets/exported/streetscape/<asset>.glb

Checks the raw GLB JSON chunk (axes, bounds, triangles, materials, emission,
extensions, no cameras/lights/textures/animations, identity nodes), then
re-imports it into an empty Blender scene and compares object names, triangle
counts, materials and bounds. Also confirms the sibling .blend and 960 x 640
preview PNG exist and are non-empty.
"""

import json
import os
import struct
import sys

import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
EXPORT_DIR = os.path.join(REPO_ROOT, "assets", "exported", "streetscape")

TOL = 0.012
PREVIEW_SIZE = (960, 640)

EXPECTED = {
    "metro_viaduct_pier": {
        "objects": {"Viaduct_Pier": 100, "Viaduct_Deck": 360},
        "tris_range": (400, 900),
        "materials": ["Concrete", "ConcreteDark", "Steel", "Fascia_Blue", "Emissive_Strip"],
        "emissive": {"Emissive_Strip": 2.5},
        "min_gltf": [-6.0, 0.0, -2.5],
        "max_gltf": [6.0, 9.0, 2.5],
        "collision_note": "pier footprint 2.2 x 2.2 m at origin; deck overhead",
    },
    "bus_stop": {
        "objects": {"BusStop_Frame": 240, "BusStop_BackPanel": 36, "BusStop_Bench": 108,
                    "BusStop_RouteBoard": 72},
        "tris_range": (300, 700),
        "materials": ["Concrete_Base", "Steel_Dark", "Roof_Blue", "Cream_Panel",
                      "Glass_Tint", "Wood_Slat", "Route_Green", "Route_Ochre",
                      "Emissive_Strip", "Emissive_RouteHeader"],
        "emissive": {"Emissive_Strip": 2.5, "Emissive_RouteHeader": 2.0},
        "min_gltf": [-2.0, 0.0, -0.75],
        "max_gltf": [2.0, 2.5, 0.75],
        "collision_note": "4.0 x 1.5 m full footprint",
    },
    "traffic_signal": {
        "objects": {"Signal_Pole": 140, "Signal_Head": 126, "Signal_PedBox": 48,
                    "Signal_StreetPlate": 18},
        "tris_range": (200, 500),
        "materials": ["Concrete_Base", "Steel_Galvanized", "Signal_Housing", "Lens_Red",
                      "Lens_Amber", "Emissive_LensGreen", "Lens_PedGreen",
                      "Emissive_PedRed", "Panel_Sign", "Plate_Accent"],
        "emissive": {"Emissive_LensGreen": 3.5, "Emissive_PedRed": 2.0},
        "min_gltf": [-0.175, 0.0, -0.175],
        "max_gltf": [4.50, 5.50, 0.33],
        "collision_note": "pole 0.35 x 0.35 m at origin; arm overhead",
    },
    "tree_round": {
        "objects": {"Tree_Trunk": 142, "Tree_Canopy": 280},
        "tris_range": (300, 700),
        "materials": ["Bark_Brown", "Bark_Light", "Leaf_Olive", "Leaf_Deep",
                      "Leaf_Sage", "Leaf_Green"],
        "emissive": {},
        "min_gltf": [-2.222, 0.0, -1.687],
        "max_gltf": [2.261, 6.500, 1.691],
        "collision_note": "trunk/base suggested 0.9 x 0.9 m around origin",
    },
    "tree_palm": {
        "objects": {"Palm_Trunk": 172, "Palm_Crown": 376},
        "tris_range": (300, 700),
        "materials": ["Trunk_Palm", "Trunk_Ring", "Frond_Green", "Frond_Olive", "Frond_Dry"],
        "emissive": {},
        "min_gltf": [-2.056, 0.0, -2.585],
        "max_gltf": [3.202, 7.000, 2.461],
        "collision_note": "trunk/base suggested 0.7 x 0.7 m around origin",
    },
    "bench_planter": {
        "objects": {"Planter_Concrete": 72, "Planter_Bench": 108, "Planter_Shrubs": 168},
        "tris_range": (200, 500),
        "materials": ["Concrete", "Concrete_Rim", "Soil_Dark", "Steel_Dark", "Wood_Slat",
                      "Shrub_Deep", "Shrub_Olive", "Shrub_Sage", "Shrub_Green"],
        "emissive": {},
        "min_gltf": [-1.30, 0.0, -0.35],
        "max_gltf": [1.30, 0.90, 0.35],
        "collision_note": "2.6 x 0.7 m full footprint",
    },
}


def glb_json_chunk(path):
    with open(path, "rb") as handle:
        data = handle.read()
    magic, version, total_length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2:
        raise AssertionError("Not a glTF 2.0 binary: %s" % path)
    chunk_length, chunk_type = struct.unpack_from("<I4s", data, 12)
    if chunk_type != b"JSON":
        raise AssertionError("First GLB chunk is not JSON")
    return json.loads(data[20:20 + chunk_length].decode("utf-8")), total_length, len(data)


def png_size(path):
    with open(path, "rb") as handle:
        header = handle.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise AssertionError("Preview is not a PNG: %s" % path)
    return struct.unpack(">II", header[16:24])


def main():
    argv = sys.argv
    if "--" not in argv or len(argv) < argv.index("--") + 2:
        raise SystemExit("Usage: verify_streetscape.py -- <path-to-streetscape.glb>")
    glb_path = os.path.abspath(argv[argv.index("--") + 1])
    stem = os.path.splitext(os.path.basename(glb_path))[0]
    if stem not in EXPECTED:
        raise SystemExit("Unknown streetscape stem: %s" % stem)
    expected = EXPECTED[stem]
    blend_path = os.path.join(SCRIPT_DIR, stem + ".blend")
    preview_path = os.path.join(SCRIPT_DIR, stem + "_preview.png")

    raw, declared_length, file_size = glb_json_chunk(glb_path)
    errors = []

    def check(condition, message):
        if not condition:
            errors.append(message)

    check(file_size == declared_length, "GLB byte size %d != declared %d" % (file_size, declared_length))
    check(raw.get("asset", {}).get("version") == "2.0", "asset.version is not 2.0")
    check(not raw.get("cameras"), "GLB contains cameras")
    check(not raw.get("images"), "GLB contains images")
    check(not raw.get("textures"), "GLB contains textures")
    check(not raw.get("samplers"), "GLB contains samplers")
    check(not raw.get("animations"), "GLB contains animations")
    check(not raw.get("skins"), "GLB contains skins")
    check(not raw.get("extensionsRequired"), "GLB requires optional extensions")

    allowed_extensions = {"KHR_materials_emissive_strength"}
    extensions_used = set(raw.get("extensionsUsed", []))
    check(extensions_used <= allowed_extensions,
          "Unexpected extensionsUsed: %r" % sorted(extensions_used - allowed_extensions))

    nodes = raw.get("nodes", [])
    transform_nodes = [node.get("name") for node in nodes
                       if any(key in node for key in ("matrix", "translation", "rotation", "scale"))]
    check(not transform_nodes, "Raw nodes with transforms: %r" % transform_nodes)
    raw_node_names = {node.get("name") for node in nodes}
    check(raw_node_names == set(expected["objects"]),
          "Raw node names %r != expected %r" % (sorted(raw_node_names), sorted(expected["objects"])))

    raw_triangles = 0
    raw_vertex_count = 0
    raw_min = [float("inf")] * 3
    raw_max = [float("-inf")] * 3
    attributes_seen = set()
    for mesh in raw.get("meshes", []):
        for primitive in mesh.get("primitives", []):
            attributes_seen.update(primitive.get("attributes", {}).keys())
            check("indices" in primitive, "Primitive without indices in %s" % mesh.get("name"))
            accessor = raw["accessors"][primitive["attributes"]["POSITION"]]
            raw_vertex_count += accessor["count"]
            for axis in range(3):
                raw_min[axis] = min(raw_min[axis], accessor["min"][axis])
                raw_max[axis] = max(raw_max[axis], accessor["max"][axis])
            raw_triangles += raw["accessors"][primitive["indices"]]["count"] // 3
    check(attributes_seen == {"POSITION", "NORMAL"},
          "Unexpected vertex attributes: %r" % sorted(attributes_seen))

    lo_tri, hi_tri = expected["tris_range"]
    check(lo_tri <= raw_triangles <= hi_tri,
          "Raw triangles %d outside target range %d..%d" % (raw_triangles, lo_tri, hi_tri))
    for axis, label in enumerate(("X", "Y", "Z")):
        check(abs(raw_min[axis] - expected["min_gltf"][axis]) <= TOL,
              "Raw min %s %.4f != expected %.4f" % (label, raw_min[axis], expected["min_gltf"][axis]))
        check(abs(raw_max[axis] - expected["max_gltf"][axis]) <= TOL,
              "Raw max %s %.4f != expected %.4f" % (label, raw_max[axis], expected["max_gltf"][axis]))
    check(abs(raw_min[1]) <= 0.002, "Asset is not resting on glTF Y=0 (min Y %.4f)" % raw_min[1])

    raw_materials = []
    raw_emissive = {}
    raw_material_names = set()
    for material in raw.get("materials", []):
        name = material.get("name")
        raw_material_names.add(name)
        pbr = material.get("pbrMetallicRoughness", {})
        check("baseColorTexture" not in pbr and "metallicRoughnessTexture" not in pbr,
              "Material %s references a texture" % name)
        check("normalTexture" not in material and "occlusionTexture" not in material
              and "emissiveTexture" not in material, "Material %s references a texture" % name)
        base = pbr.get("baseColorFactor")
        check(base is not None and len(base) == 4 and abs(base[3] - 1.0) < 1e-6,
              "Material %s is not opaque baseColorFactor" % name)
        emissive_factor = material.get("emissiveFactor")
        strength = material.get("extensions", {}).get("KHR_materials_emissive_strength", {}).get(
            "emissiveStrength", 1.0)
        has_emission = bool(emissive_factor and any(channel > 1e-6 for channel in emissive_factor))
        if has_emission:
            raw_emissive[name] = round(float(strength), 4)
            peak = round(max(emissive_factor) * float(strength), 4)
        else:
            peak = 0.0
        raw_materials.append({
            "name": name,
            "baseColorFactor": [round(c, 5) for c in base] if base else None,
            "metallic": round(float(pbr.get("metallicFactor", 1.0)), 3),
            "roughness": round(float(pbr.get("roughnessFactor", 1.0)), 3),
            "emissiveFactor": [round(c, 5) for c in emissive_factor] if has_emission else None,
            "emissiveStrength": round(float(strength), 4) if has_emission else 0.0,
            "peakEmission": peak,
            "doubleSided": bool(material.get("doubleSided", False)),
        })

    check(raw_material_names == set(expected["materials"]),
          "Raw materials %r != expected %r" % (sorted(raw_material_names), sorted(expected["materials"])))
    expected_emissive = set(expected["emissive"])
    check(set(raw_emissive) == expected_emissive,
          "Emissive materials %r != expected %r" % (sorted(raw_emissive), sorted(expected_emissive)))
    for name in raw_material_names:
        if name:
            check(name.startswith("Emissive_") == (name in raw_emissive),
                  "Emissive naming mismatch for %s" % name)
            if name in raw_emissive:
                check(raw_emissive[name] >= expected["emissive"][name],
                      "Emissive %s strength %.3f < %.3f" % (name, raw_emissive[name], expected["emissive"][name]))

    # Fresh import into an empty scene.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    result = bpy.ops.import_scene.gltf(filepath=glb_path)
    check("FINISHED" in result, "glTF import did not finish: %r" % (result,))
    bpy.context.view_layer.update()

    imported = sorted(bpy.context.scene.objects, key=lambda obj: obj.name)
    non_mesh = [obj.name for obj in imported if obj.type != "MESH"]
    mesh_objects = [obj for obj in imported if obj.type == "MESH"]
    check(not non_mesh, "Unexpected non-mesh imported objects: %r" % non_mesh)
    imported_names = {obj.name for obj in mesh_objects}
    check(imported_names == set(expected["objects"]),
          "Imported object names %r != expected %r" % (sorted(imported_names), sorted(expected["objects"])))

    imported_rows = []
    imported_tris = 0
    imported_materials = set()
    max_transform_delta = 0.0
    for obj in mesh_objects:
        mesh = obj.data
        tris = sum(max(0, len(poly.vertices) - 2) for poly in mesh.polygons)
        imported_tris += tris
        mats = sorted(slot.material.name for slot in obj.material_slots if slot.material)
        imported_materials.update(mats)
        expected_tris = expected["objects"].get(obj.name)
        check(tris == expected_tris, "%s imported tris %d != expected %s" % (obj.name, tris, expected_tris))
        check(obj.location.length < 1e-5, "%s has non-zero location %r" % (obj.name, tuple(obj.location)))
        check(abs(obj.scale.x - 1) < 1e-5 and abs(obj.scale.y - 1) < 1e-5 and abs(obj.scale.z - 1) < 1e-5,
              "%s has non-unit scale %r" % (obj.name, tuple(obj.scale)))
        for row in range(4):
            for col in range(4):
                want = 1.0 if row == col else 0.0
                max_transform_delta = max(max_transform_delta, abs(obj.matrix_world[row][col] - want))
        imported_rows.append({
            "name": obj.name,
            "triangles": tris,
            "vertices": len(mesh.vertices),
            "materials": mats,
            "location": [round(v, 5) for v in obj.location],
            "scale": [round(v, 5) for v in obj.scale],
        })
    check(max_transform_delta < 1e-5, "Imported object transforms are not identity")
    check(imported_tris == raw_triangles, "Imported tris %d != raw tris %d" % (imported_tris, raw_triangles))
    check(imported_materials == raw_material_names,
          "Imported materials %r != raw %r" % (sorted(imported_materials), sorted(raw_material_names)))

    # Material node checks after import (Principled BSDF, expected emission).
    for mat in bpy.data.materials:
        if mat.name not in raw_material_names:
            continue
        bsdf = next((node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED"), None)
        check(bsdf is not None, "Imported material %s has no Principled BSDF" % mat.name)
        if bsdf is not None:
            check("Base Color" in bsdf.inputs and "Roughness" in bsdf.inputs and "Metallic" in bsdf.inputs,
                  "Principled BSDF inputs missing on %s" % mat.name)
            strength = bsdf.inputs["Emission Strength"].default_value
            if mat.name in raw_emissive:
                check(strength > 0.0, "Imported emissive %s has zero strength" % mat.name)
            else:
                check(strength == 0.0, "Non-emissive %s has non-zero strength %.3f" % (mat.name, strength))

    # Sibling files.
    check(os.path.isfile(blend_path) and os.path.getsize(blend_path) > 0,
          "Missing or empty .blend: %s" % blend_path)
    check(os.path.isfile(preview_path) and os.path.getsize(preview_path) > 0,
          "Missing or empty preview PNG: %s" % preview_path)
    preview_dims = png_size(preview_path) if os.path.isfile(preview_path) else None
    check(preview_dims == PREVIEW_SIZE, "Preview dimensions %r != %r" % (preview_dims, PREVIEW_SIZE))

    dims = [raw_max[i] - raw_min[i] for i in range(3)]
    report = {
        "stem": stem,
        "glb_path": glb_path,
        "glb_bytes": file_size,
        "glb_declared_bytes": declared_length,
        "asset": raw.get("asset"),
        "extensionsUsed": sorted(extensions_used),
        "glb_nodes": [node.get("name") for node in nodes],
        "glb_raw_triangles": raw_triangles,
        "glb_raw_vertices": raw_vertex_count,
        "glb_materials": raw_materials,
        "glb_emissive_materials": raw_emissive,
        "glb_raw_bounds_min_xyz_gltf": [round(c, 4) for c in raw_min],
        "glb_raw_bounds_max_xyz_gltf": [round(c, 4) for c in raw_max],
        "glb_dimensions_w_h_d_m": [round(c, 4) for c in dims],
        "tris_target_range": list(expected["tris_range"]),
        "imported_object_count": len(mesh_objects),
        "imported_non_mesh_objects": non_mesh,
        "imported_objects": imported_rows,
        "imported_material_names": sorted(imported_materials),
        "imported_total_triangles": imported_tris,
        "all_object_transforms_identity": max_transform_delta < 1e-5,
        "blend_path": blend_path,
        "blend_exists": os.path.isfile(blend_path),
        "blend_bytes": os.path.getsize(blend_path) if os.path.isfile(blend_path) else None,
        "preview_path": preview_path,
        "preview_exists": os.path.isfile(preview_path),
        "preview_bytes": os.path.getsize(preview_path) if os.path.isfile(preview_path) else None,
        "preview_dimensions": list(preview_dims) if preview_dims else None,
        "collision_note": expected["collision_note"],
        "errors": errors,
    }
    print("VERIFY_JSON_BEGIN")
    print(json.dumps(report, indent=2))
    print("VERIFY_JSON_END")

    if errors:
        print("VERIFY_FAILED %s" % stem)
        for error in errors:
            print("  - %s" % error)
        raise AssertionError("%d verification error(s) for %s" % (len(errors), stem))
    print("VERIFY_OK %s tris=%d dims=%s bytes=%d" % (
        stem, raw_triangles, report["glb_dimensions_w_h_d_m"], file_size))


if __name__ == "__main__":
    main()
