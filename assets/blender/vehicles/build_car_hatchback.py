#!/usr/bin/env python3
"""Procedurally build the generic ambient-traffic hatchback (GLB + .blend + preview PNG).

Run from the repo root:
    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background ^
        --factory-startup --python-exit-code 1 ^
        --python assets/blender/vehicles/build_car_hatchback.py

Authoring space (Blender, Z-up, metres):
    -Y = vehicle front, +Y = vehicle rear, +X = vehicle left, -X = right, +Z = up.
The glTF exporter (export_yup=True) maps Blender (x, y, z) -> glTF (x, z, -y),
so the exported GLB is +Y up, +Z front, metres, origin at ground centre between
the wheels. Wheel objects keep their location at the axle centre (their pivot);
every other transform is applied.

The paint uses the material name `Body` with a neutral mid-grey base colour so
it can be tinted or overridden in-engine. No manufacturer styling, badges or
text. This script is self-contained and regenerates the .blend, the .glb and
the preview from scratch. Pass `-- --skip-preview` for a geometry-only run.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.dirname(os.path.dirname(HERE))
BLEND_PATH = os.path.join(HERE, "car_hatchback.blend")
GLB_PATH = os.path.join(ASSETS_DIR, "exported", "vehicles", "car_hatchback.glb")
PREVIEW_PATH = os.path.join(HERE, "previews", "car_hatchback.png")

# Material palette: (name, base hex, metallic, roughness, emission hex or None)
PALETTE = [
    ("Body", "#A9AFB8", 0.20, 0.36, None),
    ("Trim", "#141414", 0.00, 0.60, None),
    ("Chrome", "#C4C8CC", 1.00, 0.22, None),
    ("Glass", "#0E161D", 0.10, 0.07, None),
    ("Tire", "#151515", 0.00, 0.92, None),
    ("Headlight", "#FFF2D2", 0.00, 0.25, "#FFD08A"),
    ("Taillight", "#E3221B", 0.00, 0.30, "#FF2A1A"),
]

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


def create_palette():
    for i, (name, hex_color, metallic, roughness, emission_hex) in enumerate(PALETTE):
        make_material(name, hex_color, metallic, roughness, emission_hex)
        MATI[name] = i


# ---------------------------------------------------------------------------
# bmesh part helpers. Every helper returns a closed, outward-facing bmesh in
# its final position; `add()` merges parts into one object bmesh and remaps or
# preserves material indices.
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
    """Beveled rectangular bar from p0 to p1. `width` runs along
    along x hint, `thick` along the remaining perpendicular."""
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
    """Chamfered 12-point cross-section (narrower at the bottom if wb < wt)."""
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
    origin. Circumferential edges inside smooth bands stay smooth while
    profile corners stay sharp (crisp low-poly tyres / domes)."""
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
    """Curved mudguard / wheel-arch band around the X axis at (cy, cz)."""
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
        # col 0 = inner radial face, col 2 = outer radial face
        apply_smooth(bm, [f for row in faces for j, f in enumerate(row) if j in (0, 2)])
    return bm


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


def headlight_parts(x, y_surf, z, r, segs=10):
    """Round lamp facing -Y (front). Lens front sits 0.022 in front of y_surf."""
    phase = math.pi / segs
    bezel_prof = [
        (r * 0.93, 0.030),
        (r + 0.030, 0.030),
        (r + 0.036, 0.004),
        (r + 0.028, -0.006),
        (r * 0.93, -0.006),
    ]
    bezel = lathe(bezel_prof, segs, axis="Y", closed_profile=True, phase=phase)
    lens_prof = [
        (0.0, -0.022),
        (r * 0.52, -0.020),
        (r * 0.86, -0.012),
        (r * 0.95, -0.002),
        (r * 0.95, 0.040),
        (0.0, 0.040),
    ]
    lens = lathe(lens_prof, segs, axis="Y", closed_profile=False,
                 smooth_bands=set(range(len(lens_prof) - 1)), phase=phase)
    for bm in (bezel, lens):
        bmesh.ops.translate(bm, vec=Vector((x, y_surf, z)), verts=bm.verts[:])
    return bezel, lens


# ---------------------------------------------------------------------------
# Vehicle build
# ---------------------------------------------------------------------------

