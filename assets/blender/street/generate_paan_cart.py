"""Generate the street paan cart with umbrella (cart 2.0 x 1.0 x 1.8 m, 2.2 m canopy).

Run headless from the repository root:
  blender --background --factory-startup --python-exit-code 1 \
      --python assets/blender/street/generate_paan_cart.py

Model space: metres, ground at Z=0, Blender front along -Y (exported glTF +Z).
The origin is the ground centre of the 2.0 x 1.0 m cart body. Two 10-sided
wheels sit on the X axis at z=0.36; an 8-panel red/yellow canopy on a steel
pole spans 2.20 m in X and 1.36 m in Y with its rim at 1.92 m and finial at
2.20 m. The front sign board tops out at 1.80 m and carries a lit panel plus
five small warm bulbs.
"""

import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from street_common import (  # noqa: E402
    MeshBuilder, build_objects, export_prop, make_material, print_summary,
    render_preview, reset_scene,
)

STEM = "paan_cart"
WHEEL_RADIUS = 0.36
WHEEL_Y = 0.02
COUNTER_TOP = 0.86


def create_materials():
    make_material("Cart_Red", "#B8322C", roughness=0.62)
    make_material("Cart_Green", "#1F7A4D", roughness=0.62)
    make_material("Cart_Yellow", "#F0BE3A", roughness=0.60)
    make_material("Cart_Amber", "#D98A1F", roughness=0.35)
    make_material("Steel", "#B4BEC6", roughness=0.32, metallic=0.65)
    make_material("Steel_Dark", "#4B5760", roughness=0.48, metallic=0.50)
    make_material("Glass", "#274654", roughness=0.12, metallic=0.20)
    make_material("Tire", "#1F2327", roughness=0.90)
    make_material("Emissive_Sign", "#FFE8B2", roughness=0.45,
                  emission_hex="#FFC95E", emission_strength=3.2)
    make_material("Emissive_Bulb", "#FFD27A", roughness=0.35,
                  emission_hex="#FFB24A", emission_strength=8.0)


def build_body():
    b = MeshBuilder("PaanCart_Body")
    # Chassis, red cabinet body and steel counter top.
    b.add_box_bounds(-0.86, 0.86, -0.40, 0.40, 0.36, 0.44, "Steel_Dark")
    b.add_box_bounds(-0.94, 0.94, -0.45, 0.45, 0.44, 0.80, "Cart_Red")
    b.add_box_bounds(-1.00, 1.00, -0.50, 0.50, 0.80, COUNTER_TOP, "Steel")

    # Green cabinet panels with a yellow diamond on each front panel and
    # plain green side panels.
    for x0, x1 in ((-0.86, -0.12), (0.12, 0.86)):
        b.add_box_bounds(x0, x1, -0.475, -0.45, 0.50, 0.72, "Cart_Green")
        cx = (x0 + x1) / 2
        b.add_poly_front([(cx, 0.56), (cx + 0.09, 0.61), (cx, 0.66), (cx - 0.09, 0.61)],
                         -0.481, "Cart_Yellow")
    for side in (-1, 1):
        x0, x1 = sorted((side * 0.94, side * 0.965))
        b.add_box_bounds(x0, x1, -0.34, 0.34, 0.50, 0.72, "Cart_Green")

    # Axle between the two wheels.
    b.add_cylinder((-0.98, WHEEL_Y, WHEEL_RADIUS), (0.98, WHEEL_Y, WHEEL_RADIUS),
                   0.035, 0.035, 6, "Steel_Dark")

    # Rear push handle: two raked tubes and a cross grip.
    for handle_x in (-0.70, 0.70):
        b.add_cylinder((handle_x, 0.44, 0.80), (handle_x, 0.58, 1.04),
                       0.025, 0.025, 4, "Steel", cap1=False, cap2=False)
    b.add_cylinder((-0.74, 0.58, 1.04), (0.74, 0.58, 1.04), 0.028, 0.028, 4, "Steel")
    return b


def build_wheels():
    b = MeshBuilder("PaanCart_Wheels")
    for side in (-1, 1):
        inner, outer = side * 0.96, side * 1.04
        b.add_cylinder((inner, WHEEL_Y, WHEEL_RADIUS), (outer, WHEEL_Y, WHEEL_RADIUS),
                       WHEEL_RADIUS, WHEEL_RADIUS, 10, "Tire", phase=math.pi / 2)
        hub_out = side * 1.075
        b.add_cylinder((outer, WHEEL_Y, WHEEL_RADIUS), (hub_out, WHEEL_Y, WHEEL_RADIUS),
                       0.14, 0.14, 6, "Steel", cap1=False, cap2=True, phase=math.pi / 2)
    return b


