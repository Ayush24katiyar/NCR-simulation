"""Generate the paired streetlight + utility pole prop with overhead cables.

Run headless from the repository root:
  blender --background --factory-startup --python-exit-code 1 \
      --python assets/blender/props/generate_streetlight_utility.py

Model space: metres, ground at Z=0, Blender front along -Y (exported glTF +Z).
The 8 m concrete utility pole stands at X=-6 and the 9 m streetlight at X=+6;
the origin is the ground midpoint between the two poles. Four cables span
12 m along X in two pairs. The streetlight arm reaches 2.1 m toward the front
(Blender -Y / glTF +Z).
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

STEM = "streetlight_utility"
GLB_PATH = None
BLEND_PATH = None

UTILITY_X = -6.0
STREETLIGHT_X = 6.0
CABLE_Y_OFFSET = 0.42


def create_materials():
    make_material("Concrete_Pole", "#A8A49B", roughness=0.9)
    make_material("Concrete_Base", "#7F7C75", roughness=0.92)
    make_material("Steel_Galvanized", "#8C99A4", roughness=0.4, metallic=0.65)
    make_material("Steel_Dark", "#3E4A55", roughness=0.45, metallic=0.55)
    make_material("Cable_Black", "#1F2329", roughness=0.65)
    make_material("Ceramic_Insulator", "#E9E3D5", roughness=0.3)
    make_material("Emissive_StreetLamp", "#FFE2A6", roughness=0.35,
                  emission_hex="#FFC46B", emission_strength=8.0)


def build_utility_pole():
    pole = MeshBuilder("Utility_Pole")
    # Tapered six-sided concrete pole, 8.0 m tall.
    pole.add_cylinder((UTILITY_X, 0.0, 0.0), (UTILITY_X, 0.0, 0.36),
                      0.30, 0.27, 6, "Concrete_Base", cap1=False, cap2=True)
    pole.add_cylinder((UTILITY_X, 0.0, 0.02), (UTILITY_X, 0.0, 8.00),
                      0.21, 0.13, 6, "Concrete_Pole", cap1=False, cap2=True)

    # Two steel crossarms along Y, each carrying two ceramic insulators.
    arms = ((7.15, 1.30, 0.10), (6.47, 1.10, 0.09))
    for arm_z, arm_length, arm_height in arms:
        pole.add_box((UTILITY_X, 0.0, arm_z), (0.10, arm_length, arm_height),
                     "Steel_Galvanized")
        arm_top = arm_z + arm_height / 2.0
        for offset_y in (-CABLE_Y_OFFSET, CABLE_Y_OFFSET):
            pole.add_cylinder((UTILITY_X, offset_y, arm_top),
                              (UTILITY_X, offset_y, arm_top + 0.11),
                              0.052, 0.038, 6, "Ceramic_Insulator",
                              cap1=False, cap2=True)

    # Diagonal braces on the front (-Y) side of each crossarm.
    pole.add_beam((UTILITY_X, -0.07, 6.78), (UTILITY_X, -0.45, 7.11),
                  0.04, 0.04, "Steel_Dark")
    pole.add_beam((UTILITY_X, -0.06, 6.12), (UTILITY_X, -0.38, 6.43),
                  0.04, 0.04, "Steel_Dark")
    return pole


def build_streetlight_pole():
    pole = MeshBuilder("Streetlight_Pole")
    # Concrete collar and tapered six-sided steel shaft, 8.95 m tall.
    pole.add_cylinder((STREETLIGHT_X, 0.0, 0.0), (STREETLIGHT_X, 0.0, 0.55),
                      0.27, 0.22, 6, "Concrete_Base", cap1=False, cap2=True)
    pole.add_cylinder((STREETLIGHT_X, 0.0, 0.05), (STREETLIGHT_X, 0.0, 8.95),
                      0.16, 0.078, 6, "Steel_Galvanized", cap1=False, cap2=True)
    # Front access hatch and arm junction collar.
    pole.add_box((STREETLIGHT_X, -0.155, 1.22), (0.12, 0.035, 0.48), "Steel_Dark")
    pole.add_cylinder((STREETLIGHT_X, 0.0, 8.20), (STREETLIGHT_X, 0.0, 8.42),
                      0.115, 0.105, 6, "Steel_Dark", cap1=False, cap2=False)
    return pole


def build_arm_and_lamp():
    arm = MeshBuilder("Streetlight_ArmLamp")
    x = STREETLIGHT_X

    # Two-part arm: an upswept root segment and a 1.5 m horizontal reach,
    # giving roughly 2.0 m projection in front of the pole.
    arm.add_cylinder((x, -0.04, 8.26), (x, -0.52, 8.92),
                     0.064, 0.054, 6, "Steel_Galvanized", cap1=False, cap2=False)
    arm.add_cylinder((x, -0.47, 8.92), (x, -2.00, 8.92),
                     0.054, 0.046, 6, "Steel_Galvanized", cap1=False, cap2=False)
    arm.add_beam((x, -0.10, 8.55), (x, -0.46, 8.86),
                 0.03, 0.03, "Steel_Dark")

    # Cobra-head housing lofted through four faceted sections toward -Y.
    sections = (
        (-1.95, 0.075, 8.860, 8.950),
        (-2.16, 0.145, 8.820, 8.985),
        (-2.36, 0.130, 8.830, 8.965),
        (-2.57, 0.075, 8.865, 8.940),
    )
    rings = []
    for station_y, half_width, z_bottom, z_top in sections:
        # CCW around the -Y loft direction: right-bottom, right-top,
        # left-top, left-bottom.
        rings.append([
            (x + half_width, station_y, z_bottom),
            (x + half_width, station_y, z_top),
            (x - half_width, station_y, z_top),
            (x - half_width, station_y, z_bottom),
        ])
    arm.add_loft(rings, "Steel_Dark", cap_start=True, cap_end=True)

    # Warm emissive lens under the cobra head.
    arm.add_box((x, -2.26, 8.820), (0.19, 0.34, 0.050), "Emissive_StreetLamp")
    return arm


def build_cable_brackets():
    brackets = MeshBuilder("Streetlight_CableBrackets")
    # Matching bracket arms on the streetlight pole anchor the far cable ends.
    specs = ((7.15, 0.95, 0.080, 0.100), (6.47, 0.86, 0.075, 0.090))
    for arm_z, arm_length, arm_width, arm_height in specs:
        brackets.add_box((STREETLIGHT_X, 0.0, arm_z),
                         (arm_width, arm_length, arm_height), "Steel_Galvanized")
        arm_top = arm_z + arm_height / 2.0
        for offset_y in (-CABLE_Y_OFFSET, CABLE_Y_OFFSET):
            brackets.add_cylinder((STREETLIGHT_X, offset_y, arm_top),
                                  (STREETLIGHT_X, offset_y, arm_top + 0.11),
                                  0.052, 0.038, 6, "Ceramic_Insulator",
                                  cap1=False, cap2=True)
    return brackets


def build_cables():
    cables = MeshBuilder("Overhead_Cables")
    # Endpoint heights coincide with the insulator tops at both poles.
    levels = ((7.30, 0.62), (6.615, 0.72))
    for endpoint_z, sag in levels:
        for offset_y in (-CABLE_Y_OFFSET, CABLE_Y_OFFSET):
            points = []
            for index in range(7):
                t = index / 6.0
                x = UTILITY_X + t * (STREETLIGHT_X - UTILITY_X)
                z = endpoint_z - sag * 4.0 * t * (1.0 - t)
                points.append((x, offset_y, z))
            cables.add_cable(points, 0.032, 4, "Cable_Black", phase=math.pi / 4.0)
    return cables


def main():
    global GLB_PATH, BLEND_PATH
    reset_scene()
    create_materials()

    builders = [
        build_utility_pole(),
        build_streetlight_pole(),
        build_arm_and_lamp(),
        build_cable_brackets(),
        build_cables(),
    ]
    objects = build_objects(builders)
    print_summary(STEM, objects, builders)

    GLB_PATH, BLEND_PATH = export_prop(STEM, objects)
    print("GLB_WRITTEN", GLB_PATH)
    print("BLEND_WRITTEN", BLEND_PATH)

    render_preview(
        STEM,
        camera_location=(13.5, -19.5, 6.8),
        target=(0.4, 0.0, 4.55),
        lens=45.0,
        ground_hex="#BDBAB2",
        background_rgb=(0.36, 0.48, 0.63),
        ground_size=180.0,
    )


if __name__ == "__main__":
    main()
