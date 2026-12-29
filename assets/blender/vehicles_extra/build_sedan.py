#!/usr/bin/env python3
"""Procedurally build the original generic compact sedan (GLB + .blend + preview).

Run from the repo root:
    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background ^
        --factory-startup --python-exit-code 1 ^
        --python assets/blender/vehicles_extra/build_sedan.py

Authoring space (Blender, Z-up, metres): -Y front, +Y rear, +X vehicle left,
+Z up. The glTF exporter maps it to +Y up, +Z front, +X left, origin on the
ground between the wheels. Four wheels: Wheel_FL, Wheel_FR, Wheel_RL,
Wheel_RR. Neutral grey `Body` paint for in-engine tinting; no brand styling,
badges or text. Regenerates the .glb, .blend and preview from scratch; append
`-- --skip-preview` for a geometry-only run.
"""

import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402

import kit as K  # noqa: E402
from kit import (add, apply_smooth, arch_band, bar, box, bm_to_object,  # noqa: E402
                 capsule_x, chamfer_ring, loft, run_build, wheel_bmesh)

PALETTE = [
    ("Body", "#A9AFB8", 0.20, 0.36, None),       # neutral mid-grey paint (tintable)
    ("Trim", "#141414", 0.00, 0.60, None),
    ("Chrome", "#C4C8CC", 1.00, 0.22, None),
    ("Glass", "#0E161D", 0.10, 0.07, None),
    ("Tire", "#151515", 0.00, 0.92, None),
    ("Headlight", "#FFF2D2", 0.00, 0.25, "#FFD08A"),
    ("Taillight", "#E3221B", 0.00, 0.30, "#FF2A1A"),
]

AXLE_F, AXLE_R = -1.32, 1.33          # wheelbase 2.65 m
WHEEL_X, WHEEL_R, WHEEL_W = 0.785, 0.315, 0.200
WHEEL_Z = WHEEL_R

VZ = Vector((0, 0, 1))


