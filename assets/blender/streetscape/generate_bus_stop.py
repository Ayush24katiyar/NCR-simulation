"""Generate an original low-poly bus shelter (4.0 x 1.5 x 2.5 m).

Run headless from the repository root:
  blender --background --factory-startup --python-exit-code 1 \
      --python assets/blender/streetscape/generate_bus_stop.py

Model space: metres, ground at Z=0, open front facing Blender -Y (glTF +Z).
The origin is the centre of the 4.0 x 1.5 m footprint. The route board carries
only abstract colour blocks, never readable text or logos.
"""

import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from streetscape_common import (  # noqa: E402
    MeshBuilder, build_objects, export_prop, make_material, print_summary,
    render_preview, reset_scene,
)

STEM = "bus_stop"


def create_materials():
    make_material("Concrete_Base", "#918E86", roughness=0.92)
    make_material("Steel_Dark", "#3D4954", roughness=0.45, metallic=0.55)
    make_material("Roof_Blue", "#22578B", roughness=0.48)
    make_material("Cream_Panel", "#E7E0D1", roughness=0.72)
    make_material("Glass_Tint", "#1F3F4C", roughness=0.12, metallic=0.20)
    make_material("Wood_Slat", "#AD7745", roughness=0.78)
    make_material("Route_Green", "#3D8A6B", roughness=0.55)
    make_material("Route_Ochre", "#D3983F", roughness=0.55)
    make_material("Emissive_Strip", "#FFE1AC", roughness=0.40,
                  emission_hex="#FFC978", emission_strength=3.0)
    make_material("Emissive_RouteHeader", "#FFE9BA", roughness=0.40,
                  emission_hex="#FFD089", emission_strength=2.4)


def build_frame():
    frame = MeshBuilder("BusStop_Frame")

    # Four steel posts on small concrete footings.
    for px in (-1.78, 1.78):
        for py in (-0.54, 0.54):
            frame.add_box_bounds(px - 0.09, px + 0.09, py - 0.09, py + 0.09, 0.00, 0.08, "Concrete_Base")
            frame.add_box_bounds(px - 0.05, px + 0.05, py - 0.05, py + 0.05, 0.07, 2.34, "Steel_Dark")

    # Roof slab, raised cream crown and perimeter fascia.
    frame.add_box_bounds(-1.96, 1.96, -0.72, 0.72, 2.34, 2.46, "Roof_Blue")
    frame.add_box_bounds(-1.78, 1.78, -0.56, 0.56, 2.46, 2.50, "Cream_Panel")
    frame.add_box_bounds(-2.00, 2.00, -0.72, -0.67, 2.22, 2.40, "Roof_Blue")
    frame.add_box_bounds(-2.00, 2.00, 0.70, 0.75, 2.22, 2.40, "Roof_Blue")
    for x0, x1 in ((-2.00, -1.95), (1.95, 2.00)):
        frame.add_box_bounds(x0, x1, -0.72, 0.72, 2.22, 2.40, "Roof_Blue")

    # Front fascia accent and warm under-fascia strip (front-most plane at -0.75).
    frame.add_box_bounds(-1.86, 1.86, -0.74, -0.72, 2.31, 2.37, "Cream_Panel")
    frame.add_box_bounds(-1.25, 1.25, -0.75, -0.72, 2.24, 2.29, "Emissive_Strip")

    # Back wall rails and mullions frame the glazed/panel infill.
    frame.add_box_bounds(-1.74, 1.74, 0.545, 0.630, 0.20, 0.30, "Steel_Dark")
    frame.add_box_bounds(-1.74, 1.74, 0.545, 0.630, 2.22, 2.30, "Steel_Dark")
    for mx in (-0.58, 0.58):
        frame.add_box_bounds(mx - 0.035, mx + 0.035, 0.5425, 0.6075, 1.00, 2.22, "Steel_Dark")
    return frame


