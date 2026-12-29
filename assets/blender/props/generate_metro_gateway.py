"""Generate the Sector 18 style elevated-metro gateway prop (hero prop).

Run headless from the repository root:
  blender --background --factory-startup --python-exit-code 1 \
      --python assets/blender/props/generate_metro_gateway.py

Model space: metres, ground at Z=0, Blender front along -Y (exported glTF +Z).
The entrance block is 8 m wide x 6 m deep, the canopy projects 2 m forward and
the sign pylon sits 0.30 m clear of the +X side. Overall bounds are
10.5 x 8.2 x 5.0 m with the origin at the centre of the overall ground
footprint.
"""

import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy  # noqa: E402

from prop_common import (  # noqa: E402
    MeshBuilder, build_objects, export_prop, make_material, print_summary,
    render_preview, reset_scene,
)

STEM = "metro_gateway"
GLB_PATH = None
BLEND_PATH = None


def create_materials():
    make_material("Cream_Panel", "#E7DDC7", roughness=0.78)
    make_material("Cream_Trim", "#F4EEDF", roughness=0.62)
    make_material("Deep_Blue", "#133C6D", roughness=0.5)
    make_material("Blue_Accent", "#2B6CB0", roughness=0.45)
    make_material("Accent_Saffron", "#E79A32", roughness=0.5)
    make_material("Steel_Galvanized", "#8E9CA8", roughness=0.38, metallic=0.65)
    make_material("Steel_Dark", "#3C4956", roughness=0.45, metallic=0.55)
    make_material("Glass_Dark", "#18374D", roughness=0.12, metallic=0.25)
    make_material("Concrete_Plinth", "#B5AFA2", roughness=0.9)
    make_material("Stone_Step", "#D6CEBD", roughness=0.85)
    make_material("Emissive_CanopyLights", "#FFE0A0", roughness=0.4,
                  emission_hex="#FFD27A", emission_strength=5.0)
    make_material("Emissive_FasciaStrip", "#FFC574", roughness=0.4,
                  emission_hex="#FFA94A", emission_strength=4.0)
    make_material("Emissive_NameLightbox", "#FFF0D2", roughness=0.4,
                  emission_hex="#FFE1A8", emission_strength=3.0)
    make_material("Emissive_PlatformGlow", "#FFE6B8", roughness=0.4,
                  emission_hex="#FFD590", emission_strength=4.0)


