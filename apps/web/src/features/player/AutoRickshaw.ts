import type { ShadowGenerator } from '@babylonjs/core/Lights/Shadows/shadowGenerator';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { Color3 } from '@babylonjs/core/Maths/math.color';
import { CreateBox } from '@babylonjs/core/Meshes/Builders/boxBuilder';
import { CreateCylinder } from '@babylonjs/core/Meshes/Builders/cylinderBuilder';
import { CreateSphere } from '@babylonjs/core/Meshes/Builders/sphereBuilder';
import type { Mesh } from '@babylonjs/core/Meshes/mesh';
import { TransformNode } from '@babylonjs/core/Meshes/transformNode';
import type { Scene } from '@babylonjs/core/scene';

/**
 * Procedural green-and-yellow auto-rickshaw used as the player vehicle until
 * glTF assets land. Local +Z is forward, +Y is up. Everything hangs off `root`,
 * with the sprung shell under `body` so roll/pitch/bob never tilts the wheels.
 */

const WHEEL_RADIUS = 0.26;
const WHEEL_POSITIONS: ReadonlyArray<readonly [number, number]> = [
  [0, 0.95],
  [-0.63, -0.76],
  [0.63, -0.76],
];

type Vec3 = readonly [number, number, number];

function paint(scene: Scene, name: string, diffuse: Vec3, specular = 0.12, gloss = 40): StandardMaterial {
  const material = new StandardMaterial(name, scene);
  material.diffuseColor = new Color3(diffuse[0], diffuse[1], diffuse[2]);
  material.specularColor = new Color3(specular, specular, specular);
  material.specularPower = gloss;
  return material;
}

function addBox(
  parent: TransformNode,
  scene: Scene,
  name: string,
  size: Vec3,
  position: Vec3,
  material: StandardMaterial,
  rotationX = 0,
): Mesh {
  const mesh = CreateBox(name, { width: size[0], height: size[1], depth: size[2] }, scene);
  mesh.parent = parent;
  mesh.position.set(position[0], position[1], position[2]);
  mesh.rotation.x = rotationX;
  mesh.material = material;
  mesh.isPickable = false;
  return mesh;
}

export class AutoRickshaw {
  readonly root: TransformNode;

  private readonly body: TransformNode;
  private readonly wheels: TransformNode[] = [];
  private readonly shellMeshes: Mesh[] = [];
  private readonly wheelMeshes: Mesh[] = [];
  private readonly headMaterial: StandardMaterial;
  private readonly tailMaterial: StandardMaterial;
  private readonly headBase = new Color3(1.0, 0.84, 0.58);
  private readonly tailBase = new Color3(1.0, 0.07, 0.04);

  private roll = 0;
  private pitch = 0;
  private pitchTarget = 0;
  private previousSpeed = 0;
  private bobPhase = 0;

