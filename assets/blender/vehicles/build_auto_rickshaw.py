#!/usr/bin/env python3
"""Procedurally build the player auto-rickshaw (GLB + .blend + preview PNG).

Run from the repo root:
    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background ^
        --factory-startup --python-exit-code 1 ^
        --python assets/blender/vehicles/build_auto_rickshaw.py

Authoring space (Blender, Z-up, metres):
    -Y = vehicle front, +Y = vehicle rear, +X = vehicle left, -X = right, +Z = up.
The glTF exporter (export_yup=True) maps Blender (x, y, z) -> glTF (x, z, -y),
so the exported GLB is +Y up, +Z front, metres, origin at ground centre between
the wheels. Wheel objects keep their location at the axle centre (their pivot);
every other transform is applied.

This script is self-contained and regenerates the .blend, the .glb and the
preview from scratch. Pass `-- --skip-preview` for a fast geometry-only run.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.dirname(os.path.dirname(HERE))
BLEND_PATH = os.path.join(HERE, "auto_rickshaw.blend")
GLB_PATH = os.path.join(ASSETS_DIR, "exported", "vehicles", "auto_rickshaw.glb")
PREVIEW_PATH = os.path.join(HERE, "previews", "auto_rickshaw.png")

# Material palette: (name, base hex, metallic, roughness, emission hex or None)
PALETTE = [
    ("BodyGreen", "#1E7A3C", 0.15, 0.36, None),
    ("CanopyYellow", "#F2B705", 0.10, 0.40, None),
    ("Trim", "#151515", 0.00, 0.62, None),
    ("Chrome", "#CBCFD3", 1.00, 0.22, None),
    ("Glass", "#0F1B24", 0.10, 0.08, None),
    ("Tire", "#161616", 0.00, 0.92, None),
    ("Seat", "#5E2C25", 0.00, 0.58, None),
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
    into a closed 12-point loop at station y."""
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


def tube(p0, p1, radius, segments=8):
    p0 = Vector(p0)
    p1 = Vector(p1)
    d = p1 - p0
    length = d.length
    prof = [(0.0, 0.0), (radius, 0.0), (radius, length), (0.0, length)]
    bm = lathe(prof, segments, axis="Z", closed_profile=False, smooth_bands={1})
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    bmesh.ops.transform(bm, matrix=q.to_matrix().to_4x4(), verts=bm.verts[:])
    bmesh.ops.translate(bm, vec=p0, verts=bm.verts[:])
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


def rounded_rect_ring(cx, cy, hx, hy, r, z, n_corner=3):
    pts = []
    corners = [
        (cx + hx - r, cy + hy - r, 0.0),
        (cx - hx + r, cy + hy - r, 0.5 * math.pi),
        (cx - hx + r, cy - hy + r, math.pi),
        (cx + hx - r, cy - hy + r, 1.5 * math.pi),
    ]
    for ox, oy, a0 in corners:
        for i in range(n_corner):
            a = a0 + (0.5 * math.pi) * i / (n_corner - 1)
            pts.append((ox + r * math.cos(a), oy + r * math.sin(a), z))
    return pts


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


