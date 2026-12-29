import earcut from 'earcut';
import type { ShadowGenerator } from '@babylonjs/core/Lights/Shadows/shadowGenerator';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { Color3 } from '@babylonjs/core/Maths/math.color';
import { CreateGround } from '@babylonjs/core/Meshes/Builders/groundBuilder';
import { Mesh } from '@babylonjs/core/Meshes/mesh';
import { VertexData } from '@babylonjs/core/Meshes/mesh.vertexData';
import type { Scene } from '@babylonjs/core/scene';
import type { BuildingKind, MapData, RoadClass, Vec2 } from '@ncr/shared';
import {
  BAY_METRES,
  FACADE_BAYS,
  FACADE_FLOORS,
  FLOOR_METRES,
  createFacadeTextures,
  createGrainTexture,
} from './textures';

/**
 * Builds the static Sector 18 world from MapData: 1 unit = 1 m, map x/z mapped
 * straight to world x/z, y up. Buildings are accumulated into one mesh per kind
 * with custom wall quads (so facade UVs can tile by bay/metre) and earcut roofs.
 */

const BUILDING_KINDS: readonly BuildingKind[] = [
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

const ROAD_LOOK: Record<RoadClass, { color: readonly [number, number, number]; y: number }> = {
  major: { color: [0.19, 0.2, 0.22], y: 0.07 },
  local: { color: [0.27, 0.275, 0.285], y: 0.06 },
  foot: { color: [0.46, 0.44, 0.41], y: 0.05 },
};

const ROAD_CLASSES: readonly RoadClass[] = ['major', 'local', 'foot'];
const GROUND_SIZE = 1600;
const PARK_Y = 0.03;
/** One road grain tile every 6 m along the ribbon. */
const ROAD_TILE_METRES = 6;
const PARK_TILE_METRES = 10;

export interface MapWorldStats {
  buildings: number;
  roads: number;
  parks: number;
  wallTriangles: number;
  roofTriangles: number;
  roadTriangles: number;
  parkTriangles: number;
}

class VertexAccumulator {
  readonly positions: number[] = [];
  readonly normals: number[] = [];
  readonly uvs: number[] = [];
  readonly indices: number[] = [];

  get vertexCount(): number {
    return this.positions.length / 3;
  }

  get triangleCount(): number {
    return this.indices.length / 3;
  }

  addVertex(
    x: number,
    y: number,
    z: number,
    nx: number,
    ny: number,
    nz: number,
    u: number,
    v: number,
  ): number {
    const index = this.positions.length / 3;
    this.positions.push(x, y, z);
    this.normals.push(nx, ny, nz);
    this.uvs.push(u, v);
    return index;
  }

  toMesh(name: string, scene: Scene, material: StandardMaterial, receiveShadows = true): Mesh {
    for (const value of this.positions) {
      if (!Number.isFinite(value)) {
        throw new Error(`MapMesh: non-finite vertex position while building "${name}"`);
      }
    }
    const mesh = new Mesh(name, scene);
    const vertexData = new VertexData();
    vertexData.positions = this.positions;
    vertexData.normals = this.normals;
    vertexData.uvs = this.uvs;
    vertexData.indices = this.indices;
    vertexData.applyToMesh(mesh);
    mesh.material = material;
    mesh.receiveShadows = receiveShadows;
    mesh.isPickable = false;
    return mesh;
  }
}

function matteMaterial(scene: Scene, name: string, specular = 0.04): StandardMaterial {
  const material = new StandardMaterial(name, scene);
  material.specularColor = new Color3(specular, specular, specular);
  material.specularPower = 48;
  material.backFaceCulling = false;
  return material;
}

function isFinitePoint(point: Vec2 | undefined): point is Vec2 {
  return point !== undefined && Number.isFinite(point[0]) && Number.isFinite(point[1]);
}

function sanitizeRing(points: readonly Vec2[]): Vec2[] {
  const ring: Vec2[] = [];
  for (const point of points) {
    if (!isFinitePoint(point)) return [];
    const previous = ring[ring.length - 1];
    if (previous && Math.hypot(point[0] - previous[0], point[1] - previous[1]) < 1e-4) continue;
    ring.push(point);
  }
  // Drop a closing duplicate of the first point; rings are implicitly closed.
  if (ring.length > 1) {
    const first = ring[0]!;
    const last = ring[ring.length - 1]!;
    if (Math.hypot(last[0] - first[0], last[1] - first[1]) < 1e-4) ring.pop();
  }
  return ring.length >= 3 ? ring : [];
}

function signedAreaXZ(ring: readonly Vec2[]): number {
  let area = 0;
  for (let i = 0; i < ring.length; i++) {
    const a = ring[i]!;
    const b = ring[(i + 1) % ring.length]!;
    area += a[0] * b[1] - b[0] * a[1];
  }
  return area / 2;
}

function addFlatPolygon(
  acc: VertexAccumulator,
  ring: readonly Vec2[],
  y: number,
  uvOf: (x: number, z: number) => readonly [number, number],
): number {
  const flat: number[] = [];
  for (const [x, z] of ring) flat.push(x, z);
  const triangles = earcut(flat, null, 2);
  const base = acc.vertexCount;
  for (const [x, z] of ring) {
    const [u, v] = uvOf(x, z);
    acc.addVertex(x, y, z, 0, 1, 0, u, v);
  }
  for (const index of triangles) acc.indices.push(base + index);
  return triangles.length / 3;
}

function roofUv(ring: readonly Vec2[]): (x: number, z: number) => readonly [number, number] {
  let minX = Infinity;
  let maxX = -Infinity;
  let minZ = Infinity;
  let maxZ = -Infinity;
  for (const [x, z] of ring) {
    if (x < minX) minX = x;
    if (x > maxX) maxX = x;
    if (z < minZ) minZ = z;
    if (z > maxZ) maxZ = z;
  }
  const spanX = Math.max(maxX - minX, 1e-3);
  const spanZ = Math.max(maxZ - minZ, 1e-3);
  return (x, z) => [(x - minX) / spanX, (z - minZ) / spanZ];
}

function addWallRing(acc: VertexAccumulator, ring: readonly Vec2[], height: number): void {
  const orientation = signedAreaXZ(ring) >= 0 ? 1 : -1;
  const uPerMetre = 1 / (BAY_METRES * FACADE_BAYS);
  const vTop = height / (FLOOR_METRES * FACADE_FLOORS);
  let perimeter = 0;

  for (let i = 0; i < ring.length; i++) {
    const a = ring[i]!;
    const b = ring[(i + 1) % ring.length]!;
    const dx = b[0] - a[0];
    const dz = b[1] - a[1];
    const length = Math.hypot(dx, dz);
    if (length < 1e-4) continue;

    // Outward horizontal normal for either footprint winding.
    const nx = (orientation * dz) / length;
    const nz = (-orientation * dx) / length;
    const u0 = perimeter * uPerMetre;
    const u1 = (perimeter + length) * uPerMetre;
    const base = acc.vertexCount;
    // Unique vertices per quad keep wall edges crisp under lighting.
    acc.addVertex(a[0], 0, a[1], nx, 0, nz, u0, 0);
    acc.addVertex(b[0], 0, b[1], nx, 0, nz, u1, 0);
    acc.addVertex(b[0], height, b[1], nx, 0, nz, u1, vTop);
    acc.addVertex(a[0], height, a[1], nx, 0, nz, u0, vTop);
    acc.indices.push(base, base + 1, base + 2, base, base + 2, base + 3);
    perimeter += length;
  }
}

function addRoadRibbon(
  acc: VertexAccumulator,
  rawPoints: readonly Vec2[],
  width: number,
  y: number,
): void {
  if (!(width > 0)) return;
  const points: Vec2[] = [];
  for (const point of rawPoints) {
    if (!isFinitePoint(point)) continue;
    const previous = points[points.length - 1];
    if (previous && Math.hypot(point[0] - previous[0], point[1] - previous[1]) < 0.05) continue;
    points.push(point);
  }
  if (points.length < 2) return;

  const count = points.length;
  const tangents: Vec2[] = [];
  for (let i = 0; i < count; i++) {
    let tx = 0;
    let tz = 0;
    if (i > 0) {
      const a = points[i - 1]!;
      const b = points[i]!;
      const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (length > 1e-6) {
        tx += (b[0] - a[0]) / length;
        tz += (b[1] - a[1]) / length;
      }
    }
    if (i < count - 1) {
      const a = points[i]!;
      const b = points[i + 1]!;
      const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (length > 1e-6) {
        tx += (b[0] - a[0]) / length;
        tz += (b[1] - a[1]) / length;
      }
    }
    const length = Math.hypot(tx, tz);
    if (length > 1e-6) tangents.push([tx / length, tz / length]);
    else tangents.push(i > 0 ? tangents[i - 1]! : [1, 0]);
  }

  const half = width / 2;
  const leftEdges: Vec2[] = [];
  const cumulative: number[] = [0];
  for (let i = 0; i < count; i++) {
    const [tx, tz] = tangents[i]!;
    let scale = half;
    if (i < count - 1) {
      const next = tangents[i + 1]!;
      // cos(half turn angle); clamped so sharp bends cannot spike the miter.
      const cosHalf = Math.max(0.55, tx * next[0] + tz * next[1]);
      scale = half / cosHalf;
    }
    leftEdges.push([-tz * scale, tx * scale]);
    if (i > 0) {
      const a = points[i - 1]!;
      const b = points[i]!;
      cumulative.push(cumulative[i - 1]! + Math.hypot(b[0] - a[0], b[1] - a[1]));
    }
  }

  for (let i = 0; i < count - 1; i++) {
    const a = points[i]!;
    const b = points[i + 1]!;
    const la = leftEdges[i]!;
    const lb = leftEdges[i + 1]!;
    const v0 = cumulative[i]! / ROAD_TILE_METRES;
    const v1 = cumulative[i + 1]! / ROAD_TILE_METRES;
    const base = acc.vertexCount;
    acc.addVertex(a[0] + la[0], y, a[1] + la[1], 0, 1, 0, 0, v0);
    acc.addVertex(a[0] - la[0], y, a[1] - la[1], 0, 1, 0, 1, v0);
    acc.addVertex(b[0] - lb[0], y, b[1] - lb[1], 0, 1, 0, 1, v1);
    acc.addVertex(b[0] + lb[0], y, b[1] + lb[1], 0, 1, 0, 0, v1);
    acc.indices.push(base, base + 1, base + 2, base, base + 2, base + 3);
  }
}

export class MapMesh {
  readonly stats: MapWorldStats;
  private readonly scene: Scene;
  private readonly wallMeshes: Mesh[] = [];
  private readonly facadeMaterials: StandardMaterial[] = [];
  private readonly roadMeshes: Mesh[] = [];
  private readonly parkMeshes: Mesh[] = [];
  private roofMesh: Mesh | null = null;
  private groundMesh: Mesh | null = null;
  private wallTriangles = 0;
  private roofTriangles = 0;
  private roadTriangles = 0;
  private parkTriangles = 0;

  constructor(scene: Scene, map: MapData) {
    this.scene = scene;
    this.buildGround();
    this.buildBuildings(map);
    this.buildRoads(map);
    this.buildParks(map);
    this.stats = {
      buildings: map.buildings.length,
      roads: map.roads.length,
      parks: map.parks.length,
      wallTriangles: this.wallTriangles,
      roofTriangles: this.roofTriangles,
      roadTriangles: this.roadTriangles,
      parkTriangles: this.parkTriangles,
    };
  }

  /** 0 = daylight, 1 = full night glow. Also feeds the GlowLayer via emissive. */
  setWindowGlow(level: number): void {
    const glow = Math.max(0, level);
    for (const material of this.facadeMaterials) {
      material.emissiveColor.set(glow, glow, glow);
    }
  }

  addShadowCasters(generator: ShadowGenerator): void {
    for (const mesh of this.wallMeshes) generator.addShadowCaster(mesh, false);
    if (this.roofMesh) generator.addShadowCaster(this.roofMesh, false);
  }

  setEnabled(enabled: boolean): void {
    this.groundMesh?.setEnabled(enabled);
    this.roofMesh?.setEnabled(enabled);
    for (const mesh of [...this.wallMeshes, ...this.roadMeshes, ...this.parkMeshes]) {
      mesh.setEnabled(enabled);
    }
  }

  dispose(): void {
    for (const mesh of [...this.wallMeshes, ...this.roadMeshes, ...this.parkMeshes]) mesh.dispose();
    this.roofMesh?.dispose();
    this.groundMesh?.dispose();
  }

  private buildGround(): void {
    const ground = CreateGround(
      'ground',
      { width: GROUND_SIZE, height: GROUND_SIZE, subdivisions: 1 },
      this.scene,
    );
    const material = matteMaterial(this.scene, 'ground-material', 0.02);
    material.diffuseTexture = createGrainTexture(this.scene, 'ground-grain', {
      seed: 0x51c0,
      base: 214,
      spread: 22,
      streakChance: 0,
      uScale: GROUND_SIZE / 12,
      vScale: GROUND_SIZE / 12,
    });
    material.diffuseColor = new Color3(0.22, 0.27, 0.21);
    ground.material = material;
    ground.receiveShadows = true;
    ground.isPickable = false;
    this.groundMesh = ground;
  }

  private buildBuildings(map: MapData): void {
    const wallsByKind = new Map<BuildingKind, VertexAccumulator>();
    const roofs = new VertexAccumulator();
    let roofTriangles = 0;

    for (const building of map.buildings) {
      const height = building.height;
      if (!Number.isFinite(height) || height <= 0) continue;
      const ring = sanitizeRing(building.footprint);
      if (ring.length < 3) continue;

      let walls = wallsByKind.get(building.kind);
      if (!walls) {
        walls = new VertexAccumulator();
        wallsByKind.set(building.kind, walls);
      }
      addWallRing(walls, ring, height);
      roofTriangles += addFlatPolygon(roofs, ring, height, roofUv(ring));
    }

    for (const kind of BUILDING_KINDS) {
      const walls = wallsByKind.get(kind);
      if (!walls || walls.vertexCount === 0) continue;

      const textures = createFacadeTextures(this.scene, kind);
      textures.diffuse.anisotropicFilteringLevel = 4;
      const material = matteMaterial(this.scene, `facade-${kind}`, 0.05);
      material.diffuseTexture = textures.diffuse;
      material.emissiveTexture = textures.emissive;
      const tint = FACADE_TINT[kind];
      material.diffuseColor = new Color3(tint[0], tint[1], tint[2]);
      material.emissiveColor = new Color3(0, 0, 0);
      material.specularPower = 64;

      const mesh = walls.toMesh(`walls-${kind}`, this.scene, material);
      this.wallMeshes.push(mesh);
      this.facadeMaterials.push(material);
      this.wallTriangles += walls.triangleCount;
    }

    if (roofs.vertexCount > 0) {
      const roofMaterial = matteMaterial(this.scene, 'roof-concrete', 0.03);
      roofMaterial.diffuseColor = new Color3(0.42, 0.41, 0.39);
      this.roofMesh = roofs.toMesh('roofs', this.scene, roofMaterial);
    }
    this.roofTriangles += roofTriangles;
  }

  private buildRoads(map: MapData): void {
    const bufferByClass = new Map<RoadClass, VertexAccumulator>();
    for (const road of map.roads) {
      if (!ROAD_LOOK[road.class]) continue;
      let acc = bufferByClass.get(road.class);
      if (!acc) {
        acc = new VertexAccumulator();
        bufferByClass.set(road.class, acc);
      }
      addRoadRibbon(acc, road.points, road.width, ROAD_LOOK[road.class].y);
    }

    const grain = createGrainTexture(this.scene, 'road-grain', {
      seed: 0xa5fa17,
      base: 222,
      spread: 22,
      streakChance: 0.4,
    });
    grain.anisotropicFilteringLevel = 4;

    for (const roadClass of ROAD_CLASSES) {
      const acc = bufferByClass.get(roadClass);
      if (!acc || acc.vertexCount === 0) continue;
      const look = ROAD_LOOK[roadClass];
      const material = matteMaterial(this.scene, `road-${roadClass}`, 0.07);
      material.diffuseTexture = grain;
      material.diffuseColor = new Color3(look.color[0], look.color[1], look.color[2]);
      material.specularPower = 32;
      const mesh = acc.toMesh(`roads-${roadClass}`, this.scene, material);
      this.roadMeshes.push(mesh);
      this.roadTriangles += acc.triangleCount;
    }
  }

  private buildParks(map: MapData): void {
    const acc = new VertexAccumulator();
    for (const park of map.parks) {
      const ring = sanitizeRing(park.footprint);
      if (ring.length < 3) continue;
      addFlatPolygon(acc, ring, PARK_Y, (x, z) => [x / PARK_TILE_METRES, z / PARK_TILE_METRES]);
    }
    if (acc.vertexCount === 0) return;

    const material = matteMaterial(this.scene, 'park-grass', 0.02);
    material.diffuseTexture = createGrainTexture(this.scene, 'park-grain', {
      seed: 0x9a2c,
      base: 214,
      spread: 30,
      streakChance: 0.2,
    });
    material.diffuseColor = new Color3(0.21, 0.36, 0.18);
    const mesh = acc.toMesh('parks', this.scene, material);
    this.parkMeshes.push(mesh);
    this.parkTriangles += acc.triangleCount;
  }
}