  constructor(scene: Scene) {
    this.root = new TransformNode('player-auto-rickshaw', scene);
    this.body = new TransformNode('player-auto-body', scene);
    this.body.parent = this.root;

    const green = paint(scene, 'auto-green', [0.1, 0.4, 0.2], 0.18, 36);
    const greenDark = paint(scene, 'auto-green-dark', [0.07, 0.3, 0.15], 0.14, 32);
    const yellow = paint(scene, 'auto-yellow', [0.92, 0.68, 0.1], 0.18, 30);
    const black = paint(scene, 'auto-black', [0.055, 0.058, 0.065], 0.1, 24);
    const glass = paint(scene, 'auto-glass', [0.035, 0.06, 0.085], 0.45, 96);
    const vinyl = paint(scene, 'auto-vinyl', [0.11, 0.085, 0.07], 0.06, 18);
    const hub = paint(scene, 'auto-hub', [0.5, 0.51, 0.52], 0.28, 48);

    this.headMaterial = new StandardMaterial('auto-headlight', scene);
    this.headMaterial.diffuseColor = new Color3(0.9, 0.86, 0.75);
    this.headMaterial.specularColor = new Color3(0.2, 0.2, 0.2);
    this.headMaterial.emissiveColor = this.headBase.clone();

    this.tailMaterial = new StandardMaterial('auto-taillight', scene);
    this.tailMaterial.diffuseColor = new Color3(0.4, 0.03, 0.02);
    this.tailMaterial.specularColor = new Color3(0.25, 0.1, 0.1);
    this.tailMaterial.emissiveColor = this.tailBase.clone();

    const shell = this.body;
    // Chassis and lower CNG-green body.
    this.shellMeshes.push(
      addBox(shell, scene, 'auto-chassis', [1.24, 0.14, 2.36], [0, 0.3, -0.02], black),
      addBox(shell, scene, 'auto-body-lower', [1.34, 0.52, 2.26], [0, 0.62, -0.03], green),
      addBox(shell, scene, 'auto-nose', [1.04, 0.44, 0.56], [0, 0.64, 1.1], greenDark),
      addBox(shell, scene, 'auto-nose-cap', [0.9, 0.08, 0.5], [0, 0.88, 1.06], green),
      addBox(shell, scene, 'auto-front-apron', [1.0, 0.05, 0.1], [0, 1.01, 0.72], black),
      // Windscreen, pillars and the open rear cabin.
      addBox(shell, scene, 'auto-windscreen', [1.14, 0.62, 0.05], [0, 1.33, 0.88], glass, -0.24),
      addBox(shell, scene, 'auto-pillar-front-l', [0.065, 0.9, 0.065], [-0.62, 1.3, 0.82], green, -0.24),
      addBox(shell, scene, 'auto-pillar-front-r', [0.065, 0.9, 0.065], [0.62, 1.3, 0.82], green, -0.24),
      addBox(shell, scene, 'auto-pillar-rear-l', [0.065, 0.86, 0.065], [-0.64, 1.28, -0.95], green, 0.12),
      addBox(shell, scene, 'auto-pillar-rear-r', [0.065, 0.86, 0.065], [0.64, 1.28, -0.95], green, 0.12),
      // Seat hint: cushion and backrest.
      addBox(shell, scene, 'auto-seat-cushion', [1.0, 0.14, 0.8], [0, 0.96, -0.32], vinyl),
      addBox(shell, scene, 'auto-seat-back', [1.0, 0.56, 0.12], [0, 1.22, -0.78], vinyl, -0.1),
      // Black canopy rim under the saffron-yellow roof.
      addBox(shell, scene, 'auto-roof-rim', [1.44, 0.08, 2.5], [0, 1.68, -0.03], black),
      addBox(shell, scene, 'auto-canopy', [1.4, 0.12, 2.46], [0, 1.77, -0.03], yellow),
      addBox(shell, scene, 'auto-canopy-crown', [1.14, 0.06, 2.16], [0, 1.85, -0.03], yellow),
      // Rear bumper bar.
      addBox(shell, scene, 'auto-bumper-rear', [1.22, 0.11, 0.09], [0, 0.42, -1.18], black),
    );

    const headlight = CreateSphere('auto-headlight-lens', { diameter: 0.2, segments: 10 }, scene);
    headlight.parent = shell;
    headlight.position.set(0, 0.72, 1.37);
    headlight.scaling.set(1.15, 1, 0.7);
    headlight.material = this.headMaterial;
    headlight.isPickable = false;
    this.shellMeshes.push(headlight);

    for (const side of [-1, 1]) {
      this.shellMeshes.push(
        addBox(
          shell,
          scene,
          `auto-taillight-${side < 0 ? 'l' : 'r'}`,
          [0.2, 0.1, 0.06],
          [side * 0.48, 0.82, -1.17],
          this.tailMaterial,
        ),
      );
    }

    for (const [x, z] of WHEEL_POSITIONS) {
      const pivot = new TransformNode('auto-wheel', scene);
      pivot.parent = this.root;
      pivot.position.set(x, WHEEL_RADIUS, z);

      const tire = CreateCylinder(
        'auto-tire',
        { diameter: WHEEL_RADIUS * 2, height: 0.17, tessellation: 16 },
        scene,
      );
      tire.parent = pivot;
      tire.rotation.z = Math.PI / 2;
      tire.material = black;
      tire.isPickable = false;

      const hubMesh = CreateCylinder(
        'auto-wheel-hub',
        { diameter: WHEEL_RADIUS * 0.9, height: 0.18, tessellation: 10 },
        scene,
      );
      hubMesh.parent = pivot;
      hubMesh.rotation.z = Math.PI / 2;
      hubMesh.material = hub;
      hubMesh.isPickable = false;

      this.wheels.push(pivot);
      this.wheelMeshes.push(tire, hubMesh);
    }
  }

  setTransform(x: number, z: number, heading: number): void {
    this.root.position.set(x, 0, z);
    this.root.rotation.y = heading;
  }

  /**
   * Wheel spin integrates over simulated time (`simDt`), while body roll, pitch
   * and bob ease with real frame time (`frameDt`) so they stay smooth at any fps.
   */
  setMotion(speed: number, steer: number, simDt: number, frameDt: number): void {
    const spin = (speed * simDt) / WHEEL_RADIUS;
    for (const wheel of this.wheels) wheel.rotation.x += spin;

    if (simDt > 0) {
      const accel = (speed - this.previousSpeed) / simDt;
      this.previousSpeed = speed;
      this.pitchTarget = Math.max(-0.05, Math.min(0.05, -accel * 0.0042));
    }

    const speedFactor = Math.min(1, Math.abs(speed) / 6);
    const rollTarget = -steer * speedFactor * 0.075 * Math.min(1, Math.abs(speed) / 10);
    const rollBlend = Math.min(1, frameDt * 7);
    const pitchBlend = Math.min(1, frameDt * 6);
    this.roll += (rollTarget - this.roll) * rollBlend;
    this.pitch += (this.pitchTarget - this.pitch) * pitchBlend;

    this.bobPhase += simDt * 15 * Math.min(1, Math.abs(speed) / 5);
    const bob = Math.sin(this.bobPhase) * 0.014 * Math.min(1, Math.abs(speed) / 6);

    this.body.position.y = bob;
    this.body.rotation.x = this.pitch;
    this.body.rotation.z = this.roll;
  }

  resetMotion(): void {
    this.roll = 0;
    this.pitch = 0;
    this.pitchTarget = 0;
    this.previousSpeed = 0;
    this.bobPhase = 0;
    this.body.position.y = 0;
    this.body.rotation.x = 0;
    this.body.rotation.z = 0;
  }

  setLightLevel(level: number): void {
    this.headMaterial.emissiveColor.copyFrom(this.headBase).scaleInPlace(level);
    this.tailMaterial.emissiveColor.copyFrom(this.tailBase).scaleInPlace(level * 0.9);
  }

  addShadowCasters(generator: ShadowGenerator): void {
    for (const mesh of this.shellMeshes) generator.addShadowCaster(mesh, false);
    for (const mesh of this.wheelMeshes) generator.addShadowCaster(mesh, false);
  }

  dispose(): void {
    this.root.dispose(false, true);
  }
}
