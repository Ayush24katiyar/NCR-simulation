"""Generate an original stylised date/palm tree (about 7 m tall).

Run headless from the repository root:
  blender --background --factory-startup --python-exit-code 1 \
      --python assets/blender/streetscape/generate_tree_palm.py

A gently curved, ring-banded 8-sided trunk carries ten folded low-poly fronds
(closed thin solids, no alpha cards). Model space: metres, Z up, origin at the
trunk base on the ground. No textures, scanned geometry, logos or brands.
"""

import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from streetscape_common import (  # noqa: E402
    MeshBuilder, build_objects, export_prop, hash_unit, make_material,
    print_summary, render_preview, reset_scene,
)

STEM = "tree_palm"
TRUNK_HEIGHT = 6.45
TOP_X = 0.66


def create_materials():
    make_material("Trunk_Palm", "#6B5238", roughness=0.92)
    make_material("Trunk_Ring", "#8C6E4C", roughness=0.90)
    make_material("Frond_Green", "#4E6A3B", roughness=0.86)
    make_material("Frond_Olive", "#6C7B46", roughness=0.88)
    make_material("Frond_Dry", "#A08F55", roughness=0.90)


def trunk_joints():
    """Eleven joints: vertical at the base, then leaning toward +X with a bow."""
    joints = []
    for index in range(11):
        if index == 0:
            s = 0.0
            x = 0.0
        else:
            s = (index - 1) / 9.0
            x = TOP_X * (s ** 1.7)
        y = 0.12 * math.sin(math.pi * s) if index > 0 else 0.0
        z = TRUNK_HEIGHT * index / 10.0
        joints.append((x, y, z))
    return joints


def build_trunk():
    trunk = MeshBuilder("Palm_Trunk")
    joints = trunk_joints()
    # Alternating wide/narrow joints give the stacked leaf-scar ring silhouette.
    radii = [0.34, 0.275, 0.315, 0.255, 0.295, 0.235, 0.275, 0.22, 0.255, 0.20, 0.225]
    mats = ["Trunk_Palm", "Trunk_Ring"] * 5
    trunk.add_tube(joints, radii, 8, mats, phase=math.pi / 8,
                   ref=(0.0, 1.0, 0.0), cap_start=True, cap_end=True)
    return trunk


def add_frond(crown, base, azimuth, profile, length_factor, mat_name):
    """A folded, closed leaf blade lofted through five cross-sections."""
    heights, radii, widths, droops, thicks = profile
    direction = (math.cos(azimuth), math.sin(azimuth), 0.0)
    side = (-math.sin(azimuth), math.cos(azimuth), 0.0)
    rings = []
    for index in range(5):
        r = radii[index] * length_factor
        spine = (
            base[0] + direction[0] * r,
            base[1] + direction[1] * r,
            base[2] + heights[index],
        )
        w = widths[index]
        droop = droops[index]
        thick = thicks[index]
        # Counter-clockwise around the outward frond direction: ridge, -side,
        # underside, +side. This produces two folded top facets per segment.
        c_pt = spine
        l_pt = (spine[0] - side[0] * w, spine[1] - side[1] * w, spine[2] - droop)
        b_pt = (spine[0], spine[1], spine[2] - thick)
        r_pt = (spine[0] + side[0] * w, spine[1] + side[1] * w, spine[2] - droop)
        rings.append([c_pt, l_pt, b_pt, r_pt])
    crown.add_loft(rings, [mat_name] * 4, cap_start=True, cap_end=True)


def build_crown():
    crown = MeshBuilder("Palm_Crown")
    base = (TOP_X, 0.0, TRUNK_HEIGHT)

    # Small faceted crown core hides the frond roots and trunk top.
    crown.add_cylinder((TOP_X, 0.0, TRUNK_HEIGHT - 0.15),
                       (TOP_X, 0.0, TRUNK_HEIGHT + 0.33),
                       0.235, 0.10, 6, "Frond_Olive",
                       cap1=False, cap2=True, phase=0.2)

    upright = (
        (0.00, 0.55, 0.52, 0.22, -0.28),
        (0.08, 0.75, 1.40, 2.00, 2.45),
        (0.05, 0.17, 0.21, 0.15, 0.012),
        (0.02, 0.07, 0.11, 0.09, 0.005),
        (0.055, 0.040, 0.035, 0.028, 0.012),
    )
    mid = (
        (0.00, 0.47, 0.36, -0.08, -0.62),
        (0.08, 0.83, 1.55, 2.20, 2.70),
        (0.06, 0.21, 0.26, 0.17, 0.012),
        (0.02, 0.08, 0.12, 0.10, 0.005),
        (0.055, 0.040, 0.035, 0.028, 0.012),
    )
    droop = (
        (0.00, 0.34, 0.08, -0.45, -0.98),
        (0.08, 0.93, 1.68, 2.33, 2.82),
        (0.06, 0.22, 0.28, 0.18, 0.012),
        (0.02, 0.09, 0.13, 0.10, 0.005),
        (0.060, 0.042, 0.036, 0.028, 0.012),
    )
    pattern = (
        (upright, "Frond_Green"), (mid, "Frond_Olive"),
        (droop, "Frond_Green"), (mid, "Frond_Olive"),
        (upright, "Frond_Olive"), (mid, "Frond_Green"),
        (droop, "Frond_Dry"), (mid, "Frond_Olive"),
        (upright, "Frond_Green"), (droop, "Frond_Olive"),
    )
    for k, (profile, mat_name) in enumerate(pattern):
        azimuth = 2.0 * math.pi * k / 10.0 + 0.11 * math.sin(k * 1.7 + 0.4)
        length_factor = 0.95 + 0.10 * hash_unit(k + 1.0, 2.0, 7.0)
        add_frond(crown, base, azimuth, profile, length_factor, mat_name)
    return crown


def main():
    reset_scene()
    create_materials()

    builders = [build_trunk(), build_crown()]
    objects = build_objects(builders)
    print_summary(STEM, objects, builders)

    glb_path, blend_path = export_prop(STEM, objects)
    print("GLB_WRITTEN", glb_path)
    print("BLEND_WRITTEN", blend_path)

    render_preview(
        STEM,
        camera_location=(8.6, -12.5, 6.4),
        target=(0.55, 0.00, 3.55),
        lens=46.0,
        ground_hex="#C4BDA9",
        background_rgb=(0.40, 0.53, 0.69),
        ground_size=55.0,
    )
    print("BUILD_OK", STEM)


if __name__ == "__main__":
    main()
