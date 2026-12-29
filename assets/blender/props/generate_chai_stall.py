"""Generate the Atta Market chai stall prop (2.4 m wide x 1.5 m deep x 2.4 m).

Run headless from the repository root:
  blender --background --factory-startup --python-exit-code 1 \
      --python assets/blender/props/generate_chai_stall.py

Model space: metres, ground at Z=0, Blender front along -Y (exported glTF +Z).
The tarp roof is high at the front eave (2.40 m) and leans down to the back
(2.07 m). The origin is the centre of the 2.4 x 1.5 m stall footprint; the
0.05 m tarp overhang front and back makes the exported depth 1.602 m.
"""

import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from prop_common import (  # noqa: E402
    MeshBuilder, build_objects, export_prop, make_material, print_summary,
    render_preview, reset_scene,
)

STEM = "chai_stall"
GLB_PATH = None
BLEND_PATH = None

TARP_FRONT_Z = 2.40
TARP_BACK_Z = 2.07
TARP_FRONT_Y = -0.80
TARP_BACK_Y = 0.80


def tarp_plane_z(y):
    ratio = (y - TARP_FRONT_Y) / (TARP_BACK_Y - TARP_FRONT_Y)
    return TARP_FRONT_Z + (TARP_BACK_Z - TARP_FRONT_Z) * ratio


def tarp_ridge_z(y):
    # A shallow sag along the middle of the cloth.
    return tarp_plane_z(y) - (0.035 if abs(y) < 1e-9 else 0.0)


def create_materials():
    make_material("Tarp_Red", "#C63D32", roughness=0.86)
    make_material("Tarp_Yellow", "#E9B83F", roughness=0.86)
    make_material("Tarp_Blue", "#2F5FA6", roughness=0.86)
    make_material("Wood_Post", "#9B6B3D", roughness=0.82)
    make_material("Wood_Counter", "#B9814A", roughness=0.78)
    make_material("Wood_Light", "#D2A26B", roughness=0.74)
    make_material("Wood_Dark", "#5E432C", roughness=0.85)
    make_material("Steel_Galvanized", "#8D9AA5", roughness=0.32, metallic=0.75)
    make_material("Steel_Dark", "#47535E", roughness=0.45, metallic=0.6)
    make_material("Rubber_Black", "#20252B", roughness=0.72)
    make_material("Emissive_Sign", "#FFE8B4", roughness=0.45,
                  emission_hex="#FFD27A", emission_strength=2.2)
    make_material("Emissive_Bulb", "#FFD27A", roughness=0.35,
                  emission_hex="#FFB24A", emission_strength=8.0)


def build_frame():
    frame = MeshBuilder("Chai_Frame")
    # Four posts: front pair reaches the high eave, back pair the low eave.
    for post_x in (-1.12, 1.12):
        frame.add_box((post_x, -0.69, 2.30 / 2), (0.075, 0.075, 2.30), "Wood_Post")
        frame.add_box((post_x, 0.69, 2.01 / 2), (0.075, 0.075, 2.01), "Wood_Post")
    # Front and back tie beams.
    frame.add_box((0.0, -0.69, 2.25), (2.30, 0.06, 0.07), "Wood_Post")
    frame.add_box((0.0, 0.69, 1.96), (2.30, 0.06, 0.07), "Wood_Post")
    # Two sloping rafters tucked under the tarp.
    for rafter_x in (-1.08, 1.08):
        p1 = (rafter_x, -0.76, tarp_plane_z(-0.76) - 0.055)
        p2 = (rafter_x, 0.76, tarp_plane_z(0.76) - 0.055)
        frame.add_beam(p1, p2, 0.055, 0.055, "Wood_Dark")
    return frame


def build_tarp():
    tarp = MeshBuilder("Chai_Tarp")
    thickness = 0.012
    y_edges = (-0.80, 0.00, 0.80)
    strips = ((-1.20, -0.40, "Tarp_Red"),
              (-0.40, 0.40, "Tarp_Yellow"),
              (0.40, 1.20, "Tarp_Blue"))

    for x0, x1, mat in strips:
        # Two cloth segments per strip so the tarp dips slightly at mid-span.
        for index in range(2):
            ya, yb = y_edges[index], y_edges[index + 1]
            za, zb = tarp_ridge_z(ya), tarp_ridge_z(yb)
            tarp.add_quad((x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb), mat)
            tarp.add_quad((x0, yb, zb - thickness), (x1, yb, zb - thickness),
                          (x1, ya, za - thickness), (x0, ya, za - thickness), mat)
        # Hanging front valance (two faces so it is visible from both sides).
        valance_top, valance_bottom = 2.395, 2.26
        tarp.add_quad((x0, -0.802, valance_bottom), (x1, -0.802, valance_bottom),
                      (x1, -0.802, valance_top), (x0, -0.802, valance_top), mat)
        tarp.add_quad((x1, -0.790, valance_bottom), (x0, -0.790, valance_bottom),
                      (x0, -0.790, valance_top), (x1, -0.790, valance_top), mat)

    # A single blue tarp curtain closes the back of the stall.
    curtain_mat = "Tarp_Blue"
    curtain_t = 0.012
    x0, x1 = -1.08, 1.08
    rows = ((0.85, 0.770), (1.42, 0.785), (2.00, 0.770))
    for index in range(2):
        (za, ya), (zb, yb) = rows[index], rows[index + 1]
        tarp.add_quad((x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb), curtain_mat)
        tarp.add_quad((x0, yb + curtain_t, zb), (x1, yb + curtain_t, zb),
                      (x1, ya + curtain_t, za), (x0, ya + curtain_t, za), curtain_mat)
    return tarp


