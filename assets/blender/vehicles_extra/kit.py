#!/usr/bin/env python3
"""Shared low-poly vehicle kit for the vehicles_extra generators.

Same conventions as assets/blender/vehicles/build_car_hatchback.py:
authoring space is Blender Z-up metres with -Y = vehicle front, +Y = rear,
+X = vehicle left, +Z = up. The glTF exporter (export_yup=True) maps Blender
(x, y, z) -> glTF (x, z, -y), so the GLB is +Y up, +Z front, +X left.
Wheels are separate objects whose location is the axle centre (their spin
pivot about local X); every other transform is applied.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.dirname(os.path.dirname(HERE))
PREVIEW_DIR = os.path.join(HERE, "previews")
GLB_DIR = os.path.join(ASSETS_DIR, "exported", "vehicles_extra")

# Filled by create_palette(); mutated in place so importers keep a valid ref.
PALETTE = []
MATI = {}


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

def srgb_hex(hex_color):
    h = hex_color.lstrip("#")
    out = []
    for i in (0, 2, 4):
        v = int(h[i:i + 2], 16) / 255.0
        out.append(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def make_material(name, hex_color, metallic=0.0, roughness=0.5, emission_hex=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    col = srgb_hex(hex_color)
    bsdf.inputs["Base Color"].default_value = (*col, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission_hex is not None:
        bsdf.inputs["Emission Color"].default_value = (*srgb_hex(emission_hex), 1.0)
        bsdf.inputs["Emission Strength"].default_value = 1.0
    mat.diffuse_color = (*col, 1.0)
    mat.metallic = metallic
    mat.roughness = roughness
    return mat


def create_palette(palette):
    """palette: [(name, base hex, metallic, roughness, emission hex or None)]."""
    PALETTE[:] = palette
    MATI.clear()
    for i, (name, hex_color, metallic, roughness, emission_hex) in enumerate(palette):
        make_material(name, hex_color, metallic, roughness, emission_hex)
        MATI[name] = i


# ---------------------------------------------------------------------------
# bmesh part helpers. Every helper returns a closed, outward-facing bmesh in
# its final position; `add()` merges parts into one object bmesh.
# ---------------------------------------------------------------------------

def add(dst, src, mat=None):
    """Merge `src` bmesh into `dst`. `mat` is a material name (single-slot
    part) or None to keep the per-face indices already set on `src`."""
    idx = None if mat is None else MATI[mat]
    for f in src.faces:
        f.material_index = idx if idx is not None else f.material_index
    tmp = bpy.data.meshes.new("_merge_tmp")
    src.to_mesh(tmp)
    src.free()
    dst.from_mesh(tmp)
    bpy.data.meshes.remove(tmp)


def apply_smooth(bm, smooth_faces):
    sset = set(smooth_faces)
    for f in bm.faces:
        f.smooth = f in sset
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and all(f in sset for f in e.link_faces)


def _bevel(bm, width, segments=1):
    bmesh.ops.bevel(
        bm, geom=bm.edges[:], offset=width, offset_type="OFFSET",
        segments=segments, profile=0.5, affect="EDGES", clamp_overlap=True,
    )


def box(center, size, bevel=0.0, segments=1, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)), verts=bm.verts[:])
    if bevel > 0:
        _bevel(bm, bevel, segments)
    if rot is not None:
        bmesh.ops.transform(bm, matrix=rot.to_4x4(), verts=bm.verts[:])
    bmesh.ops.translate(bm, vec=Vector(center), verts=bm.verts[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def bar(p0, p1, width, thick, hint=Vector((0, 0, 1)), bevel=0.0):
    """Rectangular bar from p0 to p1. `width` runs along (along x hint),
    `thick` along the remaining perpendicular."""
    p0 = Vector(p0)
    p1 = Vector(p1)
    along = p1 - p0
    length = along.length
    along.normalize()
    side = along.cross(hint)
    if side.length < 1e-6:
        side = along.cross(Vector((0, 1, 0)))
    side.normalize()
    nrm = side.cross(along)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((width, length, thick, 1.0)), verts=bm.verts[:])
    if bevel > 0:
        _bevel(bm, bevel, 1)
    basis = Matrix((
        (side.x, along.x, nrm.x, 0.0),
        (side.y, along.y, nrm.y, 0.0),
        (side.z, along.z, nrm.z, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ))
    bmesh.ops.transform(bm, matrix=basis, verts=bm.verts[:])
    bmesh.ops.translate(bm, vec=(p0 + p1) * 0.5, verts=bm.verts[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def ring_from_half(y, half):
    """Mirror a half cross-section [(x, z), ...] (bottom centre -> top centre)
    into a closed loop at station y."""
    pts = list(half) + [(-x, z) for (x, z) in reversed(half[1:-1])]
    return [(x, y, z) for (x, z) in pts]


def chamfer_ring(y, z0, z1, wb, wt, cb=0.05, ct=0.05, cxb=0.06, cxt=0.06):
    """Chamfered 12-point cross-section at station y (narrower at the bottom
    when wb < wt). Face columns: 0 bottom+X, 1 lower chamfer+X, 2..3 side+X
    (split at mid height), 4 upper chamfer+X, 5..6 roof, 7 upper chamfer-X,
    8..9 side-X, 10 lower chamfer-X, 11 bottom."""
    zm = (z0 + z1) * 0.5
    wm = wb + (wt - wb) * 0.5
    half = [
        (0.0, z0),
        (wb - cxb, z0),
        (wb, z0 + cb),
        (wm, zm),
        (wt, z1 - ct),
        (wt - cxt, z1),
        (0.0, z1),
    ]
    return ring_from_half(y, half)


def rrect_ring_z(z, w, yf, yb, c):
    """Rounded-rectangle ring around the Z axis at height z: half-width w,
    front face at yf, rear face at yb, corner chamfer c (10 points)."""
    half = [
        (0.0, yf),
        (w - c, yf),
        (w, yf + c),
    ]
    pts = list(half) + [(w, yb - c), (w - c, yb), (0.0, yb)]
    pts = pts + [(-x, y) for (x, y) in reversed(pts[1:-1])]
    return [(x, y, z) for (x, y) in pts]


def loft(rings, cap_start=True, cap_end=True):
    """Bridge equal-length point rings. Returns (bm, faces[span][col], caps)."""
    bm = bmesh.new()
    vr = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rings[0])
    faces = []
    for i in range(len(rings) - 1):
        row = []
        for j in range(n):
            j2 = (j + 1) % n
            row.append(bm.faces.new((vr[i][j], vr[i][j2], vr[i + 1][j2], vr[i + 1][j])))
        faces.append(row)
    caps = []
    if cap_start:
        caps.append(bm.faces.new(list(reversed(vr[0]))))
    if cap_end:
        caps.append(bm.faces.new(vr[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm, faces, caps


def lathe(profile, segments, axis="X", closed_profile=True, smooth_bands=(), phase=0.0):
    """Revolve a (radius, along-axis) profile around an axis through the local
    origin. Circumferential edges inside smooth bands stay smooth."""
    bm = bmesh.new()
    n = len(profile)
    vring = []
    for (r, a) in profile:
        if abs(r) < 1e-7:
            if axis == "X":
                p = Vector((a, 0, 0))
            elif axis == "Y":
                p = Vector((0, a, 0))
            else:
                p = Vector((0, 0, a))
            v = bm.verts.new(p)
            vring.append([v] * segments)
        else:
            ring = []
            for j in range(segments):
                ang = phase + 2.0 * math.pi * j / segments
                c, s = r * math.cos(ang), r * math.sin(ang)
                if axis == "X":
                    p = Vector((a, c, s))
                elif axis == "Y":
                    p = Vector((c, a, s))
                else:
                    p = Vector((c, s, a))
                ring.append(bm.verts.new(p))
            vring.append(ring)
    bands = []
    nb = n if closed_profile else n - 1
    for k in range(nb):
        k2 = (k + 1) % n
        bfaces = []
        for j in range(segments):
            j2 = (j + 1) % segments
            uniq = []
            for v in (vring[k][j], vring[k][j2], vring[k2][j2], vring[k2][j]):
                if v not in uniq:
                    uniq.append(v)
            if len(uniq) < 3:
                continue
            bfaces.append(bm.faces.new(uniq))
        bands.append(bfaces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    smooth_bands = set(smooth_bands)
    if smooth_bands:
        circ_edges = set()
        for k in range(n):
            for j in range(segments):
                a, b = vring[k][j], vring[k][(j + 1) % segments]
                if a is not b:
                    circ_edges.add(frozenset((a, b)))
        sset = set(f for k in smooth_bands for f in bands[k])
        for f in sset:
            f.smooth = True
        for e in bm.edges:
            e.smooth = (
                len(e.link_faces) == 2
                and all(f in sset for f in e.link_faces)
                and frozenset(e.verts) in circ_edges
            )
    return bm


def capsule_x(center, half_len, radius, segments=10):
    r = radius
    hl = half_len
    prof = [
        (0.0, -hl),
        (r * 0.55, -hl + r * 0.18),
        (r * 0.92, -hl + r * 0.55),
        (r, -hl + r),
        (r, hl - r),
        (r * 0.92, hl - r * 0.55),
        (r * 0.55, hl - r * 0.18),
        (0.0, hl),
    ]
    bm = lathe(prof, segments, axis="X", closed_profile=False, smooth_bands=set(range(len(prof) - 1)))
    bmesh.ops.translate(bm, vec=Vector(center), verts=bm.verts[:])
    return bm


def arch_band(cy, cz, x0, x1, r_in, r_out, a0_deg, a1_deg, segs, smooth=True):
    """Curved mudguard / arch band around the X axis at (cy, cz). Angle 0 is
    +Y (rear), 90 is +Z (up)."""
    rings = []
    for i in range(segs + 1):
        a = math.radians(a0_deg + (a1_deg - a0_deg) * i / segs)
        ca, sa = math.cos(a), math.sin(a)
        rings.append([
            (x0, cy + r_in * ca, cz + r_in * sa),
            (x1, cy + r_in * ca, cz + r_in * sa),
            (x1, cy + r_out * ca, cz + r_out * sa),
            (x0, cy + r_out * ca, cz + r_out * sa),
        ])
    bm, faces, caps = loft(rings)
    if smooth:
        apply_smooth(bm, [f for row in faces for j, f in enumerate(row) if j in (0, 2)])
    return bm


def half_disc_x(cy, cz, x0, x1, r, segs=10):
    """Closed half-disc prism (semicircle above z = cz) spanning x0..x1 around
    the X axis. Used as the dark wheel-arch socket on bus flanks."""
    bm = bmesh.new()
    pts = [(cy + r, cz)]
    for i in range(1, segs):
        a = math.pi * i / segs
        pts.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    pts.append((cy - r, cz))
    left = [bm.verts.new((x0, y, z)) for (y, z) in pts]
    right = [bm.verts.new((x1, y, z)) for (y, z) in pts]
    n = len(pts)
    bm.faces.new(left[::-1])
    bm.faces.new(right)
    for i in range(n - 1):
        bm.faces.new((left[i], left[i + 1], right[i + 1], right[i]))
    bm.faces.new((left[-1], left[0], right[0], right[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def round_lamp(x, y_surf, z, r, segs=8):
    """Round lamp facing -Y. The bezel embeds 0.03 into the surface at y_surf;
    the lens front sits 0.020 in front of it. Returns (bezel, lens)."""
    phase = math.pi / segs
    bezel_prof = [
        (r * 0.95, 0.030),
        (r + 0.028, 0.030),
        (r + 0.032, 0.002),
        (r * 0.95, 0.002),
    ]
    bezel = lathe(bezel_prof, segs, axis="Y", closed_profile=True, phase=phase)
    lens_prof = [
        (0.0, -0.020),
        (r * 0.62, -0.015),
        (r * 0.92, -0.004),
        (r * 0.95, 0.035),
    ]
    lens = lathe(lens_prof, segs, axis="Y", closed_profile=False,
                 smooth_bands=set(range(len(lens_prof) - 1)), phase=phase)
    for bm in (bezel, lens):
        bmesh.ops.translate(bm, vec=Vector((x, y_surf, z)), verts=bm.verts[:])
    return bezel, lens


def wheel_bmesh(R, w, rim_r, hub_r, segments, outboard_left=True):
    """Tyre + dished rim built around the local X axis (axle). The finished
    object is placed at the axle centre so the engine can spin it about X."""
    bm = bmesh.new()
    hw = w * 0.5
    sh = min(0.28 * w, 0.04)
    rr = 0.075 * R
    tire_profile = [
        (rim_r, -hw),
        (R - rr, -hw),
        (R, -hw + sh),
        (R, hw - sh),
        (R - rr, hw),
        (rim_r, hw),
    ]
    tire = lathe(tire_profile, segments, axis="X", smooth_bands=set(range(len(tire_profile))))
    add(bm, tire, "Tire")

    xo = hw * 0.86 + 0.012   # hub cap face
    xd = hw * 0.56           # dish face
    xr = hw * 0.62           # rim lip
    rim_profile = [
        (0.0, xo),
        (hub_r, xo),
        (hub_r * 1.12, xd + 0.004),
        (rim_r * 0.88, xd),
        (rim_r + 0.004, xr),
        (rim_r + 0.004, -hw * 0.45),
        (0.0, -hw * 0.45),
    ]
    rim = lathe(rim_profile, segments, axis="X", closed_profile=False, smooth_bands={3})
    add(bm, rim, "Chrome")

    if not outboard_left:
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi, 3, "Z"), verts=bm.verts[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def bm_to_object(bm, name, collection, location=(0.0, 0.0, 0.0)):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for (mname, *_rest) in PALETTE:
        mesh.materials.append(bpy.data.materials[mname])
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Preview scene, export, stats, runner
# ---------------------------------------------------------------------------

def build_preview(scene, preview_col, cam_loc, cam_target, lens=50.0, light_scale=1.0):
    world = bpy.data.worlds.new("PreviewWorld")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*srgb_hex("#9CB3CC"), 1.0)
    bg.inputs["Strength"].default_value = 0.85
    scene.world = world

    ground_mat = make_material("PreviewGround", "#B4B3AC", 0.0, 0.95)
    gbm = bmesh.new()
    s = 80.0
    vs = [gbm.verts.new(p) for p in ((-s, -s, 0.0), (s, -s, 0.0), (s, s, 0.0), (-s, s, 0.0))]
    gbm.faces.new(vs)
    gmesh = bpy.data.meshes.new("Preview_Ground")
    gbm.to_mesh(gmesh)
    gbm.free()
    gmesh.materials.append(ground_mat)
    ground = bpy.data.objects.new("Preview_Ground", gmesh)
    preview_col.objects.link(ground)

    def add_light(name, kind, loc, energy, color, target, size=None, angle=None):
        ld = bpy.data.lights.new(name, kind)
        ld.energy = energy
        ld.color = color
        if size is not None and hasattr(ld, "size"):
            ld.size = size
        if angle is not None and hasattr(ld, "angle"):
            ld.angle = angle
        ob = bpy.data.objects.new(name, ld)
        ob.location = loc
        d = Vector(target) - Vector(loc)
        ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        preview_col.objects.link(ob)
        return ob

    tgt = (0.0, 0.0, 0.75)
    add_light("Preview_Sun", "SUN", (4.0, -6.0, 8.0), 3.2, (1.0, 0.96, 0.90), tgt, angle=math.radians(3.0))
    add_light("Preview_Fill", "AREA", (-6.0, -5.0, 4.2), 520.0 * light_scale, (0.82, 0.89, 1.0), tgt, size=6.0 * max(1.0, light_scale ** 0.5))
    add_light("Preview_Rim", "AREA", (3.0, 6.0, 4.5), 420.0 * light_scale, (1.0, 0.86, 0.72), tgt, size=4.5 * max(1.0, light_scale ** 0.5))

    cd = bpy.data.cameras.new("Preview_Camera")
    cd.lens = lens
    cd.sensor_width = 36.0
    cd.clip_end = 400.0
    cam = bpy.data.objects.new("Preview_Camera", cd)
    cam.location = cam_loc
    cam.rotation_euler = (Vector(cam_target) - Vector(cam_loc)).to_track_quat("-Z", "Y").to_euler()
    preview_col.objects.link(cam)
    scene.camera = cam

    scene.render.engine = "BLENDER_EEVEE"
    try:
        scene.eevee.taa_render_samples = 48
    except AttributeError:
        pass
    scene.render.resolution_x = 960
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0


def export_glb(objs, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        export_apply=True,
        export_yup=True,
        use_selection=True,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_skins=False,
        export_morph=False,
        export_materials="EXPORT",
        export_normals=True,
        export_texcoords=False,
        export_tangents=False,
        export_vertex_color="NONE",
        export_extras=False,
        export_image_format="NONE",
        check_existing=False,
    )


def report(objs, name):
    print(f"=== {name} build report ===")
    total = 0
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        me = o.data
        me.calc_loop_triangles()
        tris = len(me.loop_triangles)
        total += tris
        mw = o.matrix_world
        for v in me.vertices:
            w = mw @ v.co
            for i in range(3):
                lo[i] = min(lo[i], w[i])
                hi[i] = max(hi[i], w[i])
        by_mat = {}
        for p in me.polygons:
            mname = me.materials[p.material_index].name
            by_mat[mname] = by_mat.get(mname, 0) + (len(p.vertices) - 2)
        mattxt = ", ".join(f"{k} {v}" for k, v in sorted(by_mat.items(), key=lambda kv: (-kv[1], kv[0])))
        print(
            f"OBJ {o.name}: tris={tris} origin_blender=({o.location.x:.3f},{o.location.y:.3f},{o.location.z:.3f}) "
            f"gltf=({o.location.x:.3f},{o.location.z:.3f},{-o.location.y:.3f}) mats=[{mattxt}]"
        )
    dims = hi - lo
    print(f"TOTAL tris={total}")
    print(f"BBOX blender min=({lo.x:.4f},{lo.y:.4f},{lo.z:.4f}) max=({hi.x:.4f},{hi.y:.4f},{hi.z:.4f})")
    print(f"DIMS gltf width_x={dims.x:.4f} length_z={dims.y:.4f} height_y={dims.z:.4f}")
    if lo.z < -1e-5:
        raise RuntimeError(f"geometry below ground: min z = {lo.z:.5f}")


def run_build(name, palette, build_fn, glb_filename, blend_filename, preview_filename,
              cam_loc, cam_target, lens=50.0, light_scale=1.0):
    skip_preview = "--skip-preview" in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else False
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    veh_col = bpy.data.collections.new("Vehicle")
    scene.collection.children.link(veh_col)
    prev_col = bpy.data.collections.new("Preview")
    scene.collection.children.link(prev_col)

    create_palette(palette)
    objs = build_fn(veh_col)

    # Rotation/scale are applied on every object; wheel location is kept at the
    # axle centre because it is the spin pivot.
    bpy.context.view_layer.update()
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.update()

    glb_path = os.path.join(GLB_DIR, glb_filename)
    blend_path = os.path.join(HERE, blend_filename)
    preview_path = os.path.join(PREVIEW_DIR, preview_filename)
    os.makedirs(GLB_DIR, exist_ok=True)
    export_glb(objs, glb_path)
    print(f"EXPORTED {glb_path} ({os.path.getsize(glb_path)} bytes)")

    if not skip_preview:
        build_preview(scene, prev_col, cam_loc, cam_target, lens, light_scale)
        os.makedirs(PREVIEW_DIR, exist_ok=True)
        scene.render.filepath = preview_path
        bpy.ops.render.render(write_still=True)
        print(f"RENDERED {preview_path} ({os.path.getsize(preview_path)} bytes)")
        scene.render.filepath = f"//previews/{preview_filename}"

    bpy.context.preferences.filepaths.save_version = 0  # no .blend1 backups on re-run
    bpy.ops.wm.save_as_mainfile(filepath=blend_path, check_existing=False)
    print(f"SAVED {blend_path} ({os.path.getsize(blend_path)} bytes)")
    report(objs, name)
    print("BUILD_OK")
