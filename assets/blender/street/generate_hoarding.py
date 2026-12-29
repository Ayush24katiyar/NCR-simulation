"""Generate a roadside hoarding / billboard with an original geometric poster.

Run headless from the repository root:
  blender --background --factory-startup --python-exit-code 1 \
      --python assets/blender/street/generate_hoarding.py

Model space: metres, ground at Z=0, Blender front along -Y (exported glTF +Z).
The 7.0 x 3.5 m panel spans Z 4.00-7.50 m and sits in a steel frame with a
0.08 m lip; two 8-sided steel posts on concrete footings stand 0.44 m behind
the frame plane (Blender Y=+0.44), bolted to the frame back. Four floodlights
hang from the bottom rail and aim up at the poster. The origin is the ground
midpoint between the two posts. Poster artwork is original abstract geometric
public-interest art (sun, tree, hills, skyline, copy bars - no text or logos).
"""

import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from mathutils import Euler, Vector

from street_common import (  # noqa: E402
    MeshBuilder, build_objects, export_prop, make_material, print_summary,
    render_preview, reset_scene,
)

STEM = "hoarding"
PANEL_HALF_W = 3.5
PANEL_Z0, PANEL_Z1 = 4.0, 7.5
PANEL_Y0, PANEL_Y1 = -0.06, 0.04
FRAME_Y0, FRAME_Y1 = -0.16, 0.26
POST_X = 2.55
POST_Y = 0.44
POST_RADIUS = 0.15
FLOODLIGHT_XS = (-2.4, -0.8, 0.8, 2.4)


def create_materials():
    make_material("Frame_Steel", "#6A7680", roughness=0.45, metallic=0.55)
    make_material("Frame_Steel_Dark", "#343D44", roughness=0.50, metallic=0.50)
    make_material("Concrete_Footing", "#ADA9A1", roughness=0.90)
    make_material("Poster_Cream", "#F3EAD6", roughness=0.70)
    make_material("Poster_Navy", "#1E3A55", roughness=0.62)
    make_material("Poster_Teal", "#2B7C86", roughness=0.62)
    make_material("Poster_Green", "#3F9164", roughness=0.62)
    make_material("Poster_Saffron", "#EFA13A", roughness=0.60)
    make_material("Poster_Terracotta", "#D27449", roughness=0.62)
    make_material("Poster_Sky", "#A9D3D6", roughness=0.70)
    make_material("Emissive_Poster", "#FFE08A", roughness=0.45,
                  emission_hex="#FFC24D", emission_strength=1.8)
    make_material("Emissive_Lamp", "#FFF2CC", roughness=0.35,
                  emission_hex="#FFD27A", emission_strength=6.0)


def build_posts():
    b = MeshBuilder("Hoarding_Posts")
    for px in (-POST_X, POST_X):
        # Concrete pad, steel base plate, 8-sided steel post.
        b.add_box_bounds(px - 0.31, px + 0.31, POST_Y - 0.31, POST_Y + 0.31, 0.0, 0.30, "Concrete_Footing")
        b.add_box_bounds(px - 0.21, px + 0.21, POST_Y - 0.21, POST_Y + 0.21, 0.30, 0.36, "Frame_Steel_Dark")
        b.add_cylinder((px, POST_Y, 0.36), (px, POST_Y, 7.25), POST_RADIUS, POST_RADIUS, 8, "Frame_Steel")
        # Two bolted brackets tying the post to the back of the frame.
        for bz in (4.65, 6.95):
            b.add_box_bounds(px - 0.07, px + 0.07, 0.22, POST_Y + 0.04, bz - 0.10, bz + 0.10,
                             "Frame_Steel_Dark")
    return b