def headlight_parts(x, y_surf, z, r, segs=12):
    """Round lamp facing -Y (front). Lens front sits 0.022 in front of y_surf."""
    phase = math.pi / segs
    bezel_prof = [
        (r * 0.93, 0.030),
        (r + 0.030, 0.030),
        (r + 0.034, 0.006),
        (r + 0.026, -0.006),
        (r * 0.93, -0.006),
    ]
    bezel = lathe(bezel_prof, segs, axis="Y", closed_profile=True, phase=phase)
    lens_prof = [
        (0.0, -0.022),
        (r * 0.50, -0.020),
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


def quad_slab(bot_c, top_c, half_w_bot, half_w_top, thick, normal):
    """Tapered flat slab (windshield glass) between two centre points."""
    bot_c = Vector(bot_c)
    top_c = Vector(top_c)
    n = Vector(normal).normalized()
    along = (top_c - bot_c).normalized()
    side = along.cross(n).normalized()
    rings = []
    for c, hw, sgn in ((bot_c, half_w_bot, -1.0), (top_c, half_w_top, 1.0)):
        off = n * (thick * 0.5)
        rings.append([
            tuple(c - side * hw - off),
            tuple(c + side * hw - off),
            tuple(c + side * hw + off),
            tuple(c - side * hw + off),
        ])
    bm, faces, caps = loft(rings)
    return bm


# ---------------------------------------------------------------------------
# Vehicle build
# ---------------------------------------------------------------------------

def build_vehicle(vehicle_col):
    body = bmesh.new()

    # Key dimensions (metres, Blender space: front = -Y, left = +X).
    FRONT_FACE = -1.328          # nose front face; headlight lens reaches -1.350
    REAR_FACE = 1.2925           # rear green panel face; bumper reaches +1.350

    # ---- nose cowl (green) -------------------------------------------------
    nose = [chamfer_ring(y, z0, z1, wb, wt, cb, ct, cxb, cxt) for (y, z0, z1, wb, wt, cb, ct, cxb, cxt) in [
        (FRONT_FACE, 0.640, 0.930, 0.170, 0.250, 0.060, 0.070, 0.050, 0.060),
        (-1.230,     0.570, 0.995, 0.250, 0.350, 0.060, 0.070, 0.070, 0.070),
        (-0.970,     0.550, 1.010, 0.260, 0.400, 0.050, 0.060, 0.070, 0.070),
        (-0.780,     0.560, 1.010, 0.230, 0.410, 0.050, 0.050, 0.070, 0.070),
    ]]
    bm, _, _ = loft(nose)
    add(body, bm, "BodyGreen")

    # ---- front mudguard over the single front wheel ------------------------
    add(body, arch_band(-0.93, 0.245, -0.075, 0.075, 0.270, 0.315, 10, 170, 10), "BodyGreen")

    # ---- main tub (floor + passenger body, green) --------------------------
    tub = [chamfer_ring(y, z0, z1, wb, wt, cb, ct, cxb, cxt) for (y, z0, z1, wb, wt, cb, ct, cxb, cxt) in [
        (-0.760, 0.360, 0.610, 0.380, 0.400, 0.050, 0.050, 0.070, 0.060),
        (-0.300, 0.300, 0.620, 0.470, 0.480, 0.050, 0.040, 0.080, 0.070),
        (0.100,  0.250, 0.635, 0.505, 0.515, 0.050, 0.040, 0.090, 0.080),
        (0.700,  0.250, 0.640, 0.505, 0.515, 0.050, 0.040, 0.090, 0.080),
        (1.180,  0.270, 0.640, 0.505, 0.510, 0.050, 0.040, 0.090, 0.080),
        (1.295,  0.350, 0.625, 0.440, 0.460, 0.060, 0.050, 0.080, 0.070),
    ]]
    bm, _, _ = loft(tub)
    add(body, bm, "BodyGreen")

    # ---- rear wheel arches (green, cover the top of each rear wheel) -------
    for s in (1.0, -1.0):
        xa, xb = sorted((s * 0.490, s * 0.650))
        add(body, arch_band(0.70, 0.265, xa, xb, 0.287, 0.362, 8, 172, 12), "BodyGreen")

    # ---- rear body panels --------------------------------------------------
    # green lower back panel
    add(body, box((0.0, 1.255, 0.850), (0.97, 0.075, 0.56), bevel=0.035), "BodyGreen")
    # yellow canopy back panel
    add(body, box((0.0, 1.255, 1.355), (1.02, 0.085, 0.50), bevel=0.040), "CanopyYellow")
    # rear window: black frame + dark glass
    add(body, box((0.0, 1.295, 1.370), (0.72, 0.040, 0.38), bevel=0.014), "Trim")
    add(body, box((0.0, 1.303, 1.370), (0.62, 0.040, 0.28), bevel=0.012), "Glass")

    # ---- roof: yellow dome + black rim slab --------------------------------
    def dome_ring(y, w, z0, z1):
        t = z1 - z0
        half = [
            (0.0, z0),
            (w - 0.045, z0),
            (w, z0 + 0.35 * t),
            (w * 0.965, z1 - 0.30 * t),
            (w * 0.86, z1 - 0.08 * t),
            (w * 0.58, z1),
            (0.0, z1),
        ]
        return ring_from_half(y, half)

    roof = [dome_ring(y, w, z0, z1) for (y, w, z0, z1) in [
        (-0.560, 0.550, 1.605, 1.675),
        (-0.460, 0.615, 1.590, 1.705),
        (-0.100, 0.625, 1.585, 1.745),
        (0.550,  0.625, 1.585, 1.750),
        (1.200,  0.620, 1.590, 1.735),
        (1.300,  0.615, 1.595, 1.700),
        (1.330,  0.550, 1.610, 1.672),
    ]]
    bm, faces, caps = loft(roof)
    apply_smooth(bm, [f for row in faces for j, f in enumerate(row) if 2 <= j <= 9])
    add(body, bm, "CanopyYellow")

    rim_lo, rim_hi = 1.548, 1.640
    rim_inset = 0.022
    rim_rings = []
    for z, inset in ((rim_lo, rim_inset), (rim_lo + 0.024, 0.0), (rim_hi - 0.024, 0.0), (rim_hi, rim_inset)):
        ri = 0.13 - inset
        rim_rings.append(rounded_rect_ring(0.0, 0.3725, 0.640 - inset, 0.9725 - inset, ri, z))
    bm, faces, caps = loft(rim_rings)
    apply_smooth(bm, [f for row in faces for f in row])
    add(body, bm, "Trim")

    # ---- B-pillars supporting the roof (black, lean slightly outward) ------
    for s in (1.0, -1.0):
        add(body, bar((s * 0.505, -0.06, 0.615), (s * 0.612, -0.06, 1.585), 0.058, 0.052,
                      hint=Vector((0, 1, 0)), bevel=0.010), "Trim")

    # ---- windshield: black frame + dark glass ------------------------------
    ws_bot = Vector((0.0, -0.800, 1.000))
    ws_top = Vector((0.0, -0.585, 1.575))
    ws_n = Vector((0.0, -0.936, 0.350)).normalized()
    ws_side = Vector((1.0, 0.0, 0.0))
    # frame bars
    add(body, bar((-0.42, -0.800, 1.000), (0.42, -0.800, 1.000), 0.055, 0.060,
                  hint=ws_n, bevel=0.012), "Trim")
    add(body, bar((-0.49, -0.585, 1.575), (0.49, -0.585, 1.575), 0.065, 0.060,
                  hint=ws_n, bevel=0.012), "Trim")
    for s in (1.0, -1.0):
        add(body, bar((s * 0.405, -0.790, 1.010), (s * 0.475, -0.590, 1.565), 0.055, 0.060,
                      hint=ws_n, bevel=0.012), "Trim")
    add(body, quad_slab((0.0, -0.792, 1.012), (0.0, -0.593, 1.565), 0.400, 0.462, 0.022, ws_n), "Glass")

    # ---- steering: column, handlebar, grips, instrument pod -----------------
    add(body, tube((0.0, -0.838, 0.980), (0.0, -0.705, 1.064), 0.026, segments=10), "Chrome")
    add(body, capsule_x((0.0, -0.695, 1.080), 0.290, 0.0155, segments=8), "Chrome")
    for s in (1.0, -1.0):
        add(body, capsule_x((s * 0.250, -0.695, 1.080), 0.062, 0.021, segments=8), "Trim")
    add(body, box((0.0, -0.722, 1.070), (0.17, 0.085, 0.075), bevel=0.020), "Trim")

    # ---- floor mat, driver saddle, rear bench ------------------------------
    add(body, box((0.0, -0.330, 0.624), (0.74, 0.72, 0.036), bevel=0.010), "Trim")
    add(body, box((0.0, -0.235, 0.692), (0.44, 0.40, 0.125), bevel=0.038, segments=2), "Seat")
    add(body, box((0.0, 0.470, 0.716), (0.90, 0.52, 0.172), bevel=0.045, segments=2), "Seat")
    add(body, box((0.0, 0.795, 1.030), (0.90, 0.14, 0.48), bevel=0.045, segments=2,
                  rot=Matrix.Rotation(math.radians(-14.0), 3, "X")), "Seat")

    # ---- lamps -------------------------------------------------------------
    bezel, lens = headlight_parts(0.0, FRONT_FACE, 0.765, 0.100, segs=12)
    add(body, bezel, "Chrome")
    add(body, lens, "Headlight")
    # slim chrome nose strip under the headlight
    add(body, capsule_x((0.0, -1.338, 0.672), 0.125, 0.012, segments=8), "Chrome")

    for s in (1.0, -1.0):
        add(body, box((s * 0.330, 1.290, 0.800), (0.175, 0.035, 0.140), bevel=0.014), "Trim")
        add(body, box((s * 0.330, 1.299, 0.800), (0.130, 0.035, 0.096), bevel=0.014), "Taillight")

    # rear plate recess + chrome bumper bar + exhaust
    add(body, box((0.0, 1.292, 0.690), (0.30, 0.022, 0.10), bevel=0.008), "Trim")
    add(body, capsule_x((0.0, 1.328, 0.435), 0.445, 0.022, segments=10), "Chrome")
    for s in (1.0, -1.0):
        add(body, box((s * 0.300, 1.290, 0.435), (0.050, 0.080, 0.050), bevel=0.012), "Trim")
    add(body, tube((-0.330, 1.020, 0.295), (-0.330, 1.170, 0.295), 0.023, segments=10), "Chrome")

    # ---- finalise static body object ---------------------------------------
    body_obj = bm_to_object(body, "Body", vehicle_col, location=(0.0, 0.0, 0.0))

    # ---- wheels (separate objects, origins at axle centres) ----------------
    wheel_objs = []
    specs = [
        ("Wheel_FL", (0.000, -0.930, 0.245), 0.245, 0.110, 0.148, 0.052, 16, True),
        ("Wheel_RL", (0.565, 0.700, 0.265), 0.265, 0.150, 0.158, 0.056, 16, True),
        ("Wheel_RR", (-0.565, 0.700, 0.265), 0.265, 0.150, 0.158, 0.056, 16, False),
    ]
    for (name, loc, R, w, rim_r, hub_r, segs, left) in specs:
        wb = wheel_bmesh(R, w, rim_r, hub_r, segs, outboard_left=left)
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
    s = 40.0
    vs = [gbm.verts.new(p) for p in ((-s, -s, 0.0), (s, -s, 0.0), (s, s, 0.0), (-s, s, 0.0))]
    gbm.faces.new(vs)
    gmesh = bpy.data.meshes.new("Preview_Ground")
    gbm.to_mesh(gmesh)
    gbm.free()
    gmesh.materials.append(ground_mat)
    ground = bpy.data.objects.new("Preview_Ground", gmesh)
    preview_col.objects.link(ground)

    def add_light(name, kind, loc, energy, color, target=(0, 0, 0.85), size=None, angle=None):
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

    # key light from front-left-top, matching the camera side
    add_light("Preview_Sun", "SUN", (3.5, -5.0, 7.0), 3.2, (1.0, 0.96, 0.90), angle=math.radians(3.0))
    # soft fill from the camera-right side
    add_light("Preview_Fill", "AREA", (-4.5, -4.0, 3.6), 320.0, (0.82, 0.89, 1.0), size=5.0)
    # warm rim from behind-left
    add_light("Preview_Rim", "AREA", (2.2, 4.8, 3.8), 260.0, (1.0, 0.86, 0.72), size=3.5)

    cd = bpy.data.cameras.new("Preview_Camera")
    cd.lens = 50.0
    cd.sensor_width = 36.0
    cam = bpy.data.objects.new("Preview_Camera", cd)
    cam.location = (3.05, -4.35, 2.40)
    target = Vector((0.0, 0.02, 0.84))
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
    print("=== auto_rickshaw build report ===")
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
        scene.render.filepath = "//previews/auto_rickshaw.png"

    bpy.context.preferences.filepaths.save_version = 0  # no .blend1 backups on re-run
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, check_existing=False)
    print(f"SAVED {BLEND_PATH} ({os.path.getsize(BLEND_PATH)} bytes)")
    report(objs)
    print("BUILD_OK")


if __name__ == "__main__":
    main()
