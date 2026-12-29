"""Generate a generic elevated-metro viaduct module (12 m span, one pier).

Run headless from the repository root:
  blender --background --factory-startup --python-exit-code 1 \
      --python assets/blender/streetscape/generate_metro_viaduct_pier.py

The module tiles end-to-end every 12 m along X. The pier sits at the origin on
a 2.2 x 2.2 m footing, the deck runs from X=-6 to X=+6 and is 5.0 m wide
(glTF Z -2.5..+2.5) with 9.0 m maximum height. No brands, logos or text.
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

STEM = "metro_viaduct_pier"
HEIGHT = 9.0
DECK_HALF_LENGTH = 6.0
DECK_HALF_WIDTH = 2.5
PIER_FOOTPRINT = 2.2


def create_materials():
    make_material("Concrete", "#B6B0A3", roughness=0.90)
    make_material("ConcreteDark", "#7F7C75", roughness=0.92)
    make_material("Steel", "#8D9AA5", roughness=0.38, metallic=0.65)
    make_material("Fascia_Blue", "#235688", roughness=0.50)
    make_material("Emissive_Strip", "#FFD9A0", roughness=0.40,
                  emission_hex="#FFC46B", emission_strength=3.0)


def build_pier():
    pier = MeshBuilder("Viaduct_Pier")

    # 2.2 x 2.2 m footing, tapering into the chamfered concrete shaft.
    pier.add_frustum_box(0.0, 0.0, 0.0, 0.52, (1.10, 1.10), (0.86, 0.86), "ConcreteDark")
    pier.add_chamfered_frustum(0.0, 0.0, 0.48, 6.32,
                               (0.82, 0.80), (0.66, 0.62), 0.11, 0.09, "Concrete")
    # Hammerhead pier cap.
    pier.add_frustum_box(0.0, 0.0, 6.28, 6.86, (1.02, 0.98), (1.66, 1.66), "Concrete")
    # Four steel bearing pads carry the two longitudinal girders.
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            pier.add_box((sx * 0.72, sy * 1.25, 6.94), (0.42, 0.50, 0.16), "Steel")
    return pier


def build_deck():
    deck = MeshBuilder("Viaduct_Deck")

    # Two tapered box girders running the full 12 m span.
    for sy in (-1.0, 1.0):
        yc = sy * 1.25
        section = (
            (yc - 0.28, 7.02), (yc + 0.28, 7.02),
            (yc + 0.44, 7.86), (yc - 0.44, 7.86),
        )
        ring_left = [(-DECK_HALF_LENGTH, y, z) for y, z in section]
        ring_right = [(DECK_HALF_LENGTH, y, z) for y, z in section]
        deck.add_loft([ring_left, ring_right], "ConcreteDark")

    # Cross diaphragms tie the girders together inside the span.
    for dx in (-3.1, 3.1):
        deck.add_box((dx, 0.0, 7.44), (0.22, 2.55, 0.56), "ConcreteDark")

    # Deck slab and recessed track bed.
    deck.add_box_bounds(-DECK_HALF_LENGTH, DECK_HALF_LENGTH,
                        -2.38, 2.38, 7.86, 8.18, "Concrete")
    deck.add_box_bounds(-DECK_HALF_LENGTH, DECK_HALF_LENGTH,
                        -1.15, 1.15, 8.18, 8.24, "ConcreteDark")

    # Two continuous steel rail strips on top (gauge 1.44 m).
    for sy in (-1.0, 1.0):
        ry = sy * 0.72
        deck.add_box_bounds(-DECK_HALF_LENGTH, DECK_HALF_LENGTH,
                            ry - 0.06, ry + 0.06, 8.24, 8.34, "Steel")

    for sy in (-1.0, 1.0):
        # Concrete parapet (Blender +Y is glTF -Z); outer face sits at |Y| = 2.48.
        y_par_in, y_par_out = sorted((sy * 2.22, sy * 2.48))
        deck.add_box_bounds(-DECK_HALF_LENGTH, DECK_HALF_LENGTH,
                            y_par_in, y_par_out, 8.18, 8.62, "Concrete")

        # Generic blue fascia stripe, flush with the 5.0 m module width.
        y_stripe_in, y_stripe_out = sorted((sy * 2.472, sy * 2.50))
        deck.add_box_bounds(-DECK_HALF_LENGTH, DECK_HALF_LENGTH,
                            y_stripe_in, y_stripe_out, 8.31, 8.47, "Fascia_Blue")

        # Warm LED strip tucked under the parapet on the side of the slab.
        y_led_in, y_led_out = sorted((sy * 2.38, sy * 2.41))
        deck.add_box_bounds(-5.85, 5.85, y_led_in, y_led_out,
                            8.02, 8.065, "Emissive_Strip")

        # Steel parapet railing: top rail, mid rail and six posts per side.
        y_center = sy * 2.35
        deck.add_box_bounds(-DECK_HALF_LENGTH, DECK_HALF_LENGTH,
                            y_center - 0.05, y_center + 0.05, 8.90, 9.00, "Steel")
        deck.add_box_bounds(-DECK_HALF_LENGTH, DECK_HALF_LENGTH,
                            y_center - 0.025, y_center + 0.025, 8.72, 8.78, "Steel")
        for post_x in (-5.40, -3.24, -1.08, 1.08, 3.24, 5.40):
            deck.add_box((post_x, y_center, 8.78), (0.08, 0.08, 0.32), "Steel")
    return deck


def main():
    reset_scene()
    create_materials()

    builders = [build_pier(), build_deck()]
    objects = build_objects(builders)
    print_summary(STEM, objects, builders)

    glb_path, blend_path = export_prop(STEM, objects)
    print("GLB_WRITTEN", glb_path)
    print("BLEND_WRITTEN", blend_path)

    render_preview(
        STEM,
        camera_location=(13.0, -17.4, 13.8),
        target=(0.0, 0.0, 4.9),
        lens=48.0,
        ground_hex="#BDB9AF",
        background_rgb=(0.37, 0.49, 0.65),
        ground_size=90.0,
    )
    print("BUILD_OK", STEM)


if __name__ == "__main__":
    main()