def build_case():
    b = MeshBuilder("PaanCart_Case")
    x0, x1 = -0.90, -0.06
    y0, y1 = -0.46, 0.02
    z0, z_top = COUNTER_TOP, 1.48
    # Steel base tray.
    b.add_box_bounds(x0, x1, y0, y1, z0, 0.90, "Steel")
    # Four steel corner posts up to the top frame.
    for px in (x0 + 0.0175, x1 - 0.0175):
        for py in (y0 + 0.0175, y1 - 0.0175):
            b.add_box_bounds(px - 0.0175, px + 0.0175, py - 0.0175, py + 0.0175,
                             0.90, z_top - 0.04, "Steel")
    # Top frame rails and inset glass top.
    b.add_box_bounds(x0, x1, y0, y0 + 0.035, z_top - 0.04, z_top, "Steel")
    b.add_box_bounds(x0, x1, y1 - 0.035, y1, z_top - 0.04, z_top, "Steel")
    b.add_box_bounds(x0, x0 + 0.035, y0 + 0.035, y1 - 0.035, z_top - 0.04, z_top, "Steel")
    b.add_box_bounds(x1 - 0.035, x1, y0 + 0.035, y1 - 0.035, z_top - 0.04, z_top, "Steel")
    b.add_box_bounds(x0 + 0.035, x1 - 0.035, y0 + 0.035, y1 - 0.035,
                     z_top - 0.035, z_top - 0.005, "Glass")
    # Glass back panel and a mid glass shelf; the front and one side stay
    # open so the jar rows read clearly.
    b.add_box_bounds(x0 + 0.035, x1 - 0.035, y1 - 0.03, y1 - 0.015, 0.90, z_top - 0.04, "Glass")
    b.add_box_bounds(x0 + 0.035, x1 - 0.035, y0 + 0.035, y1 - 0.03, 1.140, 1.156, "Glass")
    return b


def _add_jar(b, x, y, z, mat, height=0.15, radius=0.065):
    # 6-sided jar with a top cap only (the base sits on a tray or shelf).
    b.add_cylinder((x, y, z), (x, y, z + height), radius, radius, 6, mat, cap1=False, cap2=True)


def build_jars():
    b = MeshBuilder("PaanCart_Jars")
    # Two rows of three jars inside the glass display case.
    rows = (
        (0.90, ("Cart_Amber", "Cart_Green", "Cart_Yellow")),
        (1.156, ("Cart_Green", "Cart_Amber", "Cart_Red")),
    )
    for z, mats in rows:
        for x, mat in zip((-0.74, -0.48, -0.22), mats):
            _add_jar(b, x, -0.22, z, mat)
    # Two jars on the open counter plus a leaf tray and a steel tin.
    _add_jar(b, 0.26, 0.10, COUNTER_TOP, "Cart_Amber", height=0.16, radius=0.07)
    _add_jar(b, 0.46, 0.10, COUNTER_TOP, "Cart_Yellow", height=0.16, radius=0.07)
    b.add_box_bounds(0.10, 0.62, -0.36, -0.14, COUNTER_TOP, COUNTER_TOP + 0.025, "Cart_Green")
    b.add_box_bounds(0.18, 0.44, -0.31, -0.19, COUNTER_TOP + 0.025, COUNTER_TOP + 0.07, "Cart_Amber")
    b.add_box_bounds(0.66, 0.88, -0.36, -0.16, COUNTER_TOP, COUNTER_TOP + 0.09, "Steel")
    return b