def build_billboard():
    b = MeshBuilder("Hoarding_Billboard")
    # Panel backing and the 0.08 m proud frame lip around the 7.0 x 3.5 m panel.
    b.add_box_bounds(-PANEL_HALF_W, PANEL_HALF_W, PANEL_Y0, PANEL_Y1, PANEL_Z0, PANEL_Z1, "Frame_Steel_Dark")
    lip = 0.08
    b.add_box_bounds(-PANEL_HALF_W - lip, PANEL_HALF_W + lip, FRAME_Y0, FRAME_Y1,
                     PANEL_Z1, PANEL_Z1 + lip, "Frame_Steel")
    b.add_box_bounds(-PANEL_HALF_W - lip, PANEL_HALF_W + lip, FRAME_Y0, FRAME_Y1,
                     PANEL_Z0 - lip, PANEL_Z0, "Frame_Steel")
    b.add_box_bounds(-PANEL_HALF_W - lip, -PANEL_HALF_W, FRAME_Y0, FRAME_Y1,
                     PANEL_Z0, PANEL_Z1, "Frame_Steel")
    b.add_box_bounds(PANEL_HALF_W, PANEL_HALF_W + lip, FRAME_Y0, FRAME_Y1,
                     PANEL_Z0, PANEL_Z1, "Frame_Steel")

    # Back stiffener grid between the panel and the frame's rear face.
    for rx in (-1.40, 1.40):
        b.add_box_bounds(rx - 0.05, rx + 0.05, PANEL_Y1, PANEL_Y1 + 0.14, PANEL_Z0 + 0.10, PANEL_Z1 - 0.10,
                         "Frame_Steel")
    for rz in (4.90, 6.60):
        b.add_box_bounds(-PANEL_HALF_W + 0.08, PANEL_HALF_W - 0.08, PANEL_Y1, PANEL_Y1 + 0.12,
                         rz - 0.05, rz + 0.05, "Frame_Steel")

    # Four floodlights on short arms under the bottom rail, each tilted 50 deg
    # up toward the poster face with an emissive lens quad.
    tilt = Euler((-math.radians(50.0), 0.0, 0.0), "XYZ")
    axis_z = tilt.to_matrix() @ Vector((0.0, 0.0, 1.0))
    for fx in FLOODLIGHT_XS:
        b.add_box_bounds(fx - 0.04, fx + 0.04, -0.44, -0.10, 3.82, 3.92, "Frame_Steel_Dark")
        centre = Vector((fx, -0.48, 3.85))
        b.add_box(tuple(centre), (0.34, 0.26, 0.12), "Frame_Steel_Dark", rot=tuple(tilt))
        lens_centre = centre + axis_z * 0.063
        local = ((-0.13, -0.08, 0.0), (0.13, -0.08, 0.0), (0.13, 0.08, 0.0), (-0.13, 0.08, 0.0))
        points = [tuple(lens_centre + tilt.to_matrix() @ Vector(corner)) for corner in local]
        b.add_quad(*points, "Emissive_Lamp")
    return b