def gh_ring(y, zb, z_belt, z_top, wb, w_edge, w_top, ct, ctx):
    """10-point greenhouse cross-section (same layout as the hatchback)."""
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

    # ---- lower three-box body shell (nose, hood, flanks, trunk, tail) ---------
    body_stations = [
        # y,      z0,    z1,    wb,    wt,    cb,    ct,    cxb,   cxt
        (-2.150, 0.360, 0.740, 0.620, 0.680, 0.050, 0.045, 0.075, 0.070),
        (-2.105, 0.290, 0.790, 0.760, 0.815, 0.050, 0.040, 0.080, 0.070),
        (-1.980, 0.250, 0.825, 0.820, 0.850, 0.040, 0.035, 0.080, 0.070),
        (-1.520, 0.235, 0.870, 0.850, 0.862, 0.040, 0.030, 0.080, 0.070),
        (-1.040, 0.230, 0.920, 0.860, 0.870, 0.040, 0.030, 0.080, 0.070),
        (-0.300, 0.230, 0.935, 0.862, 0.872, 0.040, 0.030, 0.080, 0.070),
        (0.620, 0.230, 0.940, 0.862, 0.872, 0.040, 0.030, 0.080, 0.070),
        (1.420, 0.245, 0.945, 0.862, 0.870, 0.040, 0.030, 0.080, 0.070),
        (1.980, 0.280, 0.930, 0.835, 0.845, 0.045, 0.040, 0.080, 0.070),
        (2.110, 0.340, 0.900, 0.780, 0.800, 0.050, 0.045, 0.075, 0.070),
        (2.150, 0.400, 0.800, 0.660, 0.700, 0.050, 0.050, 0.070, 0.065),
    ]
    bm, faces, caps = loft([chamfer_ring(*s) for s in body_stations])
    apply_smooth(bm, [f for row in faces for j, f in enumerate(row) if 4 <= j <= 7])
    add(body, bm, "Body")

    # ---- greenhouse: windshield, roof, side glass, rear glass ----------------
    gh_stations = [
        # y,     zb,    z_belt, z_top, wb,    w_edge, w_top, ct,    ctx
        (-1.030, 0.915, 0.930, 0.945, 0.835, 0.800, 0.760, 0.012, 0.030),
        (-0.520, 0.915, 0.955, 1.445, 0.835, 0.800, 0.690, 0.045, 0.050),
        (0.360, 0.915, 0.955, 1.480, 0.835, 0.800, 0.690, 0.050, 0.050),
        (1.000, 0.915, 0.940, 1.000, 0.830, 0.798, 0.740, 0.030, 0.040),
    ]
    bm, faces, caps = loft([gh_ring(*s) for s in gh_stations])
    for i, row in enumerate(faces):
        for j, f in enumerate(row):
            glass = (i == 0 and 2 <= j <= 7) or (i == 1 and j in (2, 7)) or (i == 2 and 3 <= j <= 6)
            f.material_index = K.MATI["Glass"] if glass else K.MATI["Body"]
    for c in caps:
        c.material_index = K.MATI["Body"]
    sset = {f for row in faces for j, f in enumerate(row) if 2 <= j <= 7}
    for f in bm.faces:
        f.smooth = f in sset
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and all(f in sset for f in e.link_faces)
    add(body, bm)

    # ---- body-coloured pillars overlaying the side glass ----------------------
    for s in (1.0, -1.0):
        hint = Vector((s * 0.971, 0.0, 0.239))  # outward normal of the side glass
        add(body, bar((s * 0.795, -1.025, 0.945), (s * 0.688, -0.525, 1.398), 0.060, 0.036, hint=hint), "Body")
        add(body, bar((s * 0.798, 0.140, 0.935), (s * 0.690, 0.140, 1.418), 0.070, 0.036, hint=hint), "Body")
        add(body, bar((s * 0.792, 0.995, 0.948), (s * 0.688, 0.372, 1.420), 0.085, 0.036, hint=hint), "Body")

    # ---- wheel wells (dark arches) + body arch lips ---------------------------
    for axle_y in (AXLE_F, AXLE_R):
        for s in (1.0, -1.0):
            xa, xb = sorted((s * 0.861, s * 0.877))
            add(body, arch_band(axle_y, WHEEL_Z, xa, xb, 0.305, 0.380, -6, 186, 9), "Trim")
            xa, xb = sorted((s * 0.860, s * 0.896))
            add(body, arch_band(axle_y, WHEEL_Z, xa, xb, 0.358, 0.398, 6, 174, 7), "Body")

    # ---- front end: lamps, grille, intake, lip --------------------------------
    for s in (1.0, -1.0):
        add(body, box((s * 0.48, -2.152, 0.700), (0.30, 0.035, 0.110), bevel=0.020), "Trim")
        add(body, box((s * 0.48, -2.162, 0.700), (0.24, 0.035, 0.070), bevel=0.015), "Headlight")
    add(body, box((0.0, -2.151, 0.665), (0.50, 0.030, 0.100), bevel=0.015), "Trim")
    add(body, capsule_x((0.0, -2.160, 0.665), 0.215, 0.011, segments=8), "Chrome")
    add(body, box((0.0, -2.145, 0.465), (0.86, 0.035, 0.085), bevel=0.015), "Trim")
    add(body, box((0.0, -2.115, 0.365), (1.04, 0.090, 0.050), bevel=0.020), "Trim")
    for s in (1.0, -1.0):
        add(body, bar((s * 0.52, -1.022, 0.958), (s * 0.12, -0.951, 1.022), 0.022, 0.020, hint=Vector((0, 1, 0))), "Trim")

    # ---- rear end: taillights, plate recess, valance --------------------------
    for s in (1.0, -1.0):
        add(body, box((s * 0.52, 2.152, 0.720), (0.30, 0.035, 0.120), bevel=0.020), "Trim")
        add(body, box((s * 0.52, 2.162, 0.720), (0.24, 0.035, 0.075), bevel=0.015), "Taillight")
    add(body, box((0.0, 2.152, 0.620), (0.36, 0.030, 0.130), bevel=0.010), "Trim")
    add(body, box((0.0, 2.115, 0.430), (1.06, 0.090, 0.070), bevel=0.020), "Trim")

    # ---- sides: rocker skirts, door handles, mirrors --------------------------
    for s in (1.0, -1.0):
        add(body, box((s * 0.868, 0.005, 0.275), (0.030, 1.800, 0.100), bevel=0.012), "Trim")
        for hy in (-0.020, 0.780):
            add(body, box((s * 0.878, hy, 0.875), (0.024, 0.130, 0.032)), "Trim")
        add(body, bar((s * 0.790, -1.012, 0.962), (s * 0.846, -1.020, 1.004), 0.032, 0.032, hint=VZ), "Trim")
        add(body, box((s * 0.866, -1.020, 1.008), (0.058, 0.080, 0.085), bevel=0.020), "Body")
        add(body, box((s * 0.866, -0.978, 1.008), (0.044, 0.012, 0.056)), "Trim")

    body_obj = bm_to_object(body, "Body", vehicle_col, location=(0.0, 0.0, 0.0))

    # ---- wheels (separate objects, origin at axle centre, spin about X) ------
    specs = [
        ("Wheel_FL", (WHEEL_X, AXLE_F, WHEEL_Z), True),
        ("Wheel_FR", (-WHEEL_X, AXLE_F, WHEEL_Z), False),
        ("Wheel_RL", (WHEEL_X, AXLE_R, WHEEL_Z), True),
        ("Wheel_RR", (-WHEEL_X, AXLE_R, WHEEL_Z), False),
    ]
    wheel_objs = [
        bm_to_object(wheel_bmesh(WHEEL_R, WHEEL_W, 0.195, 0.062, 12, outboard_left=left), wname, vehicle_col, location=loc)
        for (wname, loc, left) in specs
    ]
    return [body_obj] + wheel_objs


def main():
    run_build(
        name="sedan",
        palette=PALETTE,
        build_fn=build_vehicle,
        glb_filename="sedan.glb",
        blend_filename="sedan.blend",
        preview_filename="sedan.png",
        cam_loc=(4.15, -5.90, 2.35),
        cam_target=(0.0, 0.03, 0.72),
        lens=48.0,
    )


if __name__ == "__main__":
    main()
