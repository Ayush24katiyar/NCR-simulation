"""Generate a 5.5 m mast-arm traffic signal with pedestrian box and name plate.

Run headless from the repository root:
  blender --background --factory-startup --python-exit-code 1 \
      --python assets/blender/streetscape/generate_traffic_signal.py

Model space: metres, Z up, origin at the pole base centre. Blender +X / -Y
become glTF +X / +Z, so the 4.5 m arm extends along +X and the lenses face +Z.
The active vehicle lens is Emissive_LensGreen; red and amber are separate dark
lens materials ready to illuminate in-engine. The street plate is abstract.
"""

import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from streetscape_common import (  # noqa: E402
    MeshBuilder, build_objects, export_prop, make_material, print_summary,
    render_preview, reset_scene,
)

STEM = "traffic_signal"


def create_materials():
    make_material("Concrete_Base", "#8B877E", roughness=0.92)
    make_material("Steel_Galvanized", "#8D9AA5", roughness=0.38, metallic=0.65)
    make_material("Signal_Housing", "#252C32", roughness=0.55, metallic=0.25)
    make_material("Lens_Red", "#6B201C", roughness=0.35)
    make_material("Lens_Amber", "#7B5317", roughness=0.35)
    make_material("Emissive_LensGreen", "#3CD471", roughness=0.30,
                  emission_hex="#1CFF68", emission_strength=4.0)
    make_material("Lens_PedGreen", "#23513B", roughness=0.40)
    make_material("Emissive_PedRed", "#FF5A48", roughness=0.35,
                  emission_hex="#FF3A2C", emission_strength=2.5)
    make_material("Panel_Sign", "#EFE9DA", roughness=0.62)
    make_material("Plate_Accent", "#2A5C8F", roughness=0.50)


def build_pole():
    pole = MeshBuilder("Signal_Pole")

    # 0.35 x 0.35 m concrete base and tapered steel flange.
    pole.add_box_bounds(-0.175, 0.175, -0.175, 0.175, 0.00, 0.24, "Concrete_Base")
    pole.add_cylinder((0.0, 0.0, 0.24), (0.0, 0.0, 0.42), 0.170, 0.125, 8,
                      "Steel_Galvanized", cap1=False, cap2=True, phase=math.pi / 8)
    pole.add_cylinder((0.0, 0.0, 0.40), (0.0, 0.0, 5.50), 0.105, 0.065, 8,
                      "Steel_Galvanized", cap1=False, cap2=True, phase=math.pi / 8)

    # A clamp band on the shaft and a collar where the mast arm sockets in.
    pole.add_cylinder((0.0, 0.0, 1.56), (0.0, 0.0, 1.66), 0.118, 0.118, 8,
                      "Signal_Housing", cap1=True, cap2=True, phase=math.pi / 8)
    pole.add_cylinder((0.0, 0.0, 5.10), (0.0, 0.0, 5.40), 0.112, 0.096, 8,
                      "Signal_Housing", cap1=True, cap2=True, phase=math.pi / 8)

    # 4.46 m horizontal mast arm (pole centre to X = 4.50) with a diagonal brace.
    pole.add_cylinder((0.04, 0.0, 5.28), (4.50, 0.0, 5.28), 0.075, 0.055, 6,
                      "Steel_Galvanized", cap1=False, cap2=True, phase=math.pi / 6)
    pole.add_cylinder((0.04, 0.0, 4.58), (1.15, 0.0, 5.20), 0.040, 0.032, 6,
                      "Steel_Galvanized", cap1=False, cap2=False, phase=math.pi / 6)
    return pole


def build_head():
    head = MeshBuilder("Signal_Head")

    head_x = 4.10
    head.add_box((head_x, 0.0, 4.64), (0.42, 0.30, 1.14), "Signal_Housing")
    # Hanger clamp wraps the arm and bridges down to the housing top.
    head.add_box((head_x, 0.0, 5.26), (0.24, 0.18, 0.20), "Signal_Housing")

    lens_specs = (
        (4.97, "Lens_Red"),
        (4.64, "Lens_Amber"),
        (4.31, "Emissive_LensGreen"),
    )
    for zc, mat_name in lens_specs:
        # Front-facing octagonal lens plus a short rectangular visor hood.
        head.add_cylinder((head_x, -0.14, zc), (head_x, -0.19, zc), 0.135, 0.135, 8,
                          mat_name, cap1=False, cap2=True, phase=math.pi / 8)
        head.add_box((head_x, -0.20, zc + 0.175), (0.31, 0.12, 0.045), "Signal_Housing")
    return head


def build_ped_box():
    ped = MeshBuilder("Signal_PedBox")

    # Small two-lens pedestrian signal on the front of the pole.
    ped.add_box((0.0, -0.185, 2.44), (0.30, 0.22, 0.50), "Signal_Housing")
    ped.add_box_bounds(-0.075, 0.075, -0.318, -0.295, 2.48, 2.60, "Emissive_PedRed")
    ped.add_box_bounds(-0.075, 0.075, -0.318, -0.295, 2.30, 2.42, "Lens_PedGreen")
    ped.add_box((0.0, -0.20, 2.705), (0.34, 0.26, 0.03), "Signal_Housing")
    return ped


def build_street_plate():
    plate = MeshBuilder("Signal_StreetPlate")

    # Blank cream plate hung under the arm, with abstract blue placeholder bars.
    plate.add_box_bounds(1.50, 2.74, -0.115, -0.045, 4.93, 5.27, "Panel_Sign")
    y_face = -0.117
    plate.add_rect_front(1.57, 1.86, 5.115, 5.175, y_face, "Plate_Accent")
    plate.add_rect_front(1.94, 2.58, 5.130, 5.160, y_face, "Plate_Accent")
    plate.add_rect_front(1.57, 2.37, 5.030, 5.060, y_face, "Plate_Accent")
    return plate


def main():
    reset_scene()
    create_materials()

    builders = [build_pole(), build_head(), build_ped_box(), build_street_plate()]
    objects = build_objects(builders)
    print_summary(STEM, objects, builders)

    glb_path, blend_path = export_prop(STEM, objects)
    print("GLB_WRITTEN", glb_path)
    print("BLEND_WRITTEN", blend_path)

    render_preview(
        STEM,
        camera_location=(7.9, -11.8, 5.15),
        target=(1.72, 0.00, 3.00),
        lens=50.0,
        ground_hex="#C5C0B3",
        background_rgb=(0.37, 0.49, 0.65),
        ground_size=50.0,
    )
    print("BUILD_OK", STEM)


if __name__ == "__main__":
    main()