def build_shell():
    shell = MeshBuilder("Gateway_Shell")

    # Concrete plinths under the cream panels.
    shell.add_box_bounds(-5.00, -0.65, -2.06, -1.68, 0.00, 0.35, "Concrete_Plinth")
    shell.add_box_bounds(2.15, 3.00, -2.06, -1.68, 0.00, 0.35, "Concrete_Plinth")
    shell.add_box_bounds(-5.04, -4.66, -1.70, 4.04, 0.00, 0.35, "Concrete_Plinth")
    shell.add_box_bounds(2.64, 3.04, -1.70, 4.04, 0.00, 0.35, "Concrete_Plinth")

    # Front wall of the left wing, framed around a three-pane dark-glass window.
    shell.add_box_bounds(-5.00, -0.65, -2.00, -1.70, 0.35, 1.05, "Cream_Panel")
    shell.add_box_bounds(-5.00, -0.65, -2.00, -1.70, 3.35, 4.20, "Cream_Panel")
    shell.add_box_bounds(-5.00, -4.55, -2.00, -1.70, 1.05, 3.35, "Cream_Panel")
    shell.add_box_bounds(-1.15, -0.65, -2.00, -1.70, 1.05, 3.35, "Cream_Panel")
    shell.add_box_bounds(-4.60, -1.10, -1.99, -1.86, 1.05, 1.13, "Cream_Trim")
    shell.add_box_bounds(-4.60, -1.10, -1.99, -1.86, 3.27, 3.35, "Cream_Trim")
    for mullion_x in (-3.4167, -2.2833):
        shell.add_box_bounds(mullion_x - 0.035, mullion_x + 0.035,
                             -1.99, -1.86, 1.13, 3.27, "Cream_Trim")

    # Front pier on the stair side of the opening.
    shell.add_box_bounds(2.15, 3.00, -2.00, -1.70, 0.35, 4.20, "Cream_Panel")

    # Thin deep-blue reveal strips on the front panels.
    shell.add_box_bounds(-4.94, -0.71, -2.018, -2.00, 0.56, 0.66, "Deep_Blue")
    shell.add_box_bounds(2.21, 2.94, -2.018, -2.00, 0.56, 0.66, "Deep_Blue")

    # Outer walls, stairwell wall, solid right wall and back wall.
    shell.add_box_bounds(-5.00, -4.65, -1.70, 4.00, 0.35, 4.20, "Cream_Panel")
    shell.add_box_bounds(-0.90, -0.65, -1.70, 4.00, 0.00, 4.20, "Cream_Panel")
    shell.add_box_bounds(2.15, 3.00, -1.70, 4.00, 0.35, 4.20, "Cream_Panel")
    shell.add_box_bounds(-5.00, 3.00, 3.70, 4.00, 0.35, 4.20, "Cream_Panel")

    # Cream window surrounds on the visible +X side wall. The glass panes sit
    # in the gaps between these rails and posts.
    shell.add_box_bounds(3.00, 3.06, -1.28, 1.53, 1.04, 1.12, "Cream_Trim")
    shell.add_box_bounds(3.00, 3.06, -1.28, 1.53, 3.20, 3.28, "Cream_Trim")
    shell.add_box_bounds(3.00, 3.06, -1.28, -1.20, 1.12, 3.20, "Cream_Trim")
    shell.add_box_bounds(3.00, 3.06, 1.45, 1.53, 1.12, 3.20, "Cream_Trim")
    shell.add_box_bounds(3.00, 3.06, 0.06, 0.19, 1.12, 3.20, "Cream_Trim")
    return shell


def build_glazing():
    glazing = MeshBuilder("Gateway_Glazing")
    # Front ticket-hall window.
    glazing.add_box_bounds(-4.55, -1.15, -1.90, -1.80, 1.05, 3.35, "Glass_Dark")
    # Two tall side panes on the +X wall.
    glazing.add_box_bounds(3.00, 3.04, -1.20, 0.00, 1.12, 3.20, "Glass_Dark")
    glazing.add_box_bounds(3.00, 3.04, 0.25, 1.45, 1.12, 3.20, "Glass_Dark")
    # Rear platform portal glass inside the deep-blue frame on the back wall.
    glazing.add_box_bounds(-0.22, 1.72, 3.64, 3.70, 2.73, 3.88, "Glass_Dark")
    return glazing


def build_stairs():
    stairs = MeshBuilder("Gateway_Stairs")
    rise, run = 0.28, 0.55
    stair_x0, stair_x1 = -0.61, 2.11
    for index in range(9):
        y0 = -2.20 + index * run
        y1 = y0 + run
        z_top = (index + 1) * rise
        stairs.add_box_bounds(stair_x0, stair_x1, y0, y1, 0.0, z_top, "Stone_Step")
    # Upper landing, 2.52 m above the pavement, flush with the top step.
    stairs.add_box_bounds(-0.65, 2.15, 2.75, 4.00, 0.0, 2.52, "Stone_Step")

    # Platform portal frame on the interior face of the back wall.
    stairs.add_box_bounds(-0.40, 1.90, 3.64, 3.70, 3.88, 4.05, "Deep_Blue")
    stairs.add_box_bounds(-0.40, 1.90, 3.64, 3.70, 2.55, 2.73, "Deep_Blue")
    stairs.add_box_bounds(-0.40, -0.22, 3.64, 3.70, 2.73, 3.88, "Deep_Blue")
    stairs.add_box_bounds(1.72, 1.90, 3.64, 3.70, 2.73, 3.88, "Deep_Blue")
    stairs.add_box_bounds(-0.02, 1.52, 3.595, 3.65, 3.72, 3.81, "Emissive_PlatformGlow")

    # Wall-mounted steel handrail alongside the left edge of the flight.
    rail_x = -0.56
    p1 = (rail_x, -2.00, 1.10)
    p2 = (rail_x, 3.30, 3.45)
    stairs.add_beam(p1, p2, 0.05, 0.05, "Steel_Dark")
    for bracket_y in (-1.55, -0.15, 1.25, 2.65):
        rail_z = 1.10 + (bracket_y + 2.00) * (3.45 - 1.10) / (3.30 + 2.00)
        stairs.add_beam((-0.66, bracket_y, rail_z), (-0.54, bracket_y, rail_z),
                        0.035, 0.035, "Steel_Dark")
    return stairs


