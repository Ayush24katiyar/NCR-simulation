#!/usr/bin/env python3
"""Procedurally build the original low-poly electric rickshaw (e-rickshaw).

Run from the repo root:
    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background ^
        --factory-startup --python-exit-code 1 ^
        --python assets/blender/vehicles_extra/build_e_rickshaw.py

Authoring space (Blender, Z-up, metres): -Y front, +Y rear, +X vehicle left,
+Z up. The glTF exporter maps it to +Y up, +Z front, +X left, origin on the
ground between the wheels. Three wheels: Wheel_FL (single, centred at X=0),
Wheel_RL and Wheel_RR. Regenerates the .glb, .blend and preview from scratch;
append `-- --skip-preview` for a geometry-only run.
"""

import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

from kit import (add, apply_smooth, arch_band, bar, box, bm_to_object,  # noqa: E402
                 chamfer_ring, loft, round_lamp, run_build, wheel_bmesh)

PALETTE = [
    ("Body", "#E3A81C", 0.10, 0.40, None),        # lower body paint (tintable yellow)
    ("Canopy", "#1F8F52", 0.05, 0.50, None),      # roof + canopy posts (tintable green)
    ("Trim", "#161616", 0.00, 0.62, None),        # black frame, bumpers, mat
    ("Chrome", "#C8CCD0", 1.00, 0.24, None),      # fork, handlebar, bezel, grab rails
    ("Glass", "#101E28", 0.10, 0.08, None),       # opaque dark windshield
    ("Tire", "#151515", 0.00, 0.92, None),
    ("Seat", "#5E2C25", 0.00, 0.58, None),        # saddle + rear bench
    ("Headlight", "#FFF2D2", 0.00, 0.25, "#FFD08A"),
    ("Taillight", "#E3221B", 0.00, 0.30, "#FF2A1A"),
]

# Axle layout (Blender Y, Z; X is the wheel centre offset)
AXLE_F = (0.0, -0.93, 0.235)
AXLE_R = (0.51, 0.72, 0.26)
FRONT_R, FRONT_W = 0.235, 0.105
REAR_R, REAR_W = 0.26, 0.11


