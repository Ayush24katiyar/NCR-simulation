#!/usr/bin/env python3
"""Fresh-process verification of the vehicles_extra GLBs.

Run from the repo root (one fresh Blender process per vehicle, or all):
    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background ^
        --factory-startup --python-exit-code 1 ^
        --python assets/blender/vehicles_extra/verify_glb.py -- e_rickshaw

Pass one of e_rickshaw | city_bus | delivery_scooter | sedan, or `all` (default).
For each GLB it (1) parses the GLB container + JSON chunk directly, (2) clears
the scene and re-imports the GLB with the Blender glTF importer, then checks
nodes/names, wheel pivots, transforms, triangle counts, bounds, materials,
emissives and companion files. Raises on any failed check (non-zero exit).
"""

import json
import os
import struct
import sys

sys.dont_write_bytecode = True

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.dirname(os.path.dirname(HERE))
GLB_DIR = os.path.join(ASSETS_DIR, "exported", "vehicles_extra")

REQUIRED_FILES = ("glb", "blend", "py", "preview")

SPECS = {
    "e_rickshaw": {
        "glb": "e_rickshaw.glb",
        "blend": "e_rickshaw.blend",
        "py": "build_e_rickshaw.py",
        "preview": "previews/e_rickshaw.png",
        "objects": ["Body", "Wheel_FL", "Wheel_RL", "Wheel_RR"],
        "wheels": {
            "Wheel_FL": (0.0, 0.235, 0.930),
            "Wheel_RL": (0.510, 0.260, -0.720),
            "Wheel_RR": (-0.510, 0.260, -0.720),
        },
        "tris": (1500, 3000),
        "dims": (1.156, 2.520, 1.750),
        "dim_tol": 0.03,
        "materials": ["Body", "Canopy", "Trim", "Chrome", "Glass", "Tire", "Seat", "Headlight", "Taillight"],
        "emissive": ["Headlight", "Taillight"],
    },
    "city_bus": {
        "glb": "city_bus.glb",
        "blend": "city_bus.blend",
        "py": "build_city_bus.py",
        "preview": "previews/city_bus.png",
        "objects": ["Body", "Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR"],
        "wheels": {
            "Wheel_FL": (1.100, 0.500, 3.450),
            "Wheel_FR": (-1.100, 0.500, 3.450),
            "Wheel_RL": (1.100, 0.500, -2.950),
            "Wheel_RR": (-1.100, 0.500, -2.950),
        },
        "tris": (2000, 4500),
        "dims": (2.500, 10.510, 3.0325),
        "dim_tol": 0.05,
        "materials": ["Body", "Trim", "Chrome", "Glass", "Tire", "Headlight", "Taillight", "DestinationBoard"],
        "emissive": ["Headlight", "Taillight", "DestinationBoard"],
    },
    "delivery_scooter": {
        "glb": "delivery_scooter.glb",
        "blend": "delivery_scooter.blend",
        "py": "build_delivery_scooter.py",
        "preview": "previews/delivery_scooter.png",
        "objects": ["Body", "Wheel_F", "Wheel_R"],
        "wheels": {
            "Wheel_F": (0.0, 0.210, 0.660),
            "Wheel_R": (0.0, 0.210, -0.600),
        },
        "tris": (700, 1600),
        "dims": (0.690, 1.846, 1.231),
        "dim_tol": 0.03,
        "materials": ["Body", "Trim", "Chrome", "Glass", "Tire", "Seat", "CargoBox", "Headlight", "Taillight", "Indicator"],
        "emissive": ["Headlight", "Taillight", "Indicator"],
    },
    "sedan": {
        "glb": "sedan.glb",
        "blend": "sedan.blend",
        "py": "build_sedan.py",
        "preview": "previews/sedan.png",
        "objects": ["Body", "Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR"],
        "wheels": {
            "Wheel_FL": (0.785, 0.315, 1.320),
            "Wheel_FR": (-0.785, 0.315, 1.320),
            "Wheel_RL": (0.785, 0.315, -1.330),
            "Wheel_RR": (-0.785, 0.315, -1.330),
        },
        "tris": (1800, 3200),
        "dims": (1.792, 4.359, 1.480),
        "dim_tol": 0.03,
        "materials": ["Body", "Trim", "Chrome", "Glass", "Tire", "Headlight", "Taillight"],
        "emissive": ["Headlight", "Taillight"],
    },
}


class Checker:
    def __init__(self, name):
        self.name = name
        self.errors = []
        self.count = 0

    def check(self, cond, msg):
        self.count += 1
        if not cond:
            self.errors.append(msg)
            print(f"  FAIL: {msg}")
        return cond


def parse_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF" and version == 2 and length == len(data), "bad GLB header"
    offset = 12
    chunks = []
    while offset < length:
        clen, ctype = struct.unpack_from("<II", data, offset)
        chunks.append((ctype, data[offset + 8:offset + 8 + clen]))
        offset += 8 + clen
    doc = json.loads(chunks[0][1].decode("utf-8"))
    bin_len = len(chunks[1][1]) if len(chunks) > 1 else 0
    return doc, bin_len


