"""Generate an original low-poly broadleaf street tree (6.5 m tall).

Run headless from the repository root:
  blender --background --factory-startup --python-exit-code 1 \
      --python assets/blender/streetscape/generate_tree_round.py

A faceted trunk with three roots and three branches carries five clustered
canopy lobes in muted greens. Model space: metres, Z up, origin at the trunk
base on the ground. No textures, alpha cards, logos or copied tree scans.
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

STEM = "tree_round"


def create_materials():
    make_material("Bark_Brown", "#5A4634", roughness=0.92)
    make_material("Bark_Light", "#735A42", roughness=0.90)
    make_material("Leaf_Olive", "#6C7A47", roughness=0.88)
    make_material("Leaf_Deep", "#46603A", roughness=0.90)
    make_material("Leaf_Sage", "#7D8B59", roughness=0.86)
    make_material("Leaf_Green", "#55713F", roughness=0.88)


def build_trunk():
    trunk = MeshBuilder("Tree_Trunk")

    # First joint is straight vertical so the base ring sits flat on Z = 0.
    centers = [
        (0.00, 0.00, 0.00),
        (0.00, 0.00, 0.46),
        (0.07, 0.02, 2.10),
        (0.16, 0.00, 4.30),
    ]
    radii = [0.30, 0.22, 0.18, 0.11]
    trunk.add_tube(centers, radii, 7, ["Bark_Brown", "Bark_Brown", "Bark_Light"],
                   phase=0.30, cap_start=True, cap_end=True)

    # Three low root flares.
    roots = (
        ((0.08, 0.03, 0.18), (0.40, 0.12, 0.070)),
        ((0.02, 0.06, 0.18), (-0.34, 0.15, 0.070)),
        ((0.00, -0.04, 0.18), (0.02, -0.40, 0.070)),
    )
    for start, end in roots:
        trunk.add_cylinder(start, end, 0.100, 0.040, 4, "Bark_Brown",
                           cap1=False, cap2=True, phase=math.pi / 4)

    # Three faceted branches reaching into the side canopy lobes.
    branches = (
        ((0.08, 0.01, 3.05), (-0.95, 0.20, 4.40)),
        ((0.12, 0.01, 3.25), (1.00, 0.00, 4.45)),
        ((0.12, 0.00, 3.20), (0.08, -0.70, 4.05)),
    )
    for start, end in branches:
        trunk.add_cylinder(start, end, 0.110, 0.050, 6, "Bark_Light",
                           cap1=True, cap2=True, phase=0.2)
    return trunk


def build_canopy():
    canopy = MeshBuilder("Tree_Canopy")
    lats = (-0.54, -0.18, 0.18, 0.54)

    # (center, radii, material, phase, twist, seed); the main lobe top is 6.50.
    lobes = (
        ((0.08, 0.04, 5.25), (1.42, 1.34, 1.25), "Leaf_Olive", 0.10, 0.30, 1.0),
        ((-1.14, 0.22, 4.52), (1.12, 1.03, 0.93), "Leaf_Sage", 0.55, -0.25, 2.0),
        ((1.13, -0.02, 4.62), (1.18, 1.06, 1.02), "Leaf_Green", 1.05, 0.22, 3.0),
        ((0.03, -0.82, 4.12), (0.98, 0.90, 0.78), "Leaf_Deep", 0.30, -0.18, 4.0),
        ((-0.28, 0.82, 4.92), (1.06, 0.92, 0.84), "Leaf_Deep", 0.80, 0.20, 5.0),
    )
    for center, radii, mat, phase, twist, seed in lobes:
        canopy.add_lobe(center, radii, mat, sides=7, ring_lats=lats,
                        phase=phase, twist=twist, jitter=0.055, seed=seed)
    return canopy


def main():
    reset_scene()
    create_materials()

    builders = [build_trunk(), build_canopy()]
    objects = build_objects(builders)
    print_summary(STEM, objects, builders)

    glb_path, blend_path = export_prop(STEM, objects)
    print("GLB_WRITTEN", glb_path)
    print("BLEND_WRITTEN", blend_path)

    render_preview(
        STEM,
        camera_location=(7.6, -11.4, 6.4),
        target=(0.02, 0.00, 3.38),
        lens=45.0,
        ground_hex="#BDB9A9",
        background_rgb=(0.40, 0.53, 0.69),
        ground_size=50.0,
    )
    print("BUILD_OK", STEM)


if __name__ == "__main__":
    main()