def build_counter():
    counter = MeshBuilder("Chai_Counter")
    counter.add_box_bounds(-0.55, 1.12, -0.26, 0.16, 0.00, 0.94, "Wood_Counter")
    counter.add_box_bounds(-0.60, 1.16, -0.31, 0.21, 0.94, 1.00, "Wood_Light")
    # Painted blue band and three dark inset strips on the counter front.
    counter.add_box_bounds(-0.50, 1.07, -0.272, -0.255, 0.76, 0.88, "Tarp_Blue")
    for strip_x in (-0.30, 0.28, 0.86):
        counter.add_box_bounds(strip_x - 0.02, strip_x + 0.02, -0.272, -0.255,
                               0.08, 0.70, "Wood_Dark")
    return counter


def build_bench():
    bench = MeshBuilder("Chai_Bench")
    # 1.2 m x 0.4 m bench across the front-left of the stall.
    for y0, y1 in ((-0.74, -0.615), (-0.60, -0.475), (-0.46, -0.335)):
        bench.add_box_bounds(-1.18, 0.02, y0, y1, 0.39, 0.45, "Wood_Counter")
    for x0, x1 in ((-1.14, -1.06), (-0.10, -0.02)):
        for y0, y1 in ((-0.72, -0.64), (-0.44, -0.36)):
            bench.add_box_bounds(x0, x1, y0, y1, 0.00, 0.39, "Wood_Post")
    return bench


def build_crates():
    crates = MeshBuilder("Chai_Crates")
    # Bottom crate, then a slightly smaller stacked crate.
    crates.add_box_bounds(-1.06, -0.66, 0.14, 0.54, 0.00, 0.34, "Wood_Counter")
    crates.add_box_bounds(-1.03, -0.67, 0.17, 0.53, 0.34, 0.64, "Wood_Light")

    # Dark slat-gap quads on the front (-Y) and right (+X) faces.
    gaps = (
        # x0, x1, z0, z1, front_y for bottom crate
        (-1.02, -0.70, 0.095, 0.113, 0.138),
        (-1.02, -0.70, 0.225, 0.243, 0.138),
        (-1.00, -0.70, 0.425, 0.441, 0.168),
        (-1.00, -0.70, 0.525, 0.541, 0.168),
    )
    for x0, x1, z0, z1, gy in gaps:
        crates.add_rect_front(x0, x1, z0, z1, gy, "Wood_Dark")
    side_gaps = (
        # x, y0, y1, z0, z1 for bottom crate
        (-0.658, 0.19, 0.49, 0.095, 0.113),
        (-0.658, 0.19, 0.49, 0.225, 0.243),
        (-0.668, 0.22, 0.48, 0.425, 0.441),
        (-0.668, 0.22, 0.48, 0.525, 0.541),
    )
    for gx, y0, y1, z0, z1 in side_gaps:
        crates.add_quad((gx, y0, z0), (gx, y1, z0), (gx, y1, z1), (gx, y0, z1), "Wood_Dark")
    return crates