def build_poster():
    b = MeshBuilder("Hoarding_Poster")

    def poly(points_xz, y, mat):
        # Ensure CCW in (x, z) so every flat art piece faces -Y (front).
        area = 0.0
        for i in range(len(points_xz)):
            x0, z0 = points_xz[i]
            x1, z1 = points_xz[(i + 1) % len(points_xz)]
            area += x0 * z1 - x1 * z0
        if area < 0.0:
            points_xz = list(reversed(points_xz))
        b.add_poly_front(points_xz, y, mat)

    def rect(x0, x1, z0, z1, y, mat):
        b.add_rect_front(x0, x1, z0, z1, y, mat)

    def octagon(cx, cz, radius, y, mat, sides=10):
        pts = [(cx + radius * math.cos(2 * math.pi * i / sides + math.pi / sides),
                cz + radius * math.sin(2 * math.pi * i / sides + math.pi / sides)) for i in range(sides)]
        poly(pts, y, mat)

    L0 = PANEL_Y0 - 0.008   # poster sheet
    L1 = PANEL_Y0 - 0.011   # fields
    L2 = PANEL_Y0 - 0.014   # large shapes
    L3 = PANEL_Y0 - 0.017   # detail shapes
    L4 = PANEL_Y0 - 0.020   # top details

    # Poster sheet, then sky field and navy footer band.
    rect(-3.5, 3.5, 4.0, 7.5, L0, "Poster_Cream")
    rect(-3.5, 3.5, 4.95, 7.5, L1, "Poster_Sky")
    rect(-3.5, 3.5, 4.0, 4.42, L1, "Poster_Navy")

    # Footer copy bars and a small saffron block (abstract, no lettering).
    for x0, x1 in ((-3.02, -2.05), (-1.80, -0.90), (-0.65, 0.25), (0.55, 2.20)):
        rect(x0, x1, 4.15, 4.27, L2, "Poster_Cream")
    rect(2.55, 2.95, 4.10, 4.32, L2, "Poster_Saffron")

    # Sun with an emissive core and two rays on the left.
    octagon(-2.05, 6.35, 0.62, L2, "Poster_Saffron")
    octagon(-2.05, 6.35, 0.36, L3, "Emissive_Poster")
    rect(-1.16, -0.78, 6.29, 6.41, L3, "Poster_Saffron")
    rect(-2.11, -1.99, 7.16, 7.42, L3, "Poster_Saffron")

    # Cloud bars.
    rect(-1.15, 0.25, 6.98, 7.10, L2, "Poster_Cream")
    rect(-0.85, -0.10, 7.12, 7.22, L2, "Poster_Cream")
    rect(1.35, 2.55, 6.86, 6.98, L2, "Poster_Cream")
    rect(1.65, 2.25, 7.00, 7.10, L2, "Poster_Cream")

    # Leaf / kite motif high in the sky.
    poly([(0.35, 7.28), (0.62, 6.84), (0.35, 6.42), (0.08, 6.84)], L2, "Poster_Green")

    # Rolling hills above the footer.
    poly([(-3.5, 4.42), (-1.15, 4.42), (-2.55, 5.30), (-3.5, 5.05)], L2, "Poster_Green")
    poly([(0.40, 4.42), (3.5, 4.42), (3.5, 4.95), (1.90, 5.20)], L2, "Poster_Teal")

    # Tiered tree trunk and canopy (left of centre).
    rect(-1.03, -0.87, 4.42, 5.42, L2, "Poster_Navy")
    poly([(-0.95, 6.42), (-0.46, 5.84), (-1.44, 5.84)], L3, "Poster_Green")
    poly([(-0.95, 6.12), (-0.34, 5.44), (-1.56, 5.44)], L3, "Poster_Green")
    poly([(-0.95, 5.74), (-0.26, 5.02), (-1.64, 5.02)], L3, "Poster_Teal")

    # Skyline blocks with cream windows (right side).
    buildings = (
        (0.35, 0.95, 4.62, 5.70, "Poster_Navy"),
        (1.02, 1.50, 4.62, 6.35, "Poster_Teal"),
        (1.57, 2.25, 4.62, 5.40, "Poster_Terracotta"),
        (2.32, 2.78, 4.62, 6.05, "Poster_Navy"),
        (2.85, 3.28, 4.62, 5.25, "Poster_Teal"),
    )
    for x0, x1, z0, z1, mat in buildings:
        rect(x0, x1, z0, z1, L3, mat)
    for x0, x1, z0, z1 in ((0.55, 0.69, 5.25, 5.40),
                           (1.16, 1.30, 5.55, 5.71), (1.16, 1.30, 5.95, 6.11),
                           (2.46, 2.60, 5.35, 5.50), (2.46, 2.60, 5.72, 5.87)):
        rect(x0, x1, z0, z1, L4, "Poster_Cream")
    return b


def main():
    reset_scene()
    create_materials()
    builders = [
        build_posts(),
        build_billboard(),
        build_poster(),
    ]
    objects = build_objects(builders)
    print_summary(STEM, objects, builders)

    glb_path, blend_path = export_prop(STEM, objects)
    print("GLB_WRITTEN", glb_path)
    print("BLEND_WRITTEN", blend_path)

    render_preview(
        STEM,
        camera_location=(4.5, -12.5, 5.0),
        target=(0.0, 0.05, 3.95),
        lens=40.0,
        ground_hex="#BDB8AD",
        background_rgb=(0.34, 0.47, 0.62),
        ground_size=60.0,
    )
    print("BUILD_OK", STEM)


if __name__ == "__main__":
    main()
