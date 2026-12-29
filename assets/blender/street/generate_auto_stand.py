"""Generate the auto / e-rickshaw stand furniture (9 m x 2.5 m bay, 2.4 m high).

Run headless from the repository root:
  blender --background --factory-startup --python-exit-code 1 \
      --python assets/blender/street/generate_auto_stand.py

Model space: metres, ground at Z=0, Blender front along -Y (exported glTF +Z).
Two steel posts carry a 9 m roof sign board at 2.40 m with a yellow/black
checker band and abstract sign blocks; a 3 m slatted bench sits under the
board and three yellow/black bollards guard the front bay line. Origin is the
ground centre of the 9.0 x 2.5 m bay footprint.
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

STEM = "auto_stand"
BOARD_X = 4.50
BOARD_Z0, BOARD_Z1 = 1.55, 2.40
BOARD_Y = 1.08
BOARD_HALF_DEPTH = 0.17
POST_X = 3.90
BENCH_X = 1.50
BOLLARD_XS = (-3.8, 0.0, 3.8)
BOLLARD_Y = -1.00


def create_materials():
    make_material("Steel_Paint", "#2E5C61", roughness=0.55, metallic=0.45)
    make_material("Metal", "#46525C", roughness=0.50, metallic=0.55)
    make_material("Sign_Black", "#22272C", roughness=0.62)
    make_material("Sign_Yellow", "#F2B824", roughness=0.58)
    make_material("Bench_Wood", "#C58B3C", roughness=0.78)
    make_material("Emissive_Sign", "#FFE8B0", roughness=0.45,
                  emission_hex="#FFC55A", emission_strength=4.0)


def build_gantry():
    b = MeshBuilder("AutoStand_Gantry")
    yf = BOARD_Y - BOARD_HALF_DEPTH      # board front face (Blender -Y)
    yb = BOARD_Y + BOARD_HALF_DEPTH      # board back face

    # Roof sign board carried on two painted steel posts with base plates
    # and knee braces.
    b.add_box_bounds(-BOARD_X, BOARD_X, yf, yb, BOARD_Z0, BOARD_Z1, "Sign_Black")
    for post_x in (-POST_X, POST_X):
        b.add_box_bounds(post_x - 0.07, post_x + 0.07, BOARD_Y - 0.07, BOARD_Y + 0.07,
                         0.06, BOARD_Z0, "Steel_Paint")
        b.add_box_bounds(post_x - 0.15, post_x + 0.15, BOARD_Y - 0.15, BOARD_Y + 0.15,
                         0.0, 0.06, "Metal")
    b.add_beam((POST_X - 0.05, BOARD_Y, 1.10), (POST_X - 0.42, BOARD_Y, BOARD_Z0), 0.05, 0.05,
               "Steel_Paint")
    b.add_beam((-POST_X + 0.05, BOARD_Y, 1.10), (-POST_X + 0.42, BOARD_Y, BOARD_Z0), 0.05, 0.05,
               "Steel_Paint")

    # Front face: two-row yellow/black checker band (17 x 0.50 m columns).
    gy_front = yf - 0.006
    cols, cell_w, cell_h = 17, 0.50, 0.20
    band_x0, band_z0 = -cols * cell_w / 2, BOARD_Z0 + 0.05
    for row in range(2):
        for col in range(cols):
            xa = band_x0 + col * cell_w
            za = band_z0 + row * cell_h
            mat = "Sign_Yellow" if (col + row) % 2 == 0 else "Sign_Black"
            b.add_rect_front(xa, xa + cell_w, za, za + cell_h, gy_front, mat)

    # Title band above the checker: yellow field, Emissive_Sign lightbox and
    # abstract blocks/bars standing in for lettering.
    b.add_rect_front(-4.25, 4.25, 2.04, 2.30, gy_front, "Sign_Yellow")
    for x0, x1, mat in ((-4.08, -3.78, "Sign_Black"), (-0.72, -0.42, "Sign_Black"),
                        (0.62, 0.92, "Sign_Black"), (2.15, 2.45, "Sign_Black")):
        b.add_rect_front(x0, x1, 2.09, 2.25, gy_front - 0.004, mat)
    for xa, xb, za, zb in ((-3.58, -2.45, 2.19, 2.25), (-3.58, -2.90, 2.09, 2.15),
                           (-0.18, 0.42, 2.19, 2.25), (-0.18, 0.12, 2.09, 2.15),
                           (1.14, 1.95, 2.19, 2.25), (1.14, 1.60, 2.09, 2.15),
                           (2.68, 3.75, 2.19, 2.25), (2.68, 3.25, 2.09, 2.15)):
        b.add_rect_front(xa, xb, za, zb, gy_front - 0.004, "Sign_Black")
    b.add_rect_front(-2.25, -0.95, 2.07, 2.27, gy_front - 0.004, "Emissive_Sign")
    b.add_rect_front(-2.12, -1.72, 2.18, 2.23, gy_front - 0.008, "Sign_Black")
    b.add_rect_front(-2.12, -1.90, 2.11, 2.16, gy_front - 0.008, "Sign_Black")
    # Thin yellow edge line under the checker band.
    b.add_rect_front(-4.35, 4.35, BOARD_Z0 + 0.015, BOARD_Z0 + 0.035, gy_front, "Sign_Yellow")

    # Back face: plain yellow band with two dark blocks so the stand reads
    # from both sides.
    gy_back = yb + 0.006
    b.add_rect_back(-4.25, 4.25, 2.04, 2.30, gy_back, "Sign_Yellow")
    b.add_rect_back(-3.9, -2.2, 2.13, 2.21, gy_back + 0.004, "Sign_Black")
    b.add_rect_back(1.6, 3.7, 2.13, 2.21, gy_back + 0.004, "Sign_Black")

    return b


def build_bench():
    b = MeshBuilder("AutoStand_Bench")
    # Two slatted seat boards and two backrest boards on steel frames.
    for y0, y1 in ((0.34, 0.57), (0.59, 0.82)):
        b.add_box_bounds(-BENCH_X, BENCH_X, y0, y1, 0.42, 0.46, "Bench_Wood")
    for z0, z1 in ((0.58, 0.69), (0.73, 0.84)):
        b.add_box_bounds(-BENCH_X, BENCH_X, 0.775, 0.815, z0, z1, "Bench_Wood")
    for frame_x in (-1.22, 1.22):
        b.add_box_bounds(frame_x - 0.04, frame_x + 0.04, 0.36, 0.44, 0.0, 0.42, "Metal")
        b.add_box_bounds(frame_x - 0.04, frame_x + 0.04, 0.74, 0.82, 0.0, 0.42, "Metal")
        b.add_box_bounds(frame_x - 0.04, frame_x + 0.04, 0.36, 0.82, 0.36, 0.42, "Metal")
        b.add_box_bounds(frame_x - 0.04, frame_x + 0.04, 0.735, 0.815, 0.42, 0.86, "Metal")
    # Centre stretcher and backrest spine.
    b.add_box_bounds(-1.22, 1.22, 0.56, 0.62, 0.17, 0.23, "Metal")
    b.add_box_bounds(-0.035, 0.035, 0.735, 0.815, 0.42, 0.86, "Metal")
    return b


def build_bollards():
    b = MeshBuilder("AutoStand_Bollards")
    for bx in BOLLARD_XS:
        b.add_cylinder((bx, BOLLARD_Y, 0.0), (bx, BOLLARD_Y, 0.85), 0.10, 0.10, 8,
                       "Sign_Yellow", cap1=True, cap2=True)
        b.add_cylinder((bx, BOLLARD_Y, 0.56), (bx, BOLLARD_Y, 0.70), 0.106, 0.106, 8,
                       "Sign_Black", cap1=False, cap2=False)
        b.add_cylinder((bx, BOLLARD_Y, 0.85), (bx, BOLLARD_Y, 0.91), 0.075, 0.0, 8,
                       "Sign_Black", cap1=False, cap2=False)
    return b


def build_bay_mark():
    b = MeshBuilder("AutoStand_BayMark")
    # Painted yellow bay line along the front edge of the stand footprint.
    b.add_box_bounds(-4.5, 4.5, -1.25, -1.07, 0.0, 0.018, "Sign_Yellow")
    return b


def main():
    reset_scene()
    create_materials()
    builders = [
        build_gantry(),
        build_bench(),
        build_bollards(),
        build_bay_mark(),
    ]
    objects = build_objects(builders)
    print_summary(STEM, objects, builders)

    glb_path, blend_path = export_prop(STEM, objects)
    print("GLB_WRITTEN", glb_path)
    print("BLEND_WRITTEN", blend_path)

    render_preview(
        STEM,
        camera_location=(6.2, -10.0, 3.1),
        target=(0.0, 0.05, 1.15),
        lens=42.0,
        ground_hex="#BDB8AD",
        background_rgb=(0.34, 0.47, 0.62),
        ground_size=50.0,
    )
    print("BUILD_OK", STEM)


if __name__ == "__main__":
    main()
