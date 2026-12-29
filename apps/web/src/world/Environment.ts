import { GlowLayer } from '@babylonjs/core/Layers/glowLayer';
import { DirectionalLight } from '@babylonjs/core/Lights/directionalLight';
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight';
import { ShadowGenerator } from '@babylonjs/core/Lights/Shadows/shadowGenerator';
import { Color3, Color4 } from '@babylonjs/core/Maths/math.color';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { Scene } from '@babylonjs/core/scene';

/**
 * Authored lighting looks for the slice: one shadow-casting directional sun, one
 * hemispheric fill, exponential fog and a half-resolution GlowLayer. Window glow
 * and vehicle-light levels are published so materials can follow the preset.
 */

export interface EnvironmentPreset {
  readonly name: string;
  readonly clearColor: readonly [number, number, number];
  readonly fogColor: readonly [number, number, number];
  readonly fogDensity: number;
  readonly sunColor: readonly [number, number, number];
  readonly sunIntensity: number;
  /** Direction the sunlight travels (towards the ground). */
  readonly sunDirection: readonly [number, number, number];
  readonly skyAmbient: readonly [number, number, number];
  readonly groundAmbient: readonly [number, number, number];
  readonly ambientIntensity: number;
  /** Multiplier for facade emissive windows (0 = daylight, >1 = lit). */
  readonly windowGlow: number;
  /** Multiplier for vehicle headlight/taillight emissive materials. */
  readonly vehicleLightGlow: number;
  readonly glowIntensity: number;
  readonly shadowDarkness: number;
}

export const ENVIRONMENT_PRESETS: readonly EnvironmentPreset[] = [
  {
    name: 'Morning haze',
    clearColor: [0.74, 0.78, 0.82],
    fogColor: [0.77, 0.8, 0.83],
    fogDensity: 0.0029,
    sunColor: [1.0, 0.86, 0.68],
    sunIntensity: 1.2,
    sunDirection: [0.58, -0.52, 0.36],
    skyAmbient: [0.68, 0.76, 0.86],
    groundAmbient: [0.3, 0.3, 0.28],
    ambientIntensity: 0.74,
    windowGlow: 0.05,
    vehicleLightGlow: 0.4,
    glowIntensity: 0.25,
    shadowDarkness: 0.42,
  },
  {
    name: 'Hot afternoon',
    clearColor: [0.52, 0.69, 0.86],
    fogColor: [0.72, 0.8, 0.87],
    fogDensity: 0.0012,
    sunColor: [1.0, 0.95, 0.83],
    sunIntensity: 1.5,
    sunDirection: [0.26, -0.84, 0.3],
    skyAmbient: [0.72, 0.82, 0.95],
    groundAmbient: [0.36, 0.34, 0.3],
    ambientIntensity: 0.76,
    windowGlow: 0.0,
    vehicleLightGlow: 0.22,
    glowIntensity: 0.2,
    shadowDarkness: 0.3,
  },
  {
    name: 'Dusk',
    clearColor: [0.44, 0.28, 0.32],
    fogColor: [0.56, 0.37, 0.36],
    fogDensity: 0.0022,
    sunColor: [1.0, 0.52, 0.28],
    sunIntensity: 0.9,
    sunDirection: [0.76, -0.3, 0.42],
    skyAmbient: [0.4, 0.38, 0.56],
    groundAmbient: [0.19, 0.15, 0.15],
    ambientIntensity: 0.46,
    windowGlow: 0.6,
    vehicleLightGlow: 1.0,
    glowIntensity: 0.38,
    shadowDarkness: 0.55,
  },
  {
    name: 'Monsoon night',
    clearColor: [0.035, 0.05, 0.085],
    fogColor: [0.055, 0.075, 0.11],
    fogDensity: 0.0042,
    sunColor: [0.48, 0.6, 0.9],
    sunIntensity: 0.36,
    sunDirection: [-0.36, -0.76, 0.3],
    skyAmbient: [0.22, 0.29, 0.46],
    groundAmbient: [0.08, 0.1, 0.12],
    ambientIntensity: 0.4,
    windowGlow: 0.85,
    vehicleLightGlow: 1.3,
    glowIntensity: 0.5,
    shadowDarkness: 0.7,
  },
];

export const DEFAULT_PRESET_INDEX = 2;