def build_fascia():
    fascia = MeshBuilder("Gateway_Fascia")
    # Deep-blue fascia band wrapping the top of the 8 x 6 m block.
    fascia.add_box_bounds(-5.06, 3.06, -2.08, 4.08, 4.20, 4.94, "Deep_Blue")
    fascia.add_box_bounds(-5.10, 3.10, -2.10, 4.10, 4.94, 5.00, "Cream_Trim")

    # Illuminated fascia strip just below the station-name panel.
    fascia.add_box_bounds(-4.78, 2.70, -2.15, -2.08, 4.23, 4.31, "Emissive_FasciaStrip")

    # Station-name lightbox panel and abstract bilingual placeholder marks
    # (rectangular glyph-like blocks, deliberately not readable text).
    fascia.add_box_bounds(-3.65, 1.65, -2.14, -2.08, 4.39, 4.84, "Cream_Trim")
    mark_y = -2.146
    for x0, x1 in ((-3.20, -2.42), (-2.28, -1.66), (-1.52, -1.10)):
        fascia.add_rect_front(x0, x1, 4.63, 4.76, mark_y, "Deep_Blue")
    for x0, x1 in ((-3.20, -2.72), (-2.58, -2.02), (-1.88, -1.30)):
        fascia.add_rect_front(x0, x1, 4.48, 4.55, mark_y, "Blue_Accent")
    fascia.add_rect_front(-0.86, -0.78, 4.46, 4.78, mark_y, "Accent_Saffron")
    for x0, x1 in ((-0.55, -0.05), (0.08, 0.48), (0.62, 1.05), (1.18, 1.42)):
        fascia.add_rect_front(x0, x1, 4.63, 4.74, mark_y, "Deep_Blue")
    for x0, x1 in ((-0.55, -0.20), (0.08, 0.42), (0.62, 0.95)):
        fascia.add_rect_front(x0, x1, 4.49, 4.56, mark_y, "Blue_Accent")
    return fascia


def build_canopy():
    canopy = MeshBuilder("Gateway_Canopy")
    canopy.add_box_bounds(-5.02, 3.02, -4.00, -1.95, 4.06, 4.22, "Steel_Galvanized")
    canopy.add_box_bounds(-5.06, 3.06, -4.10, -4.00, 4.02, 4.25, "Deep_Blue")
    for beam_x in (-4.55, -0.95, 2.55):
        canopy.add_box_bounds(beam_x - 0.045, beam_x + 0.045, -3.92, -2.00,
                              3.94, 4.06, "Steel_Dark")
    for light_x in (-3.55, -1.95, -0.15, 1.65):
        canopy.add_box_bounds(light_x - 0.575, light_x + 0.575, -3.19, -2.91,
                              4.01, 4.06, "Emissive_CanopyLights")
    return canopy


def build_columns():
    columns = MeshBuilder("Gateway_Columns")
    for column_x in (-4.55, -0.95, 2.55):
        columns.add_cylinder((column_x, -3.50, 0.42), (column_x, -3.50, 3.98),
                             0.135, 0.135, 8, "Steel_Galvanized",
                             cap1=False, cap2=False)
        columns.add_box((column_x, -3.50, 0.21), (0.38, 0.38, 0.42), "Deep_Blue")
        columns.add_box((column_x, -3.50, 3.98), (0.34, 0.34, 0.12), "Steel_Dark")
    return columns


