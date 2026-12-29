import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { Color3 } from '@babylonjs/core/Maths/math.color';
import { CreateBox } from '@babylonjs/core/Meshes/Builders/boxBuilder';
import { CreateCylinder } from '@babylonjs/core/Meshes/Builders/cylinderBuilder';
import type { Mesh } from '@babylonjs/core/Meshes/mesh';
import { TransformNode } from '@babylonjs/core/Meshes/transformNode';
import type { Scene } from '@babylonjs/core/scene';

/**
 * Low-poly pooled traffic hatchback built from primitives. Materials are shared
 * per TrafficSystem so one emissive update drives every car's lights.
 */

/** Deterministic palette: white, silver, red, blue, dark grey, yellow. */
const BODY_PALETTE: ReadonlyArray<readonly [number, number, number]> = [
  [0.84, 0.84, 0.82],
  [0.6, 0.62, 0.64],
  [0.55, 0.12, 0.1],
  [0.13, 0.26, 0.48],
  [0.18, 0.19, 0.21],
  [0.84, 0.66, 0.14],
];

const WHEEL_RADIUS = 0.3;
const WHEEL_POSITIONS: ReadonlyArray<readonly [number, number]> = [
  [-0.78, 1.16],
  [0.78, 1.16],
  [-0.78, -1.16],
  [0.78, -1.16],
];

export interface TrafficMaterials {
  bodies: StandardMaterial[];
  glass: StandardMaterial;
  tire: StandardMaterial;
  head: StandardMaterial;
  tail: StandardMaterial;
}

function paint(scene: Scene, name: string, rgb: readonly [number, number, number], specular: number, gloss: number): StandardMaterial {
  const material = new StandardMaterial(name, scene);
  material.diffuseColor = new Color3(rgb[0], rgb[1], rgb[2]);
  material.specularColor = new Color3(specular, specular, specular);
  material.specularPower = gloss;
  return material;
}

export function createTrafficMaterials(scene: Scene): TrafficMaterials {
  const bodies = BODY_PALETTE.map((rgb, index) => paint(scene, `traffic-body-${index}`, rgb, 0.22, 52));

  const glass = paint(scene, 'traffic-glass', [0.04, 0.06, 0.085], 0.45, 96);
  const tire = paint(scene, 'traffic-tire', [0.05, 0.052, 0.058], 0.06, 16);

  const head = new StandardMaterial('traffic-headlight', scene);
  head.diffuseColor = new Color3(0.9, 0.86, 0.74);
  head.specularColor = new Color3(0.2, 0.2, 0.2);
  head.emissiveColor = new Color3(1.0, 0.86, 0.62);

  const tail = new StandardMaterial('traffic-taillight', scene);
  tail.diffuseColor = new Color3(0.4, 0.03, 0.02);
  tail.specularColor = new Color3(0.2, 0.08, 0.08);
  tail.emissiveColor = new Color3(1.0, 0.08, 0.04);

  return { bodies, glass, tire, head, tail };
}

export function setTrafficLightLevel(materials: TrafficMaterials, level: number): void {
  materials.head.emissiveColor.set(1.0 * level, 0.86 * level, 0.62 * level);
  materials.tail.emissiveColor.set(1.0 * level, 0.08 * level, 0.04 * level);
}

export class Hatchback {
  readonly root: TransformNode;
  readonly casters: Mesh[] = [];

  constructor(scene: Scene, materials: TrafficMaterials, colorIndex: number) {
    this.root = new TransformNode(`traffic-car-${colorIndex}`, scene);
    const bodyMaterial = materials.bodies[colorIndex % materials.bodies.length]!;

    const addBox = (
      name: string,
      size: readonly [number, number, number],
      position: readonly [number, number, number],
      material: StandardMaterial,
      castsShadow: boolean,
    ): Mesh => {
      const mesh = CreateBox(name, { width: size[0], height: size[1], depth: size[2] }, scene);
      mesh.parent = this.root;
      mesh.position.set(position[0], position[1], position[2]);
      mesh.material = material;
      mesh.isPickable = false;
      if (castsShadow) this.casters.push(mesh);
      return mesh;
    };

    // Lower body, glasshouse and roof cap.
    addBox('body', [1.66, 0.52, 3.7], [0, 0.58, 0], bodyMaterial, true);
    addBox('cabin-glass', [1.5, 0.48, 2.0], [0, 1.04, -0.2], materials.glass, true);
    addBox('roof', [1.54, 0.08, 2.1], [0, 1.31, -0.2], bodyMaterial, true);
    addBox('bumper-front', [1.62, 0.16, 0.12], [0, 0.4, 1.86], materials.tire, false);
    addBox('bumper-rear', [1.62, 0.16, 0.12], [0, 0.4, -1.86], materials.tire, false);

    for (const [x, z] of WHEEL_POSITIONS) {
      const wheel = CreateCylinder(
        'wheel',
        { diameter: WHEEL_RADIUS * 2, height: 0.2, tessellation: 12 },
        scene,
      );
      wheel.parent = this.root;
      wheel.position.set(x, WHEEL_RADIUS, z);
      wheel.rotation.z = Math.PI / 2;
      wheel.material = materials.tire;
      wheel.isPickable = false;
      this.casters.push(wheel);
    }

    for (const side of [-1, 1]) {
      addBox('headlight', [0.36, 0.11, 0.06], [side * 0.5, 0.64, 1.85], materials.head, false);
      addBox('taillight', [0.3, 0.1, 0.06], [side * 0.55, 0.68, -1.85], materials.tail, false);
    }
  }

  setTransform(x: number, z: number, heading: number): void {
    this.root.position.set(x, 0, z);
    this.root.rotation.y = heading;
  }
}
