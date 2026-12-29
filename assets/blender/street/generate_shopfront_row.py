"""Generate the generic Indian high-street shopfront row (12 m x 4 m x 4.2 m).

Run headless from the repository root:
  blender --background --factory-startup --python-exit-code 1 \
      --python assets/blender/street/generate_shopfront_row.py

Model space: metres, ground at Z=0, Blender front along -Y (exported glTF +Z).
Four 2.5 m shutter bays (two closed, two half-drawn) sit between plaster
columns; three striped awnings project 1.2 m to the footprint front edge
(Blender Y=-2.0 / glTF Z=+2.0). Origin is the ground centre of the 12 x 4 m
footprint. The roof tank and vent pipe are hinted behind the 4.2 m parapet.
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

STEM = "shopfront_row"
BAY_CENTRES = (-4.5, -1.5, 1.5, 4.5)
HALF_WIDTH = 6.0
FRONT_Y = -0.80      # facade plane
BACK_Y = 2.00
PARAPET_Z = 4.20
ROOF_Z = 3.70
ENTABLATURE_Z0, ENTABLATURE_Z1 = 3.12, 3.30


def create_materials():
    make_material("Plaster", "#E3BE96", roughness=0.88)
    make_material("Plaster_Trim", "#F4E9D6", roughness=0.80)
    make_material("Plaster_Dark", "#B2634A", roughness=0.86)
    make_material("Plinth", "#6C6863", roughness=0.90)
    make_material("Shutter", "#75838D", roughness=0.55, metallic=0.35)
    make_material("Shutter_Dark", "#4D5A63", roughness=0.60, metallic=0.30)
    make_material("Metal", "#3B454D", roughness=0.50, metallic=0.55)
    make_material("Glass", "#24404E", roughness=0.14, metallic=0.20)
    make_material("Awning_Red", "#C63F34", roughness=0.85)
    make_material("Awning_Yellow", "#E5AD32", roughness=0.85)
    make_material("Awning_Green", "#2E8A62", roughness=0.85)
    make_material("Awning_Stripe", "#F5EAD4", roughness=0.85)
    make_material("Sign", "#1F4E79", roughness=0.60)
    make_material("Sign_Red", "#B63B31", roughness=0.60)
    make_material("Sign_Green", "#23734F", roughness=0.60)
    make_material("Sign_Cream", "#F6E9CD", roughness=0.60)
    make_material("Sign_Yellow", "#F0BE45", roughness=0.60)
    make_material("Ac_White", "#DDE1E0", roughness=0.55)
    make_material("Tank_Black", "#2B3136", roughness=0.65)
    make_material("Emissive_Sign", "#FFE7B4", roughness=0.45,
                  emission_hex="#FFC96A", emission_strength=3.0)
    make_material("Emissive_Tube", "#FFF3D6", roughness=0.40,
                  emission_hex="#FFE2A6", emission_strength=6.0)


def build_shell():
    shell = MeshBuilder("Shopfront_Shell")
    # Main plaster block: ground-floor shops + upper wall, flat roof at 3.70.
    shell.add_box_bounds(-HALF_WIDTH, HALF_WIDTH, FRONT_Y, BACK_Y, 0.0, ROOF_Z, "Plaster")

    # Roof parapet walls with a lighter coping band at 4.20.
    shell.add_box_bounds(-HALF_WIDTH, HALF_WIDTH, FRONT_Y, FRONT_Y + 0.18, ROOF_Z, 4.14, "Plaster")
    shell.add_box_bounds(-HALF_WIDTH, HALF_WIDTH, FRONT_Y, FRONT_Y + 0.22, 4.14, PARAPET_Z, "Plaster_Trim")
    shell.add_box_bounds(-HALF_WIDTH, -HALF_WIDTH + 0.18, FRONT_Y + 0.18, BACK_Y, ROOF_Z, 4.14, "Plaster")
    shell.add_box_bounds(-HALF_WIDTH, -HALF_WIDTH + 0.22, FRONT_Y, BACK_Y, 4.14, PARAPET_Z, "Plaster_Trim")
    shell.add_box_bounds(HALF_WIDTH - 0.18, HALF_WIDTH, FRONT_Y + 0.18, BACK_Y, ROOF_Z, 4.14, "Plaster")
    shell.add_box_bounds(HALF_WIDTH - 0.22, HALF_WIDTH, FRONT_Y, BACK_Y, 4.14, PARAPET_Z, "Plaster_Trim")
    shell.add_box_bounds(-HALF_WIDTH + 0.18, HALF_WIDTH - 0.18, BACK_Y - 0.18, BACK_Y, ROOF_Z, 4.14, "Plaster")
    shell.add_box_bounds(-HALF_WIDTH + 0.22, HALF_WIDTH - 0.22, BACK_Y - 0.22, BACK_Y, 4.14, PARAPET_Z, "Plaster_Trim")

    # Columns: three full internal columns plus two edge piers, each with a
    # stone plinth base and a light capital.
    internal = (-3.0, 0.0, 3.0)
    for cx in internal:
        shell.add_box_bounds(cx - 0.27, cx + 0.27, -1.16, FRONT_Y, 0.0, 0.45, "Plinth")
        shell.add_box_bounds(cx - 0.25, cx + 0.25, -1.12, FRONT_Y, 0.45, 2.96, "Plaster")
        shell.add_box_bounds(cx - 0.29, cx + 0.29, -1.16, FRONT_Y, 2.96, ENTABLATURE_Z0, "Plaster_Trim")
    for sign, edge in ((-1, -HALF_WIDTH), (1, HALF_WIDTH)):
        x0, x1 = sorted((edge, edge - sign * 0.25))
        shell.add_box_bounds(*sorted((edge, edge - sign * 0.28)), -1.16, FRONT_Y, 0.0, 0.45, "Plinth")
        shell.add_box_bounds(x0, x1, -1.12, FRONT_Y, 0.45, 2.96, "Plaster")
        shell.add_box_bounds(*sorted((edge, edge - sign * 0.29)), -1.16, FRONT_Y, 2.96, ENTABLATURE_Z0,
                             "Plaster_Trim")

    # Terracotta floor band tying the columns together above the shopfronts.
    shell.add_box_bounds(-HALF_WIDTH, HALF_WIDTH, -1.10, FRONT_Y, ENTABLATURE_Z0, ENTABLATURE_Z1, "Plaster_Dark")
    # Thin string-course under the parapet coping.
    shell.add_box_bounds(-HALF_WIDTH, HALF_WIDTH, -0.86, FRONT_Y, 3.66, 3.72, "Plaster_Trim")
    return shell


def _build_closed_bay(b, cx):
    x0, x1 = cx - 1.17, cx + 1.17
    b.add_box_bounds(x0, x1, -0.86, FRONT_Y, 0.06, 2.80, "Shutter")
    b.add_box_bounds(x0, x1, -0.90, -0.86, 0.06, 0.18, "Metal")
    for rib_z in (0.34, 0.76, 1.18, 1.60, 2.02, 2.44):
        b.add_box_bounds(x0, x1, -0.895, -0.86, rib_z - 0.025, rib_z + 0.025, "Shutter_Dark")


def _build_half_bay(b, cx, z_open):
    x0, x1 = cx - 1.17, cx + 1.17
    # Low stall riser, dark glazing with steel mullions, and the half-drawn shutter.
    b.add_box_bounds(x0, x1, -0.87, FRONT_Y, 0.0, 0.45, "Plinth")
    b.add_box_bounds(x0, x1, -0.84, FRONT_Y, 0.45, z_open, "Glass")
    b.add_box_bounds(x0, x1, -0.90, FRONT_Y, 0.45, 0.52, "Metal")
    for mullion_x in (cx - 0.40, cx + 0.40):
        b.add_box_bounds(mullion_x - 0.03, mullion_x + 0.03, -0.90, FRONT_Y, 0.52, z_open, "Metal")
    b.add_box_bounds(x0, x1, -0.90, -0.84, z_open, 2.80, "Shutter")
    b.add_box_bounds(x0, x1, -0.93, -0.84, z_open, z_open + 0.10, "Metal")
    rib_z = z_open + 0.40
    while rib_z < 2.72:
        b.add_box_bounds(x0, x1, -0.925, -0.90, rib_z - 0.025, rib_z + 0.025, "Shutter_Dark")
        rib_z += 0.42


def build_shutters():
    b = MeshBuilder("Shopfront_Shutters")
    for cx in BAY_CENTRES:
        # Guide rails and roller box shared by all four bays.
        b.add_box_bounds(cx - 1.25, cx - 1.17, -0.93, FRONT_Y, 0.05, 2.94, "Metal")
        b.add_box_bounds(cx + 1.17, cx + 1.25, -0.93, FRONT_Y, 0.05, 2.94, "Metal")
        b.add_box_bounds(cx - 1.25, cx + 1.25, -1.00, FRONT_Y, 2.80, 2.98, "Metal")

    _build_closed_bay(b, BAY_CENTRES[0])
    _build_half_bay(b, BAY_CENTRES[1], 1.45)
    _build_half_bay(b, BAY_CENTRES[2], 1.95)
    _build_closed_bay(b, BAY_CENTRES[3])

    # Linear LED tube under each roller box, on two small steel mounts.
    for cx in BAY_CENTRES:
        b.add_box_bounds(cx - 0.62, cx + 0.62, -1.04, -0.98, 2.82, 2.88, "Emissive_Tube")
        for mount_x in (cx - 0.70, cx + 0.62):
            b.add_box_bounds(mount_x, mount_x + 0.08, -1.03, -0.99, 2.80, 2.92, "Metal")
    return b


def build_awnings():
    b = MeshBuilder("Shopfront_Awnings")
    specs = ((BAY_CENTRES[0], "Awning_Red"),
             (BAY_CENTRES[1], "Awning_Yellow"),
             (BAY_CENTRES[3], "Awning_Green"))
    back_y, front_y = -0.82, -1.985
    back_z, front_z = 2.98, 2.58
    thickness = 0.03
    valance_drop = 0.22
    stripes = 6
    for cx, colour in specs:
        x0, x1 = cx - 1.30, cx + 1.30
        width = (x1 - x0) / stripes
        for i in range(stripes):
            xa, xb = x0 + i * width, x0 + (i + 1) * width
            mat = colour if i % 2 == 0 else "Awning_Stripe"
            # Sloping cloth top and underside.
            b.add_quad((xa, front_y, front_z), (xb, front_y, front_z),
                       (xb, back_y, back_z), (xa, back_y, back_z), mat)
            b.add_quad((xa, back_y, back_z - thickness), (xb, back_y, back_z - thickness),
                       (xb, front_y, front_z - thickness), (xa, front_y, front_z - thickness), mat)
            # Short top lip out to the valance, then front and back valance faces.
            b.add_quad((xa, front_y, front_z), (xa, -2.0, front_z),
                       (xb, -2.0, front_z), (xb, front_y, front_z), mat)
            b.add_quad((xa, -2.0, front_z - valance_drop), (xb, -2.0, front_z - valance_drop),
                       (xb, -2.0, front_z), (xa, -2.0, front_z), mat)
            b.add_quad((xb, front_y, front_z - valance_drop), (xa, front_y, front_z - valance_drop),
                       (xa, front_y, front_z), (xb, front_y, front_z), mat)
        # Front steel bar and two under-awning support arms.
        b.add_box_bounds(x0, x1, -1.97, -1.93, 2.53, 2.57, "Metal")
        for arm_x in (cx - 1.05, cx + 1.05):
            b.add_beam((arm_x, -0.82, 2.32), (arm_x, -1.94, 2.56), 0.04, 0.04, "Metal")
    return b


def _flat_sign(b, x0, x1, panel_mat, markings):
    """Wall sign: metal backing, coloured panel, then flat abstract markings."""
    b.add_box_bounds(x0 - 0.02, x1 + 0.02, -0.86, FRONT_Y, 3.14, 3.68, "Metal")
    b.add_box_bounds(x0, x1, -0.88, -0.86, 3.18, 3.64, panel_mat)
    face_y = -0.886
    for kind, xa, xb, za, zb, mat in markings:
        if kind == "rect":
            b.add_rect_front(xa, xb, za, zb, face_y, mat)
        elif kind == "diamond":
            cx, cz = (xa + xb) / 2, (za + zb) / 2
            rx, rz = (xb - xa) / 2, (zb - za) / 2
            b.add_poly_front([(cx, cz - rz), (cx + rx, cz), (cx, cz + rz), (cx - rx, cz)], face_y, mat)


def _projecting_sign(b, x, panel_mat, icon_mat):
    """Double-sided sign box projecting from a column, with abstract markings."""
    y0, y1 = -1.72, -1.02
    z0, z1 = 2.98, 3.72
    b.add_box_bounds(x - 0.07, x + 0.07, y0, y1, z0, z1, "Metal")
    for side in (-1, 1):
        px0, px1 = sorted((x + side * 0.07, x + side * 0.085))
        b.add_box_bounds(px0, px1, y0 + 0.04, y1 - 0.04, z0 + 0.04, z1 - 0.04, panel_mat)
        face_x = x + side * 0.093
        marks = (
            (y0 + 0.10, y0 + 0.28, 3.38, 3.56, icon_mat),
            (y0 + 0.34, y1 - 0.10, 3.46, 3.53, "Sign_Cream"),
            (y0 + 0.34, y1 - 0.22, 3.30, 3.37, "Sign_Cream"),
        )
        for ya, yb, za, zb, mat in marks:
            if side < 0:
                quad = ((face_x, yb, za), (face_x, ya, za), (face_x, ya, zb), (face_x, yb, zb))
            else:
                quad = ((face_x, ya, za), (face_x, yb, za), (face_x, yb, zb), (face_x, ya, zb))
            b.add_quad(*quad, mat)


def build_signs():
    b = MeshBuilder("Shopfront_Signs")
    # Wall signs. Bays 1 and 4 are narrower to leave room for the AC units.
    _flat_sign(b, -5.62, -4.62, "Sign", (
        ("rect", -5.52, -5.30, 3.30, 3.52, "Sign_Cream"),
        ("rect", -5.22, -4.74, 3.45, 3.52, "Sign_Cream"),
        ("rect", -5.22, -4.86, 3.30, 3.37, "Sign_Cream"),
        ("rect", -4.82, -4.72, 3.30, 3.40, "Sign_Yellow"),
    ))
    _flat_sign(b, -2.65, -0.35, "Sign_Red", (
        ("rect", -2.52, -1.72, 3.28, 3.54, "Emissive_Sign"),
        ("rect", -1.60, -0.48, 3.45, 3.52, "Sign_Cream"),
        ("rect", -1.60, -0.95, 3.30, 3.37, "Sign_Cream"),
        ("rect", -0.80, -0.48, 3.28, 3.40, "Sign_Cream"),
    ))
    _flat_sign(b, 0.35, 2.65, "Sign", (
        ("rect", 0.50, 0.78, 3.28, 3.56, "Sign_Cream"),
        ("rect", 0.92, 2.10, 3.46, 3.53, "Sign_Cream"),
        ("rect", 0.92, 1.55, 3.31, 3.38, "Sign_Cream"),
        ("rect", 1.70, 2.52, 3.28, 3.54, "Emissive_Sign"),
    ))
    _flat_sign(b, 4.62, 5.62, "Sign_Green", (
        ("diamond", 4.72, 5.00, 3.27, 3.55, "Sign_Cream"),
        ("rect", 5.08, 5.56, 3.45, 3.52, "Sign_Cream"),
        ("rect", 5.08, 5.36, 3.30, 3.37, "Sign_Cream"),
    ))

    # Three projecting sign boxes over the internal columns.
    _projecting_sign(b, -3.0, "Sign", "Sign_Cream")
    _projecting_sign(b, 0.0, "Sign_Red", "Emissive_Sign")
    _projecting_sign(b, 3.0, "Sign_Green", "Sign_Yellow")
    return b


def _add_octagon_front(b, cx, cz, radius, y, mat, sides=8):
    points = [(cx + radius * math.cos(math.pi / sides + 2 * math.pi * i / sides),
               cz + radius * math.sin(math.pi / sides + 2 * math.pi * i / sides)) for i in range(sides)]
    b.add_poly_front(points, y, mat)


def build_ac_units():
    b = MeshBuilder("Shopfront_AC")
    for cx in (-4.05, 4.05):
        b.add_box_bounds(cx - 0.43, cx + 0.43, -1.14, -0.82, 3.15, 3.57, "Ac_White")
        _add_octagon_front(b, cx - 0.18, 3.36, 0.155, -1.146, "Metal")
        for vent_z in (3.25, 3.32, 3.39, 3.46):
            b.add_box_bounds(cx + 0.04, cx + 0.36, -1.155, -1.14, vent_z, vent_z + 0.025, "Metal")
        for bx in (cx - 0.36, cx + 0.30):
            b.add_box_bounds(bx, bx + 0.06, -1.18, FRONT_Y, 3.09, 3.15, "Metal")
    return b


def build_roof():
    b = MeshBuilder("Shopfront_Roof")
    # Black water tank and vent pipe tucked behind the front parapet.
    tx, ty = -3.3, 0.95
    b.add_cylinder((tx, ty, ROOF_Z), (tx, ty, 4.12), 0.50, 0.50, 8, "Tank_Black", cap1=False, cap2=False)
    b.add_cylinder((tx, ty, 4.12), (tx, ty, 4.18), 0.54, 0.54, 8, "Tank_Black", cap1=False)
    b.add_cylinder((3.2, 1.0, ROOF_Z), (3.2, 1.0, 4.14), 0.055, 0.055, 4, "Metal")
    return b


def main():
    reset_scene()
    create_materials()
    builders = [
        build_shell(),
        build_shutters(),
        build_awnings(),
        build_signs(),
        build_ac_units(),
        build_roof(),
    ]
    objects = build_objects(builders)
    print_summary(STEM, objects, builders)

    glb_path, blend_path = export_prop(STEM, objects)
    print("GLB_WRITTEN", glb_path)
    print("BLEND_WRITTEN", blend_path)

    render_preview(
        STEM,
        camera_location=(9.4, -13.8, 5.3),
        target=(0.0, -0.15, 2.05),
        lens=42.0,
        ground_hex="#BDB8AD",
        background_rgb=(0.34, 0.47, 0.62),
        ground_size=60.0,
    )
    print("BUILD_OK", STEM)


if __name__ == "__main__":
    main()