def build_panels():
    panels = MeshBuilder("BusStop_BackPanel")

    # Cream lower back panel with an inset blue band on the inside face.
    panels.add_box_bounds(-1.72, 1.72, 0.555, 0.61, 0.28, 1.00, "Cream_Panel")
    panels.add_box_bounds(-1.68, 1.68, 0.545, 0.558, 0.86, 0.96, "Roof_Blue")

    # Opaque dark glass infill (no transparency textures or sorting artefacts).
    panels.add_box_bounds(-1.72, 1.72, 0.575, 0.605, 1.00, 2.22, "Glass_Tint")
    return panels


def build_bench():
    bench = MeshBuilder("BusStop_Bench")

    # Three seat slats and two backrest slats in warm timber.
    for y0, y1 in ((0.020, 0.130), (0.155, 0.265), (0.290, 0.400)):
        bench.add_box_bounds(-1.42, 1.42, y0, y1, 0.43, 0.48, "Wood_Slat")
    for z0, z1 in ((0.610, 0.685), (0.745, 0.820)):
        bench.add_box_bounds(-1.42, 1.42, 0.420, 0.475, z0, z1, "Wood_Slat")

    # Two steel leg/backrest frames.
    for cx in (-1.02, 1.02):
        bench.add_box_bounds(cx - 0.035, cx + 0.035, 0.030, 0.400, 0.00, 0.43, "Steel_Dark")
        bench.add_box_bounds(cx - 0.035, cx + 0.035, 0.420, 0.480, 0.43, 0.83, "Steel_Dark")
    return bench


def build_route_board():
    board = MeshBuilder("BusStop_RouteBoard")

    # Vertical board mounted on the front-left post, facing the open front.
    board.add_box_bounds(-1.96, -1.20, -0.630, -0.560, 0.88, 2.26, "Steel_Dark")
    board.add_box_bounds(-1.92, -1.22, -0.642, -0.630, 0.92, 2.22, "Cream_Panel")
    board.add_box_bounds(-1.92, -1.22, -0.650, -0.642, 2.05, 2.20, "Emissive_RouteHeader")

    badge_colors = ("Roof_Blue", "Route_Green", "Roof_Blue", "Route_Ochre", "Route_Green")
    second_bar_widths = (0.28, 0.31, 0.24, 0.29, 0.26)
    face_y = -0.646
    for row in range(5):
        zc = 1.93 - row * 0.17
        # Route-number badge block and two placeholder copy bars (no glyphs).
        board.add_rect_front(-1.87, -1.73, zc - 0.0425, zc + 0.0425, face_y, badge_colors[row])
        board.add_rect_front(-1.68, -1.32, zc + 0.004, zc + 0.048, face_y, "Steel_Dark")
        board.add_rect_front(-1.68, -1.68 + second_bar_widths[row],
                             zc - 0.048, zc - 0.010, face_y, "Steel_Dark")

    # Footer marker blocks complete the abstract timetable layout.
    board.add_rect_front(-1.87, -1.54, 1.035, 1.075, face_y, "Roof_Blue")
    board.add_rect_front(-1.48, -1.34, 1.035, 1.075, face_y, "Route_Ochre")
    board.add_rect_front(-1.28, -1.22, 1.035, 1.075, face_y, "Route_Green")
    return board


def main():
    reset_scene()
    create_materials()

    builders = [build_frame(), build_panels(), build_bench(), build_route_board()]
    objects = build_objects(builders)
    print_summary(STEM, objects, builders)

    glb_path, blend_path = export_prop(STEM, objects)
    print("GLB_WRITTEN", glb_path)
    print("BLEND_WRITTEN", blend_path)

    render_preview(
        STEM,
        camera_location=(-3.15, -6.55, 2.85),
        target=(-0.08, 0.02, 1.24),
        lens=50.0,
        ground_hex="#C5C0B3",
        background_rgb=(0.37, 0.49, 0.65),
        ground_size=40.0,
    )
    print("BUILD_OK", STEM)


if __name__ == "__main__":
    main()