def build_kettle():
    kettle = MeshBuilder("Chai_Kettle")
    cx, cy = 0.68, -0.06

    # Steel tray / burner plate on the counter top.
    kettle.add_box_bounds(0.48, 0.88, -0.24, 0.10, 1.00, 1.035, "Steel_Dark")

    # Eight-sided kettle body, faceted lid cone and knob.
    kettle.add_cylinder((cx, cy, 1.035), (cx, cy, 1.215), 0.125, 0.155, 8,
                        "Steel_Galvanized", cap1=False, cap2=False)
    kettle.add_cylinder((cx, cy, 1.215), (cx, cy, 1.275), 0.155, 0.0, 8,
                        "Steel_Galvanized", cap1=False, cap2=False)
    kettle.add_box((cx, cy, 1.292), (0.055, 0.055, 0.05), "Steel_Dark")

    # Spout pointing toward the customer side (+Z in glTF, -Y here).
    kettle.add_cylinder((cx + 0.07, cy - 0.10, 1.105),
                        (cx + 0.22, cy - 0.23, 1.255),
                        0.050, 0.024, 4, "Steel_Galvanized", cap1=False, cap2=True)

    # Squared arch handle over the lid.
    handle_points = ((0.545, -0.03, 1.17), (0.56, -0.03, 1.34),
                     (0.80, -0.03, 1.34), (0.815, -0.03, 1.17))
    for p1, p2 in zip(handle_points, handle_points[1:]):
        kettle.add_cylinder(p1, p2, 0.016, 0.016, 4, "Steel_Galvanized",
                            cap1=False, cap2=False)

    # Two small four-sided steel cutting-chai glasses beside the kettle.
    for cup_x, cup_y in ((0.32, -0.12), (0.40, 0.03)):
        kettle.add_cylinder((cup_x, cup_y, 1.00), (cup_x, cup_y, 1.075),
                            0.032, 0.043, 4, "Steel_Galvanized",
                            cap1=True, cap2=True, phase=math.pi / 4)
    return kettle


def build_sign():
    sign = MeshBuilder("Chai_Sign")
    sign.add_box_bounds(-0.65, 0.75, -0.70, -0.64, 1.80, 2.19, "Wood_Dark")
    sign.add_box_bounds(-0.59, 0.69, -0.715, -0.70, 1.85, 2.14, "Emissive_Sign")
    for x0, x1 in ((-0.51, -0.47), (0.57, 0.61)):
        sign.add_box_bounds(x0, x1, -0.68, -0.64, 2.185, 2.22, "Wood_Dark")

    # Painted sign-mark geometry: a steaming cup icon on the left plus abstract
    # placeholder copy bars on the right (no readable brand text).
    gy = -0.721
    # Cup body (trapezoid).
    sign.add_quad((-0.44, gy, 1.94), (-0.30, gy, 1.94),
                  (-0.32, gy, 2.03), (-0.42, gy, 2.03), "Tarp_Blue")
    sign.add_rect_front(-0.48, -0.26, 1.895, 1.915, gy, "Tarp_Blue")
    sign.add_rect_front(-0.30, -0.245, 1.955, 2.00, gy, "Tarp_Blue")
    sign.add_rect_front(-0.39, -0.37, 2.045, 2.10, gy, "Tarp_Red")
    sign.add_rect_front(-0.33, -0.31, 2.055, 2.11, gy, "Tarp_Red")
    # Copy bars: top row (three blocks), middle row, short red underline.
    for x0, x1 in ((-0.10, 0.14), (0.19, 0.41), (0.46, 0.61)):
        sign.add_rect_front(x0, x1, 2.02, 2.062, gy, "Tarp_Blue")
    sign.add_rect_front(-0.10, 0.36, 1.95, 1.985, gy, "Tarp_Blue")
    sign.add_rect_front(-0.10, 0.23, 1.89, 1.92, gy, "Tarp_Red")
    return sign


def build_bulbs():
    bulbs = MeshBuilder("Chai_Bulbs")
    for bulb_x in (-0.38, 0.72):
        bulb_y = -0.735
        # Cord from the front tie beam.
        bulbs.add_cylinder((bulb_x, bulb_y, 1.79), (bulb_x, bulb_y, 2.22),
                           0.012, 0.012, 4, "Rubber_Black", cap1=False, cap2=False)
        # Six-sided socket.
        bulbs.add_cylinder((bulb_x, bulb_y, 1.72), (bulb_x, bulb_y, 1.79),
                           0.030, 0.036, 6, "Steel_Dark", cap1=True, cap2=False)
        # Faceted warm bulb.
        bulbs.add_diamond((bulb_x, bulb_y, 1.66), 0.060, 0.085, 6, "Emissive_Bulb")
    return bulbs


def main():
    global GLB_PATH, BLEND_PATH
    reset_scene()
    create_materials()

    builders = [
        build_frame(),
        build_tarp(),
        build_counter(),
        build_bench(),
        build_crates(),
        build_kettle(),
        build_sign(),
        build_bulbs(),
    ]
    objects = build_objects(builders)
    print_summary(STEM, objects, builders)

    GLB_PATH, BLEND_PATH = export_prop(STEM, objects)
    print("GLB_WRITTEN", GLB_PATH)
    print("BLEND_WRITTEN", BLEND_PATH)

    render_preview(
        STEM,
        camera_location=(2.4, -5.0, 2.5),
        target=(0.0, -0.02, 1.16),
        lens=48.0,
        ground_hex="#C8BFAE",
        background_rgb=(0.34, 0.48, 0.64),
        ground_size=30.0,
    )


if __name__ == "__main__":
    main()