def gh_ring(y, zb, z_belt, z_top, wb, w_edge, w_top, ct, ctx):
    """10-point greenhouse cross-section: bottom, lower side, sill, window
    band, roof chamfer, roof top (half) and mirrored back down."""
    half = [
        (0.0, zb),
        (wb, zb),
        (w_edge, z_belt),
        (w_top, z_top - ct),
        (w_top - ctx, z_top),
        (0.0, z_top),
    ]
    pts = list(half) + [(-x, z) for (x, z) in reversed(half[1:-1])]
    return [(x, y, z) for (x, z) in pts]


def build_vehicle(vehicle_col):
    body = bmesh.new()

    AXLE_F, AXLE_R = -1.250, 1.270          # wheelbase 2.52 m
    WHEEL_X, WHEEL_R, WHEEL_W = 0.775, 0.310, 0.200
    WHEEL_Z = WHEEL_R

    # ---- lower body shell (loft along Y: nose, hood, flanks, tail) ---------
    body_stations = [
        # y,      z0,    z1,    wb,    wt,    cb,    ct,    cxb,   cxt
        (-1.985, 0.360, 0.775, 0.600, 0.655, 0.050, 0.050, 0.070, 0.070),
        (-1.945, 0.295, 0.805, 0.735, 0.785, 0.050, 0.045, 0.080, 0.070),
        (-1.840, 0.255, 0.842, 0.790, 0.820, 0.040, 0.040, 0.080, 0.070),
        (-1.420, 0.235, 0.884, 0.815, 0.828, 0.040, 0.030, 0.080, 0.070),
        (-1.020, 0.225, 0.925, 0.822, 0.835, 0.040, 0.030, 0.080, 0.070),
        (-0.300, 0.225, 0.940, 0.825, 0.838, 0.040, 0.030, 0.080, 0.070),
        (0.560,  0.225, 0.945, 0.825, 0.838, 0.040, 0.030, 0.080, 0.070),
        (1.700,  0.240, 0.945, 0.822, 0.832, 0.040, 0.030, 0.080, 0.070),
        (1.930,  0.270, 0.932, 0.790, 0.805, 0.050, 0.045, 0.080, 0.070),
        (1.985,  0.365, 0.800, 0.615, 0.670, 0.050, 0.055, 0.070, 0.070),
    ]
    bm, faces, caps = loft([chamfer_ring(*s) for s in body_stations])
    # smooth hood / deck / tail top strip only; flanks stay crisp with a waist crease
    apply_smooth(bm, [f for row in faces for j, f in enumerate(row) if 4 <= j <= 7])
    add(body, bm, "Body")

    # ---- greenhouse (windshield, roof, side glass, hatch glass) ------------
    gh_stations = [
        # y,     zb,    z_belt, z_top, wb,    w_edge, w_top, ct,    ctx
        (-1.020, 0.885, 0.930, 0.958, 0.800, 0.775, 0.735, 0.018, 0.035),
        (-0.460, 0.885, 0.945, 1.470, 0.800, 0.778, 0.665, 0.050, 0.050),
        (0.900,  0.885, 0.955, 1.500, 0.800, 0.775, 0.660, 0.055, 0.055),
        (1.700,  0.885, 0.945, 1.015, 0.795, 0.770, 0.700, 0.035, 0.045),
    ]
    bm, faces, caps = loft([gh_ring(*s) for s in gh_stations])
    # cols: 0 bottom+X, 1 lower side+X, 2 window band+X, 3 roof chamfer+X,
    #       4 roof top+X, 5 roof top-X, 6 roof chamfer-X, 7 window band-X,
    #       8 lower side-X, 9 bottom-X
    for i, row in enumerate(faces):
        for j, f in enumerate(row):
            glass = 2 <= j <= 7 and (i in (0, 2) or j in (2, 7))
            f.material_index = MATI["Glass"] if glass else MATI["Body"]
    for c in caps:
        c.material_index = MATI["Body"]
    sset = {f for row in faces for j, f in enumerate(row) if 2 <= j <= 7}
    for f in bm.faces:
        f.smooth = f in sset
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and all(f in sset for f in e.link_faces)
    add(body, bm)  # keep per-face material indices

    # ---- body-coloured pillars overlaying the glass band -------------------
    for s in (1.0, -1.0):
        hint = Vector((s * 0.9728, 0.0, 0.2314))  # outward normal of side glass
        # A-pillar (windshield edge)
        add(body, bar((s * 0.750, -1.014, 0.948), (s * 0.664, -0.478, 1.428), 0.064, 0.036,
                      hint=hint), "Body")
        # B-pillar (door split)
        add(body, bar((s * 0.786, 0.220, 0.926), (s * 0.667, 0.220, 1.430), 0.064, 0.036,
                      hint=hint), "Body")
        # C-pillar (hatch frame)
        add(body, bar((s * 0.752, 1.702, 0.988), (s * 0.665, 0.905, 1.430), 0.078, 0.036,
                      hint=hint), "Body")

    # ---- wheel wells (dark upper arches, never below ground) + arch lips ---
    for axle_y in (AXLE_F, AXLE_R):
        for s in (1.0, -1.0):
            xa, xb = sorted((s * 0.826, s * 0.842))
            add(body, arch_band(axle_y, WHEEL_Z, xa, xb, 0.300, 0.372, -6, 186, 10), "Trim")
            xa, xb = sorted((s * 0.825, s * 0.862))
            add(body, arch_band(axle_y, WHEEL_Z, xa, xb, 0.352, 0.392, 6, 174, 8), "Body")

    # ---- front end: lamps, grille, intake, lip ------------------------------
    for s in (1.0, -1.0):
        bezel, lens = headlight_parts(s * 0.445, -1.978, 0.660, 0.088, segs=10)
        add(body, bezel, "Chrome")
        add(body, lens, "Headlight")
    add(body, box((0.0, -1.980, 0.655), (0.40, 0.030, 0.075), bevel=0.012), "Trim")
    add(body, capsule_x((0.0, -1.986, 0.655), 0.190, 0.011, segments=8), "Chrome")
    add(body, box((0.0, -1.976, 0.445), (0.86, 0.030, 0.085), bevel=0.014), "Trim")
    add(body, box((0.0, -1.955, 0.355), (1.16, 0.090, 0.050), bevel=0.018), "Trim")

    # ---- rear end: taillights, plate recess, valance ------------------------
    for s in (1.0, -1.0):
        add(body, box((s * 0.500, 1.979, 0.700), (0.190, 0.030, 0.220), bevel=0.014), "Trim")
        add(body, box((s * 0.500, 1.985, 0.700), (0.145, 0.030, 0.170), bevel=0.014), "Taillight")
    add(body, box((0.0, 1.983, 0.690), (0.34, 0.022, 0.11), bevel=0.008), "Trim")
    add(body, box((0.0, 1.975, 0.455), (0.95, 0.045, 0.090), bevel=0.018), "Trim")

    # ---- side details: rocker skirts, door handles, mirrors -----------------
    for s in (1.0, -1.0):
        add(body, box((s * 0.833, 0.010, 0.275), (0.030, 1.740, 0.100), bevel=0.012), "Trim")
        for hy in (-0.020, 0.640):
            add(body, box((s * 0.846, hy, 0.865), (0.024, 0.130, 0.032)), "Trim")
        # mirror stalk + housing + rearward-facing glass plate
        add(body, bar((s * 0.760, -0.885, 0.972), (s * 0.812, -0.892, 1.002), 0.030, 0.030,
                      hint=Vector((0, 0, 1))), "Trim")
        add(body, box((s * 0.834, -0.892, 1.012), (0.072, 0.078, 0.086), bevel=0.022), "Body")
        add(body, box((s * 0.834, -0.849, 1.012), (0.050, 0.012, 0.058)), "Trim")

    # ---- finalise static body object ---------------------------------------
    body_obj = bm_to_object(body, "Body", vehicle_col, location=(0.0, 0.0, 0.0))

    # ---- wheels (separate objects, origins at axle centres) ----------------
    wheel_objs = []
    specs = [
        ("Wheel_FL", (WHEEL_X, AXLE_F, WHEEL_Z), True),
        ("Wheel_FR", (-WHEEL_X, AXLE_F, WHEEL_Z), False),
        ("Wheel_RL", (WHEEL_X, AXLE_R, WHEEL_Z), True),
        ("Wheel_RR", (-WHEEL_X, AXLE_R, WHEEL_Z), False),
    ]
    for (name, loc, left) in specs:
        wb = wheel_bmesh(WHEEL_R, WHEEL_W, 0.195, 0.062, 12, outboard_left=left)
        wheel_objs.append(bm_to_object(wb, name, vehicle_col, location=loc))

    return [body_obj] + wheel_objs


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
# Preview scene, export, stats
# ---------------------------------------------------------------------------