def build_vehicle(vehicle_col):
    body = bmesh.new()
    VY = Vector((0, 1, 0))  # hint: bar width runs along X, thickness in the YZ plane

    # ---- nose cowl (front apron with single headlight) ----------------------
    cowl_stations = [
        # y,      z0,    z1,    wb,    wt,    cb,    ct,    cxb,   cxt
        (-1.220, 0.520, 0.800, 0.270, 0.300, 0.045, 0.050, 0.060, 0.060),
        (-1.160, 0.480, 0.950, 0.350, 0.365, 0.050, 0.050, 0.070, 0.065),
        (-1.020, 0.460, 1.020, 0.410, 0.420, 0.050, 0.050, 0.075, 0.070),
        (-0.800, 0.440, 1.000, 0.455, 0.460, 0.050, 0.050, 0.075, 0.070),
        (-0.620, 0.420, 0.980, 0.470, 0.470, 0.050, 0.050, 0.070, 0.070),
    ]
    bm, faces, caps = loft([chamfer_ring(*s) for s in cowl_stations])
    add(body, bm, "Body")

    # ---- passenger tub / lower body -----------------------------------------
    tub_stations = [
        (-0.620, 0.300, 0.975, 0.470, 0.468, 0.050, 0.050, 0.070, 0.070),
        (-0.420, 0.280, 0.870, 0.505, 0.500, 0.045, 0.045, 0.070, 0.070),
        (0.300, 0.280, 0.860, 0.520, 0.510, 0.045, 0.050, 0.070, 0.070),
        (1.000, 0.290, 0.860, 0.520, 0.510, 0.050, 0.050, 0.070, 0.070),
        (1.240, 0.350, 0.830, 0.475, 0.465, 0.055, 0.060, 0.070, 0.070),
    ]
    bm, faces, caps = loft([chamfer_ring(*s) for s in tub_stations])
    apply_smooth(bm, [f for row in faces for j, f in enumerate(row) if j in (5, 6)])
    add(body, bm, "Body")

    # ---- canopy roof (green dome) + black rim slab ---------------------------
    canopy_stations = [
        # y,     z0,    z1,    wb,    wt,    cb,    ct,    cxb,   cxt
        (-0.580, 1.600, 1.660, 0.500, 0.400, 0.030, 0.035, 0.070, 0.060),
        (-0.450, 1.590, 1.735, 0.565, 0.460, 0.040, 0.045, 0.080, 0.070),
        (0.350, 1.590, 1.750, 0.565, 0.470, 0.040, 0.050, 0.080, 0.075),
        (1.140, 1.590, 1.740, 0.565, 0.460, 0.040, 0.045, 0.080, 0.070),
        (1.270, 1.600, 1.665, 0.520, 0.420, 0.030, 0.035, 0.070, 0.060),
    ]
    bm, faces, caps = loft([chamfer_ring(*s) for s in canopy_stations])
    apply_smooth(bm, [f for row in faces for j, f in enumerate(row) if j in (4, 5, 6, 7)])
    add(body, bm, "Canopy")
    add(body, box((0.0, 0.355, 1.585), (1.10, 1.80, 0.05), bevel=0.02), "Trim")

    # ---- canopy posts, rear valance, windshield ------------------------------
    for s in (1.0, -1.0):
        add(body, bar((s * 0.505, -0.02, 0.83), (s * 0.505, -0.02, 1.60), 0.055, 0.055, hint=VY), "Canopy")
        add(body, bar((s * 0.505, 1.21, 0.82), (s * 0.505, 1.21, 1.60), 0.055, 0.055, hint=VY), "Canopy")
    add(body, box((0.0, 1.225, 1.465), (0.96, 0.045, 0.27), bevel=0.02), "Canopy")

    wb0, wt0x = (0.0, -0.755, 1.0), (0.0, -0.488, 1.60)
    add(body, bar(wb0, wt0x, 0.87, 0.03, hint=VY), "Glass")
    for s in (1.0, -1.0):
        add(body, bar((s * 0.435, -0.757, 0.995), (s * 0.465, -0.487, 1.605), 0.060, 0.062, hint=VY), "Trim")
    add(body, bar((-0.47, -0.487, 1.605), (0.47, -0.487, 1.605), 0.066, 0.066, hint=VY), "Trim")
    add(body, bar((-0.435, -0.757, 0.995), (0.435, -0.757, 0.995), 0.066, 0.058, hint=VY), "Trim")

    # ---- front end: mudguard, fork, handlebar, headlight, bumper ------------
    add(body, arch_band(-0.93, 0.235, -0.085, 0.085, 0.250, 0.288, 24, 156, 6), "Body")
    for s in (1.0, -1.0):
        add(body, bar((s * 0.062, -0.93, 0.235), (s * 0.062, -0.835, 0.60), 0.032, 0.032, hint=VY), "Chrome")
    add(body, bar((0.0, -0.72, 0.975), (0.0, -0.64, 1.05), 0.046, 0.046, hint=VY), "Chrome")
    add(body, bar((-0.27, -0.64, 1.045), (0.27, -0.64, 1.045), 0.034, 0.034, hint=Vector((0, 0, 1))), "Chrome")
    for s in (1.0, -1.0):
        add(body, box((s * 0.235, -0.632, 1.046), (0.10, 0.044, 0.044), bevel=0.012), "Trim")
    add(body, box((0.0, -0.642, 1.075), (0.17, 0.07, 0.055), bevel=0.018), "Trim")

    bezel, lens = round_lamp(0.0, -1.218, 0.675, 0.070, segs=10)
    add(body, bezel, "Chrome")
    add(body, lens, "Headlight")
    add(body, box((0.0, -1.222, 0.535), (0.56, 0.056, 0.085), bevel=0.02), "Trim")

    # ---- rear end: two taillights, blank plate recess, bumper ----------------
    for s in (1.0, -1.0):
        add(body, box((s * 0.355, 1.226, 0.675), (0.18, 0.035, 0.25), bevel=0.02), "Trim")
        add(body, box((s * 0.355, 1.236, 0.675), (0.13, 0.035, 0.19), bevel=0.02), "Taillight")
    add(body, box((0.0, 1.238, 0.60), (0.30, 0.03, 0.11), bevel=0.01), "Trim")
    add(body, box((0.0, 1.230, 0.435), (0.94, 0.05, 0.075), bevel=0.02), "Trim")

    # ---- rear wheel arches + side grab rails ---------------------------------
    for s in (1.0, -1.0):
        xa, xb = sorted((s * 0.500, s * 0.578))
        add(body, arch_band(0.72, 0.26, xa, xb, 0.265, 0.335, -12, 192, 8), "Trim")
        add(body, bar((s * 0.540, 0.28, 0.62), (s * 0.540, 1.08, 0.62), 0.03, 0.03, hint=Vector((0, 0, 1))), "Chrome")

    # ---- saddle, pillion backrest, rear passenger bench ----------------------
    add(body, box((0.0, -0.17, 0.915), (0.34, 0.42, 0.10), bevel=0.03), "Seat")
    add(body, box((0.0, 0.10, 1.02), (0.34, 0.075, 0.24), bevel=0.025,
                  rot=Matrix.Rotation(math.radians(-8), 3, "X")), "Seat")
    add(body, box((0.0, 0.68, 0.92), (0.90, 0.78, 0.13), bevel=0.03), "Seat")
    add(body, box((0.0, 1.085, 1.16), (0.90, 0.13, 0.54), bevel=0.035,
                  rot=Matrix.Rotation(math.radians(-9), 3, "X")), "Seat")

    body_obj = bm_to_object(body, "Body", vehicle_col, location=(0.0, 0.0, 0.0))

    # ---- wheels (separate objects, origin at axle centre, spin about X) ------
    wheels = [
        ("Wheel_FL", AXLE_F, wheel_bmesh(FRONT_R, FRONT_W, 0.140, 0.048, 12, outboard_left=True)),
        ("Wheel_RL", (AXLE_R[0], AXLE_R[1], AXLE_R[2]),
         wheel_bmesh(REAR_R, REAR_W, 0.155, 0.052, 12, outboard_left=True)),
        ("Wheel_RR", (-AXLE_R[0], AXLE_R[1], AXLE_R[2]),
         wheel_bmesh(REAR_R, REAR_W, 0.155, 0.052, 12, outboard_left=False)),
    ]
    wheel_objs = [bm_to_object(wbm, wname, vehicle_col, location=loc) for (wname, loc, wbm) in wheels]
    return [body_obj] + wheel_objs


def main():
    run_build(
        name="e_rickshaw",
        palette=PALETTE,
        build_fn=build_vehicle,
        glb_filename="e_rickshaw.glb",
        blend_filename="e_rickshaw.blend",
        preview_filename="e_rickshaw.png",
        cam_loc=(3.05, -4.05, 2.30),
        cam_target=(0.0, 0.03, 0.92),
        lens=50.0,
    )


if __name__ == "__main__":
    main()
