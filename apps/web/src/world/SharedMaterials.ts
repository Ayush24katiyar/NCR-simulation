import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { Color3 } from '@babylonjs/core/Maths/math.color';
import type { Scene } from '@babylonjs/core/scene';
import type { BuildingKind, RoadClass } from '@ncr/shared';
import {
  createFacadeTextures,
  createGrainTexture,
} from './textures';

/**
 * Materials and textures shared by every streamed chunk. They are created once
 * per scene so building a chunk never allocates facade/grain textures again
 * (the old per-map MapMesh leaked a full texture set on every rebuild).
 */

export const BUILDING_KINDS: readonly BuildingKind[] = [
  'commercial',
  'residential',
  'education',
  'religious',
  'industrial',
  'other',
];

/** diffuseColor tints multiplied with the grayscale facade texture. */
const FACADE_TINT: Record<BuildingKind, readonly [number, number, number]> = {
  commercial: [0.96, 0.83, 0.67],
  residential: [0.82, 0.85, 0.73],
  education: [0.8, 0.85, 0.92],
  religious: [0.98, 0.76, 0.53],
  industrial: [0.7, 0.77, 0.85],
  other: [0.85, 0.8, 0.73],
};

export interface RoadLook {
  readonly color: readonly [number, number, number];
  readonly y: number;
}

export const ROAD_LOOK: Record<RoadClass, RoadLook> = {
  major: { color: [0.19, 0.2, 0.22], y: 0.07 },
  local: { color: [0.27, 0.275, 0.285], y: 0.06 },
  foot: { color: [0.46, 0.44, 0.41], y: 0.05 },
};

export const ROAD_CLASSES: readonly RoadClass[] = ['major', 'local', 'foot'];
export const ROAD_TILE_METRES = 6;
export const PARK_TILE_METRES = 10;
export const PARK_Y = 0.03;
export const GROUND_Y = -0.02;
export const GROUND_SIZE_M = 4000;

function matteMaterial(scene: Scene, name: string, specular = 0.04): StandardMaterial {
  const material = new StandardMaterial(name, scene);
  material.specularColor = new Color3(specular, specular, specular);
  material.specularPower = 48;
  material.backFaceCulling = false;
  return material;
}

export class SharedMaterials {
  readonly facade: Record<BuildingKind, StandardMaterial>;
  readonly roof: StandardMaterial;
  readonly road: Record<RoadClass, StandardMaterial>;
  readonly park: StandardMaterial;
  readonly ground: StandardMaterial;

  private readonly facadeMaterials: StandardMaterial[] = [];
  private glow = 0;

  constructor(scene: Scene) {
    this.facade = {} as Record<BuildingKind, StandardMaterial>;
    for (const kind of BUILDING_KINDS) {
      const textures = createFacadeTextures(scene, kind);
      textures.diffuse.anisotropicFilteringLevel = 4;
      const material = matteMaterial(scene, `facade-${kind}`, 0.05);
      material.diffuseTexture = textures.diffuse;
      material.emissiveTexture = textures.emissive;
      const tint = FACADE_TINT[kind];
      material.diffuseColor = new Color3(tint[0], tint[1], tint[2]);
      material.emissiveColor = new Color3(0, 0, 0);
      material.specularPower = 64;
      this.facade[kind] = material;
      this.facadeMaterials.push(material);
    }

    this.roof = matteMaterial(scene, 'roof-concrete', 0.03);
    this.roof.diffuseColor = new Color3(0.42, 0.41, 0.39);

    const roadGrain = createGrainTexture(scene, 'road-grain', {
      seed: 0xa5fa17,
      base: 222,
      spread: 22,
      streakChance: 0.4,
    });
    roadGrain.anisotropicFilteringLevel = 4;

    this.road = {} as Record<RoadClass, StandardMaterial>;
    for (const roadClass of ROAD_CLASSES) {
      const look = ROAD_LOOK[roadClass];
      const material = matteMaterial(scene, `road-${roadClass}`, 0.07);
      material.diffuseTexture = roadGrain;
      material.diffuseColor = new Color3(look.color[0], look.color[1], look.color[2]);
      material.specularPower = 32;
      this.road[roadClass] = material;
    }

    this.park = matteMaterial(scene, 'park-grass', 0.02);
    this.park.diffuseTexture = createGrainTexture(scene, 'park-grain', {
      seed: 0x9a2c,
      base: 214,
      spread: 30,
      streakChance: 0.2,
    });
    this.park.diffuseColor = new Color3(0.21, 0.36, 0.18);

    this.ground = matteMaterial(scene, 'ground-material', 0.02);
    this.ground.diffuseTexture = createGrainTexture(scene, 'ground-grain', {
      seed: 0x51c0,
      base: 214,
      spread: 22,
      streakChance: 0,
      uScale: GROUND_SIZE_M / 12,
      vScale: GROUND_SIZE_M / 12,
    });
    this.ground.diffuseColor = new Color3(0.22, 0.27, 0.21);
  }

  /** 0 = daylight, 1 = full night glow. Shared facades feed the GlowLayer via emissive. */
  setWindowGlow(level: number): void {
    const glow = Math.max(0, level);
    this.glow = glow;
    for (const material of this.facadeMaterials) {
      material.emissiveColor.set(glow, glow, glow);
    }
  }

  get windowGlow(): number {
    return this.glow;
  }

  get facadeMaterialList(): readonly StandardMaterial[] {
    return this.facadeMaterials;
  }

  dispose(): void {
    for (const material of [
      ...this.facadeMaterials,
      this.roof,
      ...Object.values(this.road),
      this.park,
      this.ground,
    ]) {
      material.dispose(false, true);
    }
  }
}