def build_preview(scene, preview_col):
    world = bpy.data.worlds.new("PreviewWorld")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*srgb_hex("#9CB3CC"), 1.0)
    bg.inputs["Strength"].default_value = 0.85
    scene.world = world

    ground_mat = make_material("PreviewGround", "#B4B3AC", 0.0, 0.95)
    gbm = bmesh.new()
    s = 60.0
    vs = [gbm.verts.new(p) for p in ((-s, -s, 0.0), (s, -s, 0.0), (s, s, 0.0), (-s, s, 0.0))]
    gbm.faces.new(vs)
    gmesh = bpy.data.meshes.new("Preview_Ground")
    gbm.to_mesh(gmesh)
    gbm.free()
    gmesh.materials.append(ground_mat)
    ground = bpy.data.objects.new("Preview_Ground", gmesh)
    preview_col.objects.link(ground)

    def add_light(name, kind, loc, energy, color, target=(0, 0, 0.75), size=None, angle=None):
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

    add_light("Preview_Sun", "SUN", (4.0, -6.0, 8.0), 3.2, (1.0, 0.96, 0.90), angle=math.radians(3.0))
    add_light("Preview_Fill", "AREA", (-6.0, -5.0, 4.2), 520.0, (0.82, 0.89, 1.0), size=6.0)
    add_light("Preview_Rim", "AREA", (3.0, 6.0, 4.5), 420.0, (1.0, 0.86, 0.72), size=4.5)

    cd = bpy.data.cameras.new("Preview_Camera")
    cd.lens = 50.0
    cd.sensor_width = 36.0
    cam = bpy.data.objects.new("Preview_Camera", cd)
    cam.location = (4.05, -5.85, 2.55)
    target = Vector((0.0, -0.02, 0.70))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    preview_col.objects.link(cam)
    scene.camera = cam

    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 48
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


