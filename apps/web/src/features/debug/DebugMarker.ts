import type { ShadowGenerator } from '@babylonjs/core/Lights/Shadows/shadowGenerator';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { Color3 } from '@babylonjs/core/Maths/math.color';
import { CreateCapsule } from '@babylonjs/core/Meshes/Builders/capsuleBuilder';
import { CreateCylinder } from '@babylonjs/core/Meshes/Builders/cylinderBuilder';
import { CreateDisc } from '@babylonjs/core/Meshes/Builders/discBuilder';
import { CreateTorus } from '@babylonjs/core/Meshes/Builders/torusBuilder';
import type { Mesh } from '@babylonjs/core/Meshes/mesh';
import { TransformNode } from '@babylonjs/core/Meshes/transformNode';
import type { Scene } from '@babylonjs/core/scene';

/**
 * Vehicle-free debug avatar used to exercise world streaming: a bright capsule
 * with a forward pointer cone, a pulsing ground ring and a soft shadow blob.
 * No vehicle modules are instantiated in the streaming viewer.
 */

/** Speed presets for keys 1/2/3, in metres per second. */
export const MARKER_SPEEDS = [1.5, 6, 16] as const;
/** Shift multiplies the selected speed preset. */
export const SHIFT_MULTIPLIER = 2;

export type SpeedLevel = 1 | 2 | 3;

export class DebugMarker {
  x = 0;
  z = 0;
  /** 0 faces +Z; rotation.y = heading. */
  heading = 0;
  /** Configured movement speed in m/s. */
  speed: number = MARKER_SPEEDS[0];

  private readonly root: TransformNode;
  private readonly ring: Mesh;
  private readonly casterMeshes: Mesh[];

  constructor(scene: Scene) {
    this.root = new TransformNode('debug-marker', scene);

    const bodyMaterial = new StandardMaterial('debug-marker-body-material', scene);
    bodyMaterial.diffuseColor = new Color3(0.26, 0.78, 0.94);
    bodyMaterial.emissiveColor = new Color3(0.1, 0.3, 0.4);
    bodyMaterial.specularColor = new Color3(0.3, 0.3, 0.3);
    bodyMaterial.specularPower = 32;

    const accentMaterial = new StandardMaterial('debug-marker-accent-material', scene);
    accentMaterial.diffuseColor = new Color3(1, 0.82, 0.29);
    accentMaterial.emissiveColor = new Color3(0.55, 0.4, 0.08);
    accentMaterial.specularColor = new Color3(0.12, 0.12, 0.12);

    const blobMaterial = new StandardMaterial('debug-marker-shadow-material', scene);
    blobMaterial.diffuseColor = new Color3(0, 0, 0);
    blobMaterial.emissiveColor = new Color3(0, 0, 0);
    blobMaterial.specularColor = new Color3(0, 0, 0);
    blobMaterial.disableLighting = true;
    blobMaterial.alpha = 0.4;
    blobMaterial.backFaceCulling = false;

    const body = CreateCapsule(
      'debug-marker-body',
      { height: 1.9, radius: 0.34, tessellation: 14, subdivisions: 4, capSubdivisions: 4 },
      scene,
    );
    body.position.y = 1.05;
    body.material = bodyMaterial;

    const pointer = CreateCylinder(
      'debug-marker-pointer',
      { height: 0.65, diameterTop: 0, diameterBottom: 0.36, tessellation: 14 },
      scene,
    );
    pointer.rotation.x = Math.PI / 2;
    pointer.position.set(0, 1.35, 0.62);
    pointer.material = accentMaterial;

    const ring = CreateTorus(
      'debug-marker-ring',
      { diameter: 2.3, thickness: 0.1, tessellation: 48 },
      scene,
    );
    ring.position.y = 0.12;
    ring.material = accentMaterial;
    this.ring = ring;

    const blob = CreateDisc('debug-marker-blob', { radius: 0.7, tessellation: 28 }, scene);
    blob.rotation.x = Math.PI / 2;
    blob.position.y = 0.105;
    blob.material = blobMaterial;

    const children: Mesh[] = [body, pointer, ring, blob];
    for (const mesh of children) {
      mesh.parent = this.root;
      mesh.isPickable = false;
      mesh.receiveShadows = false;
    }
    this.casterMeshes = [body, pointer];
    this.sync(0);
  }

  setPosition(x: number, z: number): void {
    this.x = x;
    this.z = z;
  }

  setHeading(heading: number): void {
    this.heading = heading;
  }

  setSpeedLevel(level: SpeedLevel): void {
    this.speed = MARKER_SPEEDS[level - 1] ?? MARKER_SPEEDS[0];
  }

  /** Explicit speed override in m/s (used by the debug API). */
  setSpeed(metersPerSecond: number): void {
    if (Number.isFinite(metersPerSecond) && metersPerSecond >= 0) this.speed = metersPerSecond;
  }

  /** Push position/heading to the scene graph and pulse the ground ring. */
  sync(nowMs = 0): void {
    this.root.position.set(this.x, 0, this.z);
    this.root.rotation.y = this.heading;
    const pulse = 1 + 0.06 * Math.sin(nowMs * 0.004);
    this.ring.scaling.set(pulse, 1, pulse);
  }

  addShadowCasters(generator: ShadowGenerator): void {
    for (const mesh of this.casterMeshes) generator.addShadowCaster(mesh, false);
  }

  dispose(): void {
    this.root.dispose(false, true);
  }
}