def build_pylon():
    pylon = MeshBuilder("Gateway_SignPylon")
    # 2.0 m wide x 5.0 m tall monolith beside the entrance block.
    pylon.add_box_bounds(3.15, 5.05, 0.25, 1.05, 0.00, 0.32, "Concrete_Plinth")
    pylon.add_box_bounds(3.16, 5.04, 0.36, 0.94, 0.32, 4.94, "Deep_Blue")
    pylon.add_box_bounds(3.10, 3.20, 0.33, 0.97, 0.32, 4.94, "Accent_Saffron")
    pylon.add_box_bounds(5.00, 5.10, 0.33, 0.97, 0.32, 4.94, "Cream_Trim")
    pylon.add_box_bounds(3.10, 5.10, 0.31, 0.99, 4.94, 5.00, "Deep_Blue")

    # Double-sided warm name lightbox near the top.
    pylon.add_box_bounds(3.32, 4.88, 0.28, 0.36, 2.75, 4.72, "Emissive_NameLightbox")
    pylon.add_box_bounds(3.32, 4.88, 0.94, 1.02, 2.75, 4.72, "Emissive_NameLightbox")

    # Front lightbox marks: enlarged abstract bilingual placeholder blocks.
    mark_y = 0.274
    for box in ((3.56, 4.02, 4.36, 4.52), (4.12, 4.62, 4.36, 4.52),
                (3.56, 3.82, 4.16, 4.30), (3.94, 4.30, 4.16, 4.30),
                (4.42, 4.62, 4.16, 4.30)):
        pylon.add_rect_front(box[0], box[1], box[2], box[3], mark_y, "Deep_Blue")
    pylon.add_rect_front(3.56, 4.62, 3.99, 4.045, mark_y, "Accent_Saffron")
    for box in ((3.56, 4.10, 3.72, 3.84), (4.18, 4.44, 3.72, 3.84),
                (4.50, 4.62, 3.72, 3.84), (3.56, 4.38, 3.55, 3.62)):
        pylon.add_rect_front(box[0], box[1], box[2], box[3], mark_y, "Blue_Accent")
    # Back face gets two simple accent bars so the far side reads as finished.
    pylon.add_rect_back(3.56, 4.62, 3.95, 4.08, 1.026, "Deep_Blue")
    pylon.add_rect_back(3.56, 4.20, 3.74, 3.83, 1.026, "Blue_Accent")

    # Lower cream information panel with route-style blocks.
    pylon.add_box_bounds(3.34, 4.86, 0.30, 0.36, 0.65, 2.35, "Cream_Trim")
    info_y = 0.294
    for x0, x1 in ((3.52, 3.72), (3.92, 4.12), (4.32, 4.52)):
        pylon.add_rect_front(x0, x1, 1.82, 2.02, info_y, "Deep_Blue")
    for x0, x1 in ((3.52, 4.08), (4.20, 4.62)):
        pylon.add_rect_front(x0, x1, 1.56, 1.67, info_y, "Blue_Accent")
    pylon.add_rect_front(3.52, 4.34, 1.36, 1.44, info_y, "Accent_Saffron")
    return pylon


def main():
    global GLB_PATH, BLEND_PATH
    reset_scene()
    create_materials()

    builders = [
        build_shell(),
        build_glazing(),
        build_stairs(),
        build_fascia(),
        build_canopy(),
        build_columns(),
        build_pylon(),
    ]
    # Open a 0.30 m gap between the entrance block and the sign pylon while
    # keeping the overall footprint centred on the origin.
    for builder in builders[:-1]:
        builder.translate(-0.15, 0.0, 0.0)
    builders[-1].translate(0.15, 0.0, 0.0)

    objects = build_objects(builders)
    print_summary(STEM, objects, builders)

    GLB_PATH, BLEND_PATH = export_prop(STEM, objects)
    print("GLB_WRITTEN", GLB_PATH)
    print("BLEND_WRITTEN", BLEND_PATH)

    render_preview(
        STEM,
        camera_location=(11.5, -18.0, 3.1),
        target=(0.0, -0.1, 2.50),
        lens=50.0,
        ground_hex="#C9C4B8",
        background_rgb=(0.33, 0.45, 0.61),
        ground_size=70.0,
    )


if __name__ == "__main__":
    main()