const SHADOW_MAP_SIZE = 1024;
/** Half-width of the world-space square the shadow map covers around the car. */
const SHADOW_HALF_EXTENT = 110;
const SHADOW_DISTANCE = 280;
const SHADOW_MAX_Z = 470;

export class Environment {
  readonly sun: DirectionalLight;
  readonly sky: HemisphericLight;
  readonly glow: GlowLayer;
  readonly shadowGenerator: ShadowGenerator;
  presetIndex = DEFAULT_PRESET_INDEX;

  private readonly scene: Scene;
  private readonly sunDirection = new Vector3(0, -1, 0);
  private focusX = 0;
  private focusZ = 0;

  constructor(scene: Scene) {
    this.scene = scene;
    scene.fogMode = Scene.FOGMODE_EXP2;
    scene.fogEnabled = true;
    scene.fogColor = new Color3(0, 0, 0);
    scene.fogDensity = 0.002;

    this.sky = new HemisphericLight('sky-fill', new Vector3(0.1, 1, 0.05), scene);
    this.sun = new DirectionalLight('sun', new Vector3(0.3, -0.8, 0.3), scene);
    this.sun.autoUpdateExtends = false;
    this.sun.autoCalcShadowZBounds = false;
    this.sun.orthoLeft = -SHADOW_HALF_EXTENT;
    this.sun.orthoRight = SHADOW_HALF_EXTENT;
    this.sun.orthoTop = SHADOW_HALF_EXTENT;
    this.sun.orthoBottom = -SHADOW_HALF_EXTENT;
    this.sun.shadowMinZ = 1;
    this.sun.shadowMaxZ = SHADOW_MAX_Z;

    this.shadowGenerator = new ShadowGenerator(SHADOW_MAP_SIZE, this.sun);
    this.shadowGenerator.usePercentageCloserFiltering = true;
    this.shadowGenerator.filteringQuality = ShadowGenerator.QUALITY_MEDIUM;
    this.shadowGenerator.bias = 0.0009;
    this.shadowGenerator.normalBias = 0.03;

    // Excluded by default: the streaming director opts in only the current
    // chunk's facade meshes, so off-chunk windows never bleed into the glow pass.
    this.glow = new GlowLayer('glow', scene, {
      mainTextureRatio: 0.5,
      blurKernelSize: 32,
      excludeByDefault: true,
    });
  }

  get preset(): EnvironmentPreset {
    return ENVIRONMENT_PRESETS[this.presetIndex]!;
  }

  applyPreset(index: number): EnvironmentPreset {
    const preset = ENVIRONMENT_PRESETS[index];
    if (!preset) throw new RangeError(`Unknown environment preset: ${index}`);

    this.presetIndex = index;
    this.scene.clearColor = new Color4(
      preset.clearColor[0],
      preset.clearColor[1],
      preset.clearColor[2],
      1,
    );
    this.scene.fogColor.set(preset.fogColor[0], preset.fogColor[1], preset.fogColor[2]);
    this.scene.fogDensity = preset.fogDensity;

    this.sunDirection.set(
      preset.sunDirection[0],
      preset.sunDirection[1],
      preset.sunDirection[2],
    ).normalize();
    this.sun.direction.copyFrom(this.sunDirection);
    this.placeSun();
    this.sun.intensity = preset.sunIntensity;
    this.sun.diffuse.set(preset.sunColor[0], preset.sunColor[1], preset.sunColor[2]);
    this.sun.specular.copyFrom(this.sun.diffuse);

    this.sky.intensity = preset.ambientIntensity;
    this.sky.diffuse.set(preset.skyAmbient[0], preset.skyAmbient[1], preset.skyAmbient[2]);
    this.sky.groundColor.set(
      preset.groundAmbient[0],
      preset.groundAmbient[1],
      preset.groundAmbient[2],
    );

    this.glow.intensity = preset.glowIntensity;
    this.shadowGenerator.setDarkness(preset.shadowDarkness);
    return preset;
  }

  /** Keep the shadow-casting window centred on the player. */
  focusOn(x: number, z: number): void {
    if (x === this.focusX && z === this.focusZ) return;
    this.focusX = x;
    this.focusZ = z;
    this.placeSun();
  }

  private placeSun(): void {
    this.sun.position.set(
      this.focusX - this.sunDirection.x * SHADOW_DISTANCE,
      -this.sunDirection.y * SHADOW_DISTANCE,
      this.focusZ - this.sunDirection.z * SHADOW_DISTANCE,
    );
  }
}