def build_umbrella():
    b = MeshBuilder("PaanCart_Umbrella")
    apex = (0.0, 0.04, 2.14)
    rim_z = 1.92
    skirt_z = 1.83
    rx, ry = 1.10, 0.68
    sides = 8

    def rim_point(index, z):
        angle = 2.0 * math.pi * index / sides
        return (rx * math.cos(angle), ry * math.sin(angle), z)

    # Pole and hub above the counter, slightly behind the display case.
    b.add_cylinder((0.0, 0.22, COUNTER_TOP), (0.0, 0.22, 2.04), 0.026, 0.026, 6, "Steel",
                   cap1=False, cap2=False)
    b.add_cylinder((0.0, 0.22, 1.96), (0.0, 0.22, 2.03), 0.06, 0.06, 6, "Steel_Dark",
                   cap1=False, cap2=False)

    rim = [rim_point(i, rim_z) for i in range(sides)]
    rim_low = [rim_point(i, skirt_z) for i in range(sides)]
    apex_low = (apex[0], apex[1], apex[2] - 0.03)
    for i in range(sides):
        j = (i + 1) % sides
        mat = "Cart_Red" if i % 2 == 0 else "Cart_Yellow"
        base = b._add_vertices((rim[i], rim[j], apex))
        b._face((base, base + 1, base + 2), mat)
        base = b._add_vertices((rim[j], rim[i], apex_low))
        b._face((base, base + 1, base + 2), mat)
        # Hanging valance skirt around the rim.
        skirt_mat = "Cart_Yellow" if i % 2 == 0 else "Cart_Green"
        b.add_quad(rim[i], rim_low[i], rim_low[j], rim[j], skirt_mat)

    # Finial on the apex, topping out at 2.20 m.
    b.add_cylinder((apex[0], apex[1], apex[2] - 0.02), (apex[0], apex[1], 2.20),
                   0.038, 0.0, 4, "Steel", cap1=False, cap2=False)
    return b


def build_sign():
    b = MeshBuilder("PaanCart_Sign")
    # Green board on two steel posts fixed to the counter, yellow sign face.
    for post_x in (-0.92, 0.92):
        b.add_box_bounds(post_x - 0.02, post_x + 0.02, -0.43, -0.39, COUNTER_TOP, 1.50, "Steel")
    b.add_box_bounds(-0.95, 0.95, -0.48, -0.42, 1.50, 1.80, "Cart_Green")
    b.add_box_bounds(-0.90, 0.90, -0.50, -0.48, 1.535, 1.765, "Cart_Yellow")

    # Abstract sign art: green copy bars, a red diamond emblem and an
    # Emissive_Sign light panel with red bars, plus a red corner stripe.
    face_y = -0.504
    b.add_rect_front(-0.82, -0.40, 1.68, 1.73, face_y, "Cart_Green")
    b.add_rect_front(-0.82, -0.55, 1.58, 1.63, face_y, "Cart_Green")
    b.add_poly_front([(-0.28, 1.65), (-0.18, 1.75), (-0.08, 1.65), (-0.18, 1.55)], face_y, "Cart_Red")
    b.add_rect_front(0.05, 0.82, 1.60, 1.70, face_y, "Emissive_Sign")
    b.add_rect_front(0.14, 0.44, 1.662, 1.690, face_y - 0.003, "Cart_Red")
    b.add_rect_front(0.14, 0.30, 1.616, 1.644, face_y - 0.003, "Cart_Red")
    b.add_rect_front(-0.30, 0.86, 1.752, 1.775, face_y - 0.002, "Cart_Green")
    return b


def build_bulbs():
    b = MeshBuilder("PaanCart_Bulbs")
    for bulb_x in (-0.72, -0.36, 0.0, 0.36, 0.72):
        b.add_cylinder((bulb_x, -0.525, 1.50), (bulb_x, -0.525, 1.425), 0.007, 0.007, 4,
                       "Steel_Dark", cap1=False, cap2=False)
        b.add_diamond((bulb_x, -0.525, 1.40), 0.038, 0.055, 6, "Emissive_Bulb")
    return b


def main():
    reset_scene()
    create_materials()
    builders = [
        build_body(),
        build_wheels(),
        build_case(),
        build_jars(),
        build_umbrella(),
        build_sign(),
        build_bulbs(),
    ]
    objects = build_objects(builders)
    print_summary(STEM, objects, builders)

    glb_path, blend_path = export_prop(STEM, objects)
    print("GLB_WRITTEN", glb_path)
    print("BLEND_WRITTEN", blend_path)

    render_preview(
        STEM,
        camera_location=(2.75, -4.45, 2.30),
        target=(0.0, -0.02, 1.12),
        lens=45.0,
        ground_hex="#C8BFAE",
        background_rgb=(0.34, 0.48, 0.64),
        ground_size=30.0,
    )
    print("BUILD_OK", STEM)


if __name__ == "__main__":
    main()
