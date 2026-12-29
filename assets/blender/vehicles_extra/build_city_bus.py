#!/usr/bin/env python3
"""Procedurally build the original generic Indian city bus (GLB + .blend + preview).

Run from the repo root:
    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background ^
        --factory-startup --python-exit-code 1 ^
        --python assets/blender/vehicles_extra/build_city_bus.py

Authoring space (Blender, Z-up, metres): -Y front, +Y rear, +X vehicle left
(driver + door side), +Z up. The glTF exporter maps it to +Y up, +Z front,
+X left. Both door insets are on the +X (left) side - in glTF space that is
+X, matching left-hand traffic (India). No livery, route text or badges: the
front destination board is an abstract amber emissive strip.

Regenerates the .glb, .blend and preview from scratch; append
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

from kit import (add, apply_smooth, bar, box, bm_to_object, chamfer_ring,  # noqa: E402
                 half_disc_x, loft, run_build, wheel_bmesh)

PALETTE = [
    ("Body", "#5A8A96", 0.15, 0.38, None),          # neutral green-blue paint (tintable)
    ("Trim", "#161616", 0.00, 0.60, None),          # rubber frames, bumpers, recesses
    ("Chrome", "#C4C8CC", 1.00, 0.24, None),        # rims, handles, slats, plate strip
    ("Glass", "#0E1820", 0.10, 0.08, None),         # opaque dark glazing
    ("Tire", "#151515", 0.00, 0.92, None),
    ("Headlight", "#FFF2D2", 0.00, 0.25, "#FFD08A"),
    ("Taillight", "#E3221B", 0.00, 0.30, "#FF2A1A"),
    ("DestinationBoard", "#221704", 0.00, 0.40, "#FFB13B"),  # abstract amber strip, no text
]

# ---- main body cross-section (mid stations) ---------------------------------
Z0, Z1 = 0.56, 2.86          # skirt bottom, roof top
WB, WT = 1.24, 1.16          # half-widths at bottom / top
CB, CT = 0.10, 0.20          # bottom / top chamfer heights
CXB, CXT = 0.10, 0.22        # bottom / top chamfer widths
ZM, WM = (Z0 + Z1) * 0.5, (WB + WT) * 0.5

# Axles and wheels (Blender Y, Z)
AXLE_F, AXLE_R = -3.45, 2.95  # wheelbase 6.40 m, overhangs 1.80 / 2.30 m
WHEEL_X, WHEEL_R, WHEEL_W = 1.10, 0.50, 0.30
WHEEL_Z = WHEEL_R
ARCH_R = 0.575

# Left-side (+X) door openings (Blender Y ranges, 1.10 m wide each)
DOORS = [(-2.70, -1.60), (0.75, 1.85)]
# Window pillars on the glass band (y centre, width)
PILLARS = [(-4.46, 0.16), (-2.70, 0.12), (-1.60, 0.12), (0.75, 0.12), (1.85, 0.12), (3.55, 0.12), (4.86, 0.16)]
GLASS_Y0, GLASS_Y1, GLASS_Z0, GLASS_Z1 = -4.42, 4.82, 1.58, 2.40

VY = Vector((0, 1, 0))
VZ = Vector((0, 0, 1))


def side_x(z):
    """Half-width of the main body flank at height z (matches chamfer_ring)."""
    if z <= Z0 + CB:
        t = max(0.0, (z - Z0) / CB)
        return (WB - CXB) + CXB * t
    if z <= ZM:
        return WB + (WM - WB) * (z - (Z0 + CB)) / (ZM - (Z0 + CB))
    if z <= Z1 - CT:
        return WM + (WT - WM) * (z - ZM) / ((Z1 - CT) - ZM)
    t = min(1.08, (z - (Z1 - CT)) / CT)
    return WT + ((WT - CXT) - WT) * t


def side_prism(y0, y1, z0, z1, side, off_out, off_in):
    """Closed prism hugging the flank x = side * side_x(z) between y0..y1 and
    z0..z1. Outer face sits `off_out` proud of the flank, inner face `off_in`
    (negative = embedded in the body). The loft is split at the flank's slope
    breakpoints so tall panels follow the tumblehome instead of cutting
    through the body."""
    breaks = [b for b in (Z0 + CB, ZM, Z1 - CT) if z0 + 1e-6 < b < z1 - 1e-6]
    rings = []
    for z in [z0] + breaks + [z1]:
        xi, xo = side_x(z) + off_in, side_x(z) + off_out
        rings.append([
            (side * xi, y0, z),
            (side * xo, y0, z),
            (side * xo, y1, z),
            (side * xi, y1, z),
        ])
    bm, faces, caps = loft(rings)
    return bm


def build_vehicle(vehicle_col):
    body = bmesh.new()

    # ---- main shell: rounded/bevelled boxy body, lofted front to rear --------
    shell_stations = [
        # y,      z0,     z1,     wb,   wt,   cb,   ct,   cxb,  cxt
        (-5.190, 0.660, 2.760, 1.100, 1.020, 0.12, 0.20, 0.12, 0.20),
        (-5.120, 0.580, 2.840, 1.220, 1.140, 0.10, 0.20, 0.10, 0.22),
        (-4.840, Z0, Z1, WB, WT, CB, CT, CXB, CXT),
        (4.840, Z0, Z1, WB, WT, CB, CT, CXB, CXT),
        (5.120, 0.580, 2.840, 1.220, 1.140, 0.10, 0.20, 0.10, 0.22),
        (5.190, 0.640, 2.780, 1.120, 1.040, 0.12, 0.20, 0.12, 0.20),
    ]
    bm, faces, caps = loft([chamfer_ring(*s) for s in shell_stations])
    apply_smooth(bm, [f for row in faces for j, f in enumerate(row) if j in (5, 6)])
    add(body, bm, "Body")

    # ---- continuous side window bands, pillars, rub rails, rear quarter vents -
    for side in (1.0, -1.0):
        add(body, side_prism(GLASS_Y0, GLASS_Y1, GLASS_Z0, GLASS_Z1, side, 0.012, -0.02), "Glass")
        for (yc, w) in PILLARS:
            add(body, side_prism(yc - w * 0.5, yc + w * 0.5, 1.55, 2.43, side, 0.026, -0.012), "Body")
        add(body, side_prism(-4.72, 4.72, 0.90, 0.98, side, 0.014, -0.010), "Trim")
        add(body, side_prism(3.95, 4.55, 0.98, 1.32, side, 0.014, -0.010), "Trim")

    # ---- wheel arch sockets (dark half discs on the flanks behind the wheels) -
    for ay in (AXLE_F, AXLE_R):
        for side in (1.0, -1.0):
            x0, x1 = sorted((side * 1.232, side * 1.248))
            add(body, half_disc_x(ay, WHEEL_Z, x0, x1, ARCH_R, segs=10), "Trim")

    # ---- two door insets on the left (+X) side --------------------------------
    for (y0, y1) in DOORS:
        # Offsets stay small so the door leaf at the beltline (flank x = 1.24 at
        # z = 0.66) never pokes past the wheel envelope (|x| = 1.25).
        add(body, side_prism(y0, y1, 0.50, 2.46, 1.0, 0.004, -0.02), "Trim")            # rubber frame
        add(body, side_prism(y0 + 0.055, y1 - 0.055, 0.545, 1.60, 1.0, 0.010, -0.005), "Trim")   # lower leaf
        add(body, side_prism(y0 + 0.055, y1 - 0.055, 1.60, 1.67, 1.0, 0.014, -0.005), "Chrome")  # belt strip
        add(body, side_prism(y0 + 0.055, y1 - 0.055, 1.67, 2.405, 1.0, 0.010, -0.005), "Glass")  # door glass
        add(body, box((side_x(1.50) + 0.022, y1 - 0.16, 1.50), (0.030, 0.15, 0.035), bevel=0.010), "Chrome")

    # ---- front end: windshield, wipers, destination strip, lamps, bumper -----
    add(body, box((0.0, -5.186, 1.99), (1.92, 0.030, 1.06), bevel=0.035), "Trim")    # frame, z 1.46..2.52
    add(body, box((0.0, -5.193, 1.99), (1.80, 0.022, 0.94), bevel=0.030), "Glass")   # glass, z 1.52..2.46
    for s in (1.0, -1.0):
        add(body, bar((s * 0.14, -5.209, 1.57), (s * 0.58, -5.209, 1.71), 0.022, 0.022, hint=VY), "Trim")
    add(body, box((0.0, -5.190, 2.62), (1.68, 0.045, 0.17), bevel=0.02), "Trim")             # board housing
    add(body, box((0.0, -5.200, 2.62), (1.54, 0.030, 0.105), bevel=0.012), "DestinationBoard")
    for s in (1.0, -1.0):
        add(body, box((s * 0.80, -5.196, 0.86), (0.26, 0.035, 0.18), bevel=0.02), "Trim")
        add(body, box((s * 0.80, -5.204, 0.86), (0.20, 0.035, 0.125), bevel=0.02), "Headlight")
    add(body, box((0.0, -5.196, 0.86), (0.62, 0.035, 0.12), bevel=0.015), "Trim")
    add(body, box((0.0, -5.190, 0.60), (2.16, 0.12, 0.22), bevel=0.04), "Trim")     # bumper, front -5.25
    add(body, box((0.0, -5.242, 0.60), (0.34, 0.024, 0.10), bevel=0.008), "Chrome")  # blank plate strip

    # ---- rear end: window, engine hatch + slats, taillights, bumper -----------
    add(body, box((0.0, 5.186, 1.97), (1.92, 0.030, 1.06), bevel=0.035), "Trim")
    add(body, box((0.0, 5.193, 1.97), (1.80, 0.022, 0.94), bevel=0.030), "Glass")
    add(body, box((0.0, 5.196, 1.10), (1.44, 0.030, 0.46), bevel=0.02), "Trim")
    for z in (0.97, 1.06, 1.15, 1.24):
        add(body, box((0.0, 5.205, z), (1.20, 0.024, 0.035), bevel=0.008), "Chrome")
    for s in (1.0, -1.0):
        add(body, box((s * 0.88, 5.196, 1.02), (0.20, 0.035, 0.42), bevel=0.025), "Trim")
        add(body, box((s * 0.88, 5.206, 1.02), (0.145, 0.035, 0.35), bevel=0.02), "Taillight")
    add(body, box((0.0, 5.190, 0.60), (2.20, 0.12, 0.22), bevel=0.04), "Trim")
    add(body, box((0.0, 5.244, 0.60), (0.34, 0.024, 0.10), bevel=0.008), "Chrome")

    # ---- roof: AC unit + top grille, roof hatch, front vent, rear fairing -----
    add(body, box((0.0, 1.15, 2.925), (1.56, 2.70, 0.20), bevel=0.06), "Body")
    add(body, box((0.0, 1.15, 3.015), (1.10, 1.70, 0.035), bevel=0.012), "Trim")
    add(body, box((0.0, -2.10, 2.880), (0.72, 0.72, 0.050), bevel=0.015), "Body")
    add(body, box((0.0, -3.60, 2.875), (0.50, 0.60, 0.040), bevel=0.012), "Trim")
    add(body, box((0.0, 4.55, 2.895), (1.50, 0.36, 0.09), bevel=0.03), "Body")

    # ---- compact corner mirrors (kept inside the 2.5 m width envelope) --------
    for s in (1.0, -1.0):
        add(body, box((s * 1.208, -5.045, 2.30), (0.060, 0.150, 0.300), bevel=0.02), "Trim")
        add(body, box((s * 1.150, -5.065, 2.30), (0.040, 0.050, 0.090), bevel=0.008), "Chrome")

    body_obj = bm_to_object(body, "Body", vehicle_col, location=(0.0, 0.0, 0.0))

    # ---- wheels (separate objects, origin at axle centre, spin about X) ------
    specs = [
        ("Wheel_FL", (WHEEL_X, AXLE_F, WHEEL_Z), True),
        ("Wheel_FR", (-WHEEL_X, AXLE_F, WHEEL_Z), False),
        ("Wheel_RL", (WHEEL_X, AXLE_R, WHEEL_Z), True),
        ("Wheel_RR", (-WHEEL_X, AXLE_R, WHEEL_Z), False),
    ]
    wheel_objs = [
        bm_to_object(wheel_bmesh(WHEEL_R, WHEEL_W, 0.29, 0.090, 12, outboard_left=left), wname, vehicle_col, location=loc)
        for (wname, loc, left) in specs
    ]
    return [body_obj] + wheel_objs


def main():
    run_build(
        name="city_bus",
        palette=PALETTE,
        build_fn=build_vehicle,
        glb_filename="city_bus.glb",
        blend_filename="city_bus.blend",
        preview_filename="city_bus.png",
        cam_loc=(8.0, -11.6, 4.8),
        cam_target=(0.0, 0.15, 1.35),
        lens=46.0,
        light_scale=2.4,
    )


if __name__ == "__main__":
    main()