def report(objs):
    print("=== car_hatchback build report ===")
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
        used = sorted({p.material_index for p in me.polygons})
        mats = [me.materials[i].name for i in used]
        print(f"OBJ {o.name}: tris={tris} origin=({o.location.x:.3f},{o.location.y:.3f},{o.location.z:.3f}) mats={mats}")
    dims = hi - lo
    print(f"TOTAL tris={total}")
    print(f"BBOX min=({lo.x:.4f},{lo.y:.4f},{lo.z:.4f}) max=({hi.x:.4f},{hi.y:.4f},{hi.z:.4f})")
    print(f"DIMS blender x(width)={dims.x:.4f} y(length)={dims.y:.4f} z(height)={dims.z:.4f}")


def main():
    skip_preview = "--skip-preview" in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else False
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    veh_col = bpy.data.collections.new("Vehicle")
    scene.collection.children.link(veh_col)
    prev_col = bpy.data.collections.new("Preview")
    scene.collection.children.link(prev_col)

    create_palette()
    objs = build_vehicle(veh_col)

    # Transforms are already identity apart from intentional wheel pivots;
    # apply rotation/scale explicitly so nothing is left unapplied.
    bpy.context.view_layer.update()
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.update()

    os.makedirs(HERE, exist_ok=True)
    os.makedirs(os.path.dirname(GLB_PATH), exist_ok=True)
    export_glb(objs, GLB_PATH)
    print(f"EXPORTED {GLB_PATH} ({os.path.getsize(GLB_PATH)} bytes)")

    if not skip_preview:
        build_preview(scene, prev_col)
        os.makedirs(os.path.dirname(PREVIEW_PATH), exist_ok=True)
        scene.render.filepath = PREVIEW_PATH
        bpy.ops.render.render(write_still=True)
        print(f"RENDERED {PREVIEW_PATH} ({os.path.getsize(PREVIEW_PATH)} bytes)")
        scene.render.filepath = "//previews/car_hatchback.png"

    bpy.context.preferences.filepaths.save_version = 0  # no .blend1 backups on re-run
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, check_existing=False)
    print(f"SAVED {BLEND_PATH} ({os.path.getsize(BLEND_PATH)} bytes)")
    report(objs)
    print("BUILD_OK")


if __name__ == "__main__":
    main()
