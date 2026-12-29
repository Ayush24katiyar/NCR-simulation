#!/usr/bin/env python3
"""Procedurally build the original low-poly delivery scooter (GLB + .blend + preview).

Run from the repo root:
    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background ^
        --factory-startup --python-exit-code 1 ^
        --python assets/blender/vehicles_extra/build_delivery_scooter.py

Authoring space (Blender, Z-up, metres): -Y front, +Y rear, +X vehicle left,
+Z up. The glTF exporter maps it to +Y up, +Z front, +X left. Two wheels:
Wheel_F and Wheel_R, both pivots at the axle centre and spinning about local
X. Generic step-through delivery scooter with a plain rear cargo box, no
rider, no brand styling. Regenerates the .glb, .blend and preview from
scratch; append `-- --skip-preview` for a geometry-only run.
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
from kit import (add, arch_band, bar, box, bm_to_object,  # noqa: E402
                 chamfer_ring, loft, rrect_ring_z, run_build, wheel_bmesh)

PALETTE = [
    ("Body", "#C9CDD2", 0.20, 0.36, None),          # neutral light-grey paint (tintable)
    ("Trim", "#151515", 0.00, 0.62, None),          # rubber, frame, mirror housings, rack
    ("Chrome", "#C6CACE", 1.00, 0.22, None),        # rims, fork, handlebar, stalks, strip
    ("Glass", "#0F1A22", 0.10, 0.08, None),         # mirror glass plates
    ("Tire", "#151515", 0.00, 0.92, None),
    ("Seat", "#2B2727", 0.00, 0.60, None),
    ("CargoBox", "#59626E", 0.05, 0.55, None),      # plain delivery box (tintable)
    ("Headlight", "#FFF2D2", 0.00, 0.25, "#FFD08A"),
    ("Taillight", "#E3221B", 0.00, 0.30, "#FF2A1A"),
    ("Indicator", "#FF9B1F", 0.00, 0.35, "#FF8A1E"),
]

AXLE_F = (0.0, -0.66, 0.21)
AXLE_R = (0.0, 0.60, 0.21)
WHEEL_R = 0.21
WHEEL_WF, WHEEL_WR = 0.095, 0.105

VY = Vector((0, 1, 0))
VZ = Vector((0, 0, 1))


def build_vehicle(vehicle_col):
    body = bmesh.new()

    # ---- front leg shield / apron (rounded column, narrower at the bottom) ----
    leg_stations = [
        # z,     half-w, y front, y back, corner chamfer
        (0.300, 0.160, -0.700, -0.540, 0.030),
        (0.420, 0.210, -0.740, -0.600, 0.040),
        (0.660, 0.225, -0.700, -0.560, 0.045),
        (0.860, 0.200, -0.630, -0.510, 0.040),
        (0.950, 0.150, -0.580, -0.480, 0.035),
    ]
    bm, faces, caps = loft([rrect_ring_z(*s) for s in leg_stations])
    add(body, bm, "Body")

    # ---- front end: headlight, chrome strip, indicators, fender, fork --------
    bezel, lens = K.round_lamp(0.0, -0.658, 0.78, 0.062, segs=8)
    add(body, bezel, "Chrome")
    add(body, lens, "Headlight")
    add(body, bar((-0.17, -0.722, 0.60), (0.17, -0.722, 0.60), 0.030, 0.024, hint=VY), "Chrome")
    for s in (1.0, -1.0):
        add(body, box((s * 0.155, -0.722, 0.53), (0.060, 0.028, 0.040)), "Indicator")
    add(body, arch_band(-0.66, 0.21, -0.072, 0.072, 0.228, 0.262, 12, 168, 6), "Body")
    for s in (1.0, -1.0):
        add(body, bar((s * 0.058, -0.66, 0.21), (s * 0.058, -0.565, 0.72), 0.030, 0.030, hint=VY), "Chrome")

    # ---- floorboard + rubber mat ---------------------------------------------
    add(body, box((0.0, -0.21, 0.265), (0.44, 0.70, 0.075), bevel=0.025), "Body")
    add(body, box((0.0, -0.22, 0.312), (0.34, 0.52, 0.022), bevel=0.008), "Trim")

    # ---- rear body (under-seat cowl, clears the rear wheel) -------------------
    rear_stations = [
        # y,     z0,    z1,    wb,    wt,    cb,    ct,    cxb,   cxt
        (0.060, 0.300, 0.735, 0.160, 0.140, 0.030, 0.035, 0.030, 0.030),
        (0.200, 0.375, 0.745, 0.200, 0.160, 0.050, 0.050, 0.050, 0.040),
        (0.500, 0.435, 0.725, 0.215, 0.170, 0.050, 0.050, 0.050, 0.045),
        (0.800, 0.470, 0.730, 0.190, 0.150, 0.050, 0.050, 0.045, 0.040),
        (0.900, 0.530, 0.715, 0.130, 0.110, 0.040, 0.040, 0.035, 0.030),
    ]
    bm, faces, caps = loft([chamfer_ring(*s) for s in rear_stations])
    add(body, bm, "Body")

    # ---- rear fender, motor block, swingarm -----------------------------------
    add(body, arch_band(0.60, 0.21, -0.066, 0.066, 0.222, 0.246, 28, 152, 5), "Trim")
    add(body, box((0.0, 0.32, 0.36), (0.19, 0.16, 0.17)), "Trim")
    add(body, box((-0.078, 0.50, 0.26), (0.036, 0.22, 0.08)), "Trim")

    # ---- seat ------------------------------------------------------------------
    add(body, box((0.0, 0.32, 0.78), (0.34, 0.56, 0.11), bevel=0.035), "Seat")

    # ---- tail light ------------------------------------------------------------
    add(body, box((0.0, 0.898, 0.625), (0.17, 0.030, 0.100), bevel=0.012), "Trim")
    add(body, box((0.0, 0.906, 0.625), (0.125, 0.030, 0.062), bevel=0.012), "Taillight")

    # ---- rear rack + plain delivery box ---------------------------------------
    add(body, box((0.0, 0.755, 0.735), (0.38, 0.35, 0.035), bevel=0.012), "Trim")
    add(body, box((0.0, 0.765, 0.925), (0.36, 0.30, 0.35), bevel=0.020), "CargoBox")
    add(body, box((0.0, 0.765, 1.045), (0.368, 0.308, 0.016)), "Trim")

    # ---- steering stem, handlebar, grips, nacelle, mirrors --------------------
    add(body, bar((0.0, -0.545, 0.90), (0.0, -0.47, 1.005), 0.050, 0.050, hint=VY), "Chrome")
    add(body, bar((-0.30, -0.47, 1.012), (0.30, -0.47, 1.012), 0.032, 0.032, hint=VZ), "Chrome")
    for s in (1.0, -1.0):
        add(body, box((s * 0.255, -0.468, 1.013), (0.095, 0.044, 0.044)), "Trim")
    add(body, box((0.0, -0.478, 1.032), (0.17, 0.085, 0.065), bevel=0.022), "Body")
    for s in (1.0, -1.0):
        add(body, bar((s * 0.195, -0.468, 1.022), (s * 0.290, -0.478, 1.165), 0.016, 0.016, hint=VY), "Chrome")
        add(body, box((s * 0.300, -0.478, 1.198), (0.090, 0.036, 0.066), bevel=0.014), "Trim")
        add(body, box((s * 0.300, -0.4565, 1.198), (0.070, 0.012, 0.048)), "Glass")

    body_obj = bm_to_object(body, "Body", vehicle_col, location=(0.0, 0.0, 0.0))

    # ---- wheels (separate objects, origin at axle centre, spin about X) ------
    wheels = [
        ("Wheel_F", AXLE_F, wheel_bmesh(WHEEL_R, WHEEL_WF, 0.120, 0.040, 12, outboard_left=True)),
        ("Wheel_R", AXLE_R, wheel_bmesh(WHEEL_R, WHEEL_WR, 0.120, 0.040, 12, outboard_left=True)),
    ]
    wheel_objs = [bm_to_object(wbm, wname, vehicle_col, location=loc) for (wname, loc, wbm) in wheels]
    return [body_obj] + wheel_objs


def main():
    run_build(
        name="delivery_scooter",
        palette=PALETTE,
        build_fn=build_vehicle,
        glb_filename="delivery_scooter.glb",
        blend_filename="delivery_scooter.blend",
        preview_filename="delivery_scooter.png",
        cam_loc=(2.05, -2.55, 1.35),
        cam_target=(0.0, 0.02, 0.62),
        lens=50.0,
    )


if __name__ == "__main__":
    main()