def vec_close(a, b, tol=1e-3):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def verify_one(name, spec):
    c = Checker(name)
    print(f"\n=== verify {name} ===")
    glb_path = os.path.join(GLB_DIR, spec["glb"])
    blend_path = os.path.join(HERE, spec["blend"])
    py_path = os.path.join(HERE, spec["py"])
    preview_path = os.path.join(HERE, spec["preview"])

    # ---- companion files ------------------------------------------------------
    files = {"glb": glb_path, "blend": blend_path, "py": py_path, "preview": preview_path}
    for key in REQUIRED_FILES:
        c.check(os.path.isfile(files[key]) and os.path.getsize(files[key]) > 0, f"missing/empty {key}: {files[key]}")
    for key in REQUIRED_FILES:
        if os.path.isfile(files[key]):
            print(f"  file {key:7s} {os.path.getsize(files[key]):>8d} bytes  {os.path.relpath(files[key], ASSETS_DIR)}")
    if not os.path.isfile(glb_path):
        return c

    # ---- GLB container / JSON chunk ------------------------------------------
    doc, bin_len = parse_glb(glb_path)
    asset = doc.get("asset", {})
    print(f"  glb  generator={asset.get('generator')} version={asset.get('version')} bin={bin_len} bytes")
    c.check(asset.get("version") == "2.0", "glTF version is not 2.0")
    for key in ("images", "textures", "samplers", "animations", "skins", "cameras"):
        c.check(not doc.get(key), f"GLB unexpectedly contains '{key}'")
    c.check(not doc.get("extensionsRequired"), "GLB has extensionsRequired")
    c.check(not doc.get("extensionsUsed"), f"GLB has extensionsUsed: {doc.get('extensionsUsed')}")
    c.check(len(doc.get("scenes", [])) == 1, "expected exactly one glTF scene")

    nodes = doc.get("nodes", [])
    mesh_nodes = [n for n in nodes if "mesh" in n]
    node_names = sorted(n.get("name", "") for n in mesh_nodes)
    c.check(node_names == sorted(spec["objects"]), f"node names {node_names} != {sorted(spec['objects'])}")
    c.check(len(nodes) == len(mesh_nodes), "GLB has non-mesh nodes (expected only Body + wheels)")
    for n in mesh_nodes:
        nm = n.get("name")
        c.check("children" not in n, f"{nm} has children")
        rot = n.get("rotation", [0.0, 0.0, 0.0, 1.0])
        scl = n.get("scale", [1.0, 1.0, 1.0])
        c.check(vec_close(rot, [0.0, 0.0, 0.0, 1.0]), f"{nm} rotation not identity: {rot}")
        c.check(vec_close(scl, [1.0, 1.0, 1.0]), f"{nm} scale not unit: {scl}")
        tr = n.get("translation", [0.0, 0.0, 0.0])
        if nm == "Body":
            c.check(vec_close(tr, [0.0, 0.0, 0.0]), f"Body translation not origin: {tr}")
        elif nm in spec["wheels"]:
            c.check(vec_close(tr, spec["wheels"][nm], 2e-3), f"{nm} translation {tr} != expected {spec['wheels'][nm]}")
            print(f"  node {nm:9s} gltf translation ({tr[0]:.3f}, {tr[1]:.3f}, {tr[2]:.3f})")
        else:
            c.check(False, f"unexpected node {nm}")

    # ---- materials from JSON --------------------------------------------------
    mats_json = {m.get("name"): m for m in doc.get("materials", [])}
    print(f"  glb materials: {', '.join(mats_json)}")
    for mname in spec["materials"]:
        c.check(mname in mats_json, f"material '{mname}' missing from GLB")
    for mname in spec["emissive"]:
        em = mats_json.get(mname, {}).get("emissiveFactor", [0, 0, 0])
        c.check(max(em) > 0.0, f"material '{mname}' is not emissive")
    for mname, m in sorted(mats_json.items()):
        pbr = m.get("pbrMetallicRoughness", {})
        bc = pbr.get("baseColorFactor", [1, 1, 1, 1])
        em = m.get("emissiveFactor", [0, 0, 0])
        c.check("baseColorTexture" not in pbr and "normalTexture" not in m and "occlusionTexture" not in m,
                f"material '{mname}' references a texture")
        c.check(m.get("alphaMode", "OPAQUE") == "OPAQUE", f"material '{mname}' is not opaque")
        print(
            f"    {mname:17s} base=({bc[0]:.3f},{bc[1]:.3f},{bc[2]:.3f}) "
            f"metal={pbr.get('metallicFactor', 1.0):.2f} rough={pbr.get('roughnessFactor', 1.0):.2f} "
            f"emissive=({em[0]:.3f},{em[1]:.3f},{em[2]:.3f})"
        )

    # ---- primitives: triangles + vertex attributes ----------------------------
    accessors = doc.get("accessors", [])
    json_tris = 0
    prim_mats = {}
    for mesh in doc.get("meshes", []):
        for prim in mesh.get("primitives", []):
            c.check(prim.get("mode", 4) == 4, "primitive is not TRIANGLES")
            attrs = sorted(prim.get("attributes", {}))
            c.check(attrs == ["NORMAL", "POSITION"], f"unexpected attributes {attrs}")
            idx = prim.get("indices")
            tris = accessors[idx]["count"] // 3 if idx is not None else accessors[prim["attributes"]["POSITION"]]["count"] // 3
            json_tris += tris
            mname = doc["materials"][prim["material"]]["name"] if "material" in prim else "<none>"
            prim_mats[mname] = prim_mats.get(mname, 0) + tris
    print(f"  glb primitives: tris={json_tris} by material: " +
          ", ".join(f"{k} {v}" for k, v in sorted(prim_mats.items(), key=lambda kv: (-kv[1], kv[0]))))
    c.check(set(prim_mats) == set(spec["materials"]), f"primitive materials {sorted(prim_mats)} != expected {sorted(spec['materials'])}")
    lo_t, hi_t = spec["tris"]
    c.check(lo_t <= json_tris <= hi_t, f"GLB triangles {json_tris} outside target {lo_t}-{hi_t}")

    # ---- fresh re-import ------------------------------------------------------
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    objs = list(bpy.data.objects)
    types = sorted({o.type for o in objs})
    c.check(types == ["MESH"], f"imported object types {types} (expected MESH only)")
    names = sorted(o.name for o in objs)
    c.check(names == sorted(spec["objects"]), f"imported objects {names} != {sorted(spec['objects'])}")

    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    import_tris = 0
    for o in sorted(objs, key=lambda x: x.name):
        me = o.data
        me.calc_loop_triangles()
        tris = len(me.loop_triangles)
        import_tris += tris
        # Blender import space -> glTF space: (x, y, z)_gltf = (x, z, -y)_blender_world
        mw = o.matrix_world
        wl = mw.translation
        gl = (wl.x, wl.z, -wl.y)
        if o.name in spec["wheels"]:
            exp = spec["wheels"][o.name]
            c.check(vec_close(gl, exp, 2e-3), f"re-imported {o.name} pivot {tuple(round(v, 4) for v in gl)} != {exp}")
        elif o.name == "Body":
            c.check(vec_close(gl, (0.0, 0.0, 0.0)), f"re-imported Body pivot {tuple(gl)} != origin")
        for v in me.vertices:
            w = mw @ v.co
            g = Vector((w.x, w.z, -w.y))
            for i in range(3):
                lo[i] = min(lo[i], g[i])
                hi[i] = max(hi[i], g[i])
        by_mat = {}
        for p in me.polygons:
            mn = me.materials[p.material_index].name
            by_mat[mn] = by_mat.get(mn, 0) + (len(p.vertices) - 2)
        mtxt = ", ".join(f"{k} {v}" for k, v in sorted(by_mat.items(), key=lambda kv: (-kv[1], kv[0])))
        print(f"  reimport {o.name:9s} tris={tris:5d} pivot_gltf=({gl[0]:.3f}, {gl[1]:.3f}, {gl[2]:.3f}) mats=[{mtxt}]")
    c.check(import_tris == json_tris, f"re-imported tris {import_tris} != GLB primitives {json_tris}")
    dims = (hi.x - lo.x, hi.z - lo.z, hi.y - lo.y)  # (width X, length Z, height Y)
    print(f"  reimport bbox gltf x[{lo.x:.4f},{hi.x:.4f}] y[{lo.y:.4f},{hi.y:.4f}] z[{lo.z:.4f},{hi.z:.4f}]")
    print(f"  reimport dims width_x={dims[0]:.4f} length_z={dims[1]:.4f} height_y={dims[2]:.4f}")
    for i, axis in enumerate(("width X", "length Z", "height Y")):
        c.check(abs(dims[i] - spec["dims"][i]) <= spec["dim_tol"],
                f"dimension {axis} {dims[i]:.4f} != expected {spec['dims'][i]:.4f} +/- {spec['dim_tol']}")
    c.check(-1e-5 <= lo.y <= 5e-3, f"lowest point y={lo.y:.5f} is not on the ground plane")
    c.check(abs(lo.x + hi.x) <= 5e-3, f"vehicle not X-centred: x[{lo.x:.4f},{hi.x:.4f}]")

    if c.errors:
        print(f"  {name}: {len(c.errors)} of {c.count} checks FAILED")
    else:
        print(f"  {name}: all {c.count} checks passed")
    return c


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    targets = []
    for a in argv:
        targets.extend(SPECS.keys() if a == "all" else [a])
    if not targets:
        targets = list(SPECS.keys())
    failed = 0
    total_checks = 0
    for name in targets:
        if name not in SPECS:
            raise RuntimeError(f"unknown target '{name}' (choose from {', '.join(SPECS)} or all)")
        c = verify_one(name, SPECS[name])
        failed += len(c.errors)
        total_checks += c.count
    print(f"\n=== SUMMARY: {len(targets)} GLB(s), {total_checks} checks, {failed} failed ===")
    if failed:
        raise RuntimeError(f"verification failed with {failed} error(s)")
    print("VERIFY_OK")


if __name__ == "__main__":
    main()
