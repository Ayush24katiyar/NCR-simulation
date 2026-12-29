"""Generate an original combined street planter + slat bench (2.6 x 0.7 x 0.9 m).

Run headless from the repository root:
  blender --background --factory-startup --python-exit-code 1 \
      --python assets/blender/streetscape/generate_bench_planter.py

A concrete planter trough holds four low faceted shrub lobes; a timber slat
bench with steel supports sits on its front side. Model space: metres, Z up,
bench facing Blender -Y (glTF +Z), origin at the centre of the 2.6 x 0.7 m
ground footprint. No textures, logos or text.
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

STEM = "bench_planter"


def create_materials():
    make_material("Concrete", "#B3ADA0", roughness=0.90)
    make_material("Concrete_Rim", "#C8C2B5", roughness=0.86)
    make_material("Soil_Dark", "#4B3C2D", roughness=0.96)
    make_material("Steel_Dark", "#3E4A55", roughness=0.45, metallic=0.55)
    make_material("Wood_Slat", "#AD7745", roughness=0.78)
    make_material("Shrub_Deep", "#3F5A36", roughness=0.90)
    make_material("Shrub_Olive", "#5B6F3E", roughness=0.88)
    make_material("Shrub_Sage", "#70814E", roughness=0.88)
    make_material("Shrub_Green", "#4E6A3B", roughness=0.88)


def build_concrete():
    concrete = MeshBuilder("Planter_Concrete")

    # Trough body, four rim rails and a recessed soil bed.
    concrete.add_box_bounds(-1.24, 1.24, 0.040, 0.350, 0.00, 0.40, "Concrete")
    concrete.add_box_bounds(-1.30, 1.30, 0.000, 0.090, 0.40, 0.48, "Concrete_Rim")
    concrete.add_box_bounds(-1.30, 1.30, 0.270, 0.350, 0.40, 0.48, "Concrete_Rim")
    concrete.add_box_bounds(-1.30, -1.20, 0.090, 0.270, 0.40, 0.48, "Concrete_Rim")
    concrete.add_box_bounds(1.20, 1.30, 0.090, 0.270, 0.40, 0.48, "Concrete_Rim")
    concrete.add_box_bounds(-1.20, 1.20, 0.090, 0.270, 0.405, 0.445, "Soil_Dark")
    return concrete


def build_bench():
    bench = MeshBuilder("Planter_Bench")

    # Three seat slats on the front half of the 0.70 m deep footprint.
    for y0, y1 in ((-0.350, -0.250), (-0.225, -0.125), (-0.100, 0.000)):
        bench.add_box_bounds(-1.18, 1.18, y0, y1, 0.405, 0.460, "Wood_Slat")

    # Two backrest slats and their steel supports.
    for z0, z1 in ((0.610, 0.675), (0.715, 0.780)):
        bench.add_box_bounds(-1.18, 1.18, -0.025, 0.035, z0, z1, "Wood_Slat")
    for cx in (-0.96, 0.96):
        bench.add_box_bounds(cx - 0.03, cx + 0.03, -0.300, -0.010, 0.00, 0.405, "Steel_Dark")
        bench.add_box_bounds(cx - 0.03, cx + 0.03, -0.005, 0.045, 0.44, 0.80, "Steel_Dark")
    return bench


def build_shrubs():
    shrubs = MeshBuilder("Planter_Shrubs")
    lats = (-0.62, 0.0, 0.62)

    # (center, radii, material, phase, twist, seed); two lobes pin top Z = 0.90.
    lobes = (
        ((-0.88, 0.18, 0.655), (0.36, 0.155, 0.225), "Shrub_Deep", 0.20, 0.25, 11.0),
        ((-0.32, 0.18, 0.660), (0.40, 0.160, 0.240), "Shrub_Olive", 0.65, -0.20, 12.0),
        ((0.28, 0.18, 0.650), (0.39, 0.155, 0.230), "Shrub_Sage", 1.00, 0.22, 13.0),
        ((0.86, 0.18, 0.665), (0.36, 0.155, 0.235), "Shrub_Green", 0.35, -0.24, 14.0),
    )
    for center, radii, mat, phase, twist, seed in lobes:
        shrubs.add_lobe(center, radii, mat, sides=7, ring_lats=lats,
                        phase=phase, twist=twist, jitter=0.05, seed=seed)
    return shrubs


def main():
    reset_scene()
    create_materials()

    builders = [build_concrete(), build_bench(), build_shrubs()]
    objects = build_objects(builders)
    print_summary(STEM, objects, builders)

    glb_path, blend_path = export_prop(STEM, objects)
    print("GLB_WRITTEN", glb_path)
    print("BLEND_WRITTEN", blend_path)

    render_preview(
        STEM,
        camera_location=(2.90, -3.60, 1.68),
        target=(0.00, 0.03, 0.44),
        lens=52.0,
        ground_hex="#BEB9AB",
        background_rgb=(0.37, 0.49, 0.65),
        ground_size=30.0,
    )
    print("BUILD_OK", STEM)


if __name__ == "__main__":
    main()
