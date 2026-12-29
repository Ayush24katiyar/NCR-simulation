import earcut from 'earcut';
import type { ShadowGenerator } from '@babylonjs/core/Lights/Shadows/shadowGenerator';
import type { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import { Mesh } from '@babylonjs/core/Meshes/mesh';
import { VertexData } from '@babylonjs/core/Meshes/mesh.vertexData';
import type { Scene } from '@babylonjs/core/scene';
import type {
  BuildingKind,
  ColliderBox,
  MapData,
  RoadClass,
  Vec2,
} from '@ncr/shared';
import type { SharedMaterials } from './SharedMaterials';
import {
  BUILDING_KINDS,
  PARK_TILE_METRES,
  PARK_Y,
  ROAD_CLASSES,
  ROAD_LOOK,
  ROAD_TILE_METRES,
} from './SharedMaterials';
import {
  localToWorld,
  type WorldChunkDef,
  type WorldManifest,
  type WorldOffset,
} from './WorldManifest';
import { BAY_METRES, FACADE_BAYS, FACADE_FLOORS, FLOOR_METRES } from './textures';

/**
 * Turns one chunk's raw MapData into a scene fragment. Geometry is authored in
 * the chunk's local map coordinates and the fragment's meshes are translated to
 * `chunk.worldOffset`, so `worldPoint = localMapPoint + worldOffset`.
 *
 * Ownership clipping: a chunk keeps only the geometry its worldBounds own under
 * the manifest's priority order (see WorldManifest.ownerAt). Buildings and
 * parks are tested at their collider/centroid; roads are resampled at <= 4 m,
 * refined at exact ownership crossings, and only quads whose midpoint is owned
 * are emitted.
 */

/** Roads are subdivided to at most this spacing before ownership is assigned. */
export const ROAD_SAMPLE_M = 4;
const ROAD_MIN_POINT_SPACING_M = 0.05;
const SAMPLE_DEDUPE_M = 1e-3;

export interface ChunkBuildStats {
  keptBuildings: number;
  droppedBuildings: number;
  keptRoads: number;
  droppedRoads: number;
  keptParks: number;
  droppedParks: number;
  wallTriangles: number;
  roofTriangles: number;
  roadTriangles: number;
  parkTriangles: number;
}

export interface ChunkFragment {
  readonly slug: string;
  readonly offset: WorldOffset;
  /** Every owned mesh in the chunk (walls, roofs, roads, parks). */
  readonly meshes: readonly Mesh[];
  readonly wallMeshes: readonly Mesh[];
  readonly roofMesh: Mesh | null;
  readonly roadMeshes: readonly Mesh[];
  readonly parkMeshes: readonly Mesh[];
  /** World-space AABBs of owned buildings. */
  readonly colliders: readonly ColliderBox[];
  readonly stats: ChunkBuildStats;
  setEnabled(enabled: boolean): void;
  addShadowCasters(generator: ShadowGenerator): void;
  removeShadowCasters(generator: ShadowGenerator): void;
  dispose(): void;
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

  toMesh(name: string, scene: Scene, material: StandardMaterial, offset: WorldOffset): Mesh {
    for (const value of this.positions) {
      if (!Number.isFinite(value)) {
        throw new Error(`ChunkBuilder: non-finite vertex position while building "${name}"`);
      }
    }
    const mesh = new Mesh(name, scene);
    const vertexData = new VertexData();
    vertexData.positions = this.positions;
    vertexData.normals = this.normals;
    vertexData.uvs = this.uvs;
    vertexData.indices = this.indices;
    vertexData.applyToMesh(mesh);
    mesh.position.set(offset.x, 0, offset.z);
    mesh.material = material;
    mesh.receiveShadows = true;
    mesh.isPickable = false;
    return mesh;
  }
}

function isFinitePoint(point: Vec2 | undefined): point is Vec2 {
  return (
    Array.isArray(point) &&
    point.length >= 2 &&
    Number.isFinite(point[0]) &&
    Number.isFinite(point[1])
  );
}

function sanitizeRing(points: readonly Vec2[] | undefined): Vec2[] {
  if (!Array.isArray(points)) return [];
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

/** Area centroid, falling back to the vertex average for degenerate rings. */
function ringCentroid(ring: readonly Vec2[]): Vec2 {
  const area = signedAreaXZ(ring);
  if (Math.abs(area) > 1e-6) {
    let cx = 0;
    let cz = 0;
    for (let i = 0; i < ring.length; i++) {
      const a = ring[i]!;
      const b = ring[(i + 1) % ring.length]!;
      const cross = a[0] * b[1] - b[0] * a[1];
      cx += (a[0] + b[0]) * cross;
      cz += (a[1] + b[1]) * cross;
    }
    return [cx / (6 * area), cz / (6 * area)];
  }
  let sx = 0;
  let sz = 0;
  for (const [x, z] of ring) {
    sx += x;
    sz += z;
  }
  return [sx / ring.length, sz / ring.length];
}

function sanitizeCollider(collider: ColliderBox | undefined, ring: readonly Vec2[]): ColliderBox | null {
  if (Array.isArray(collider) && collider.length === 4) {
    const values = [collider[0], collider[1], collider[2], collider[3]];
    if (values.every((value) => typeof value === 'number' && Number.isFinite(value))) {
      const x0 = Math.min(collider[0], collider[2]);
      const x1 = Math.max(collider[0], collider[2]);
      const z0 = Math.min(collider[1], collider[3]);
      const z1 = Math.max(collider[1], collider[3]);
      return [x0, z0, x1, z1];
    }
  }
  if (ring.length < 3) return null;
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
  return [minX, minZ, maxX, maxZ];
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

interface RoadSample {
  x: number;
  z: number;
  wx: number;
  wz: number;
}

/**
 * Emits owned road ribbon quads. The polyline is subdivided to <= ROAD_SAMPLE_M
 * in world space, sampled for ownership, and refined with a binary search at
 * every ownership transition so the seam falls exactly on the shared boundary.
 * Tangents/left edges are computed over the whole (overhanging) road so both
 * neighbours derive the same edge vertices at the crossing.
 */
function addOwnedRoadRibbon(
  acc: VertexAccumulator,
  rawPoints: readonly Vec2[],
  offset: WorldOffset,
  manifest: WorldManifest,
  slug: string,
  width: number,
  y: number,
): number {
  if (!(width > 0) || !Array.isArray(rawPoints)) return 0;
  const clean: Vec2[] = [];
  for (const point of rawPoints) {
    if (!isFinitePoint(point)) continue;
    const previous = clean[clean.length - 1];
    if (previous && Math.hypot(point[0] - previous[0], point[1] - previous[1]) < ROAD_MIN_POINT_SPACING_M) {
      continue;
    }
    clean.push(point);
  }
  if (clean.length < 2) return 0;

  const ox = offset.x;
  const oz = offset.z;
  const samples: { x: number; z: number }[] = [];
  for (let i = 0; i < clean.length - 1; i++) {
    const a = clean[i]!;
    const b = clean[i + 1]!;
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const steps = Math.max(1, Math.ceil(length / ROAD_SAMPLE_M));
    for (let k = 0; k < steps; k++) {
      const t = k / steps;
      samples.push({ x: a[0] + (b[0] - a[0]) * t, z: a[1] + (b[1] - a[1]) * t });
    }
  }
  const last = clean[clean.length - 1]!;
  samples.push({ x: last[0], z: last[1] });

  const owners = samples.map((sample) => manifest.ownerAt(sample.x + ox, sample.z + oz));

  // Insert exact ownership crossings as extra samples.
  const refined: RoadSample[] = [];
  const pushSample = (x: number, z: number): void => {
    const wx = x + ox;
    const wz = z + oz;
    const previous = refined[refined.length - 1];
    if (previous && Math.hypot(previous.wx - wx, previous.wz - wz) < SAMPLE_DEDUPE_M) return;
    refined.push({ x, z, wx, wz });
  };
  for (let i = 0; i < samples.length - 1; i++) {
    const a = samples[i]!;
    const b = samples[i + 1]!;
    pushSample(a.x, a.z);
    if (owners[i] !== owners[i + 1]) {
      let lo = 0;
      let hi = 1;
      for (let iteration = 0; iteration < 16; iteration++) {
        const mid = (lo + hi) / 2;
        const mx = a.x + (b.x - a.x) * mid + ox;
        const mz = a.z + (b.z - a.z) * mid + oz;
        if (manifest.ownerAt(mx, mz) === owners[i]) lo = mid;
        else hi = mid;
      }
      const t = (lo + hi) / 2;
      pushSample(a.x + (b.x - a.x) * t, a.z + (b.z - a.z) * t);
    }
  }
  const tail = samples[samples.length - 1]!;
  pushSample(tail.x, tail.z);
  if (refined.length < 2) return 0;

  const count = refined.length;
  const tangents: Vec2[] = [];
  for (let i = 0; i < count; i++) {
    let tx = 0;
    let tz = 0;
    if (i > 0) {
      const a = refined[i - 1]!;
      const b = refined[i]!;
      const length = Math.hypot(b.x - a.x, b.z - a.z);
      if (length > 1e-6) {
        tx += (b.x - a.x) / length;
        tz += (b.z - a.z) / length;
      }
    }
    if (i < count - 1) {
      const a = refined[i]!;
      const b = refined[i + 1]!;
      const length = Math.hypot(b.x - a.x, b.z - a.z);
      if (length > 1e-6) {
        tx += (b.x - a.x) / length;
        tz += (b.z - a.z) / length;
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
      const a = refined[i - 1]!;
      const b = refined[i]!;
      cumulative.push(cumulative[i - 1]! + Math.hypot(b.x - a.x, b.z - a.z));
    }
  }

  let emitted = 0;
  for (let i = 0; i < count - 1; i++) {
    const a = refined[i]!;
    const b = refined[i + 1]!;
    // Segment ownership: midpoint of the (boundary-refined) sub-segment.
    if (manifest.ownerAt((a.wx + b.wx) / 2, (a.wz + b.wz) / 2) !== slug) continue;
    if (Math.hypot(b.x - a.x, b.z - a.z) < 1e-4) continue;
    const la = leftEdges[i]!;
    const lb = leftEdges[i + 1]!;
    const v0 = cumulative[i]! / ROAD_TILE_METRES;
    const v1 = cumulative[i + 1]! / ROAD_TILE_METRES;
    const base = acc.vertexCount;
    acc.addVertex(a.x + la[0], y, a.z + la[1], 0, 1, 0, 0, v0);
    acc.addVertex(a.x - la[0], y, a.z - la[1], 0, 1, 0, 1, v0);
    acc.addVertex(b.x - lb[0], y, b.z - lb[1], 0, 1, 0, 1, v1);
    acc.addVertex(b.x + lb[0], y, b.z + lb[1], 0, 1, 0, 0, v1);
    acc.indices.push(base, base + 1, base + 2, base, base + 2, base + 3);
    emitted++;
  }
  return emitted;
}

export function buildChunkFragment(
  scene: Scene,
  materials: SharedMaterials,
  manifest: WorldManifest,
  chunk: WorldChunkDef,
  map: MapData,
): ChunkFragment {
  const slug = chunk.slug;
  const offset = chunk.worldOffset;
  const meshes: Mesh[] = [];
  const wallMeshes: Mesh[] = [];
  const roadMeshes: Mesh[] = [];
  const parkMeshes: Mesh[] = [];
  let roofMesh: Mesh | null = null;
  const colliders: ColliderBox[] = [];

  const stats: ChunkBuildStats = {
    keptBuildings: 0,
    droppedBuildings: 0,
    keptRoads: 0,
    droppedRoads: 0,
    keptParks: 0,
    droppedParks: 0,
    wallTriangles: 0,
    roofTriangles: 0,
    roadTriangles: 0,
    parkTriangles: 0,
  };

  // --- Buildings: keep only those whose collider centre is owned here. ---
  const wallsByKind = new Map<BuildingKind, VertexAccumulator>();
  const roofs = new VertexAccumulator();
  for (const building of map.buildings) {
    const height = building.height;
    const ring = sanitizeRing(building.footprint);
    const collider = sanitizeCollider(building.collider, ring);
    if (!Number.isFinite(height) || height <= 0 || ring.length < 3 || !collider) {
      stats.droppedBuildings++;
      continue;
    }
    const centerLocalX = (collider[0] + collider[2]) / 2;
    const centerLocalZ = (collider[1] + collider[3]) / 2;
    const centerWorld = localToWorld(chunk, centerLocalX, centerLocalZ);
    if (manifest.ownerAt(centerWorld.x, centerWorld.z) !== slug) {
      stats.droppedBuildings++;
      continue;
    }

    let walls = wallsByKind.get(building.kind);
    if (!walls) {
      walls = new VertexAccumulator();
      wallsByKind.set(building.kind, walls);
    }
    addWallRing(walls, ring, height);
    stats.roofTriangles += addFlatPolygon(roofs, ring, height, roofUv(ring));
    stats.keptBuildings++;
    colliders.push([
      collider[0] + offset.x,
      collider[1] + offset.z,
      collider[2] + offset.x,
      collider[3] + offset.z,
    ]);
  }

  for (const kind of BUILDING_KINDS) {
    const walls = wallsByKind.get(kind);
    if (!walls || walls.vertexCount === 0) continue;
    const mesh = walls.toMesh(`${slug}:walls-${kind}`, scene, materials.facade[kind], offset);
    wallMeshes.push(mesh);
    meshes.push(mesh);
    stats.wallTriangles += walls.triangleCount;
  }
  if (roofs.vertexCount > 0) {
    roofMesh = roofs.toMesh(`${slug}:roofs`, scene, materials.roof, offset);
    meshes.push(roofMesh);
  }

  // --- Roads: subdivide to <= 4 m and clip at ownership boundaries. ---
  const bufferByClass = new Map<RoadClass, VertexAccumulator>();
  for (const road of map.roads) {
    const look = ROAD_LOOK[road.class];
    if (!look) {
      stats.droppedRoads++;
      continue;
    }
    let acc = bufferByClass.get(road.class);
    if (!acc) {
      acc = new VertexAccumulator();
      bufferByClass.set(road.class, acc);
    }
    const emitted = addOwnedRoadRibbon(acc, road.points, offset, manifest, slug, road.width, look.y);
    if (emitted > 0) stats.keptRoads++;
    else stats.droppedRoads++;
  }
  for (const roadClass of ROAD_CLASSES) {
    const acc = bufferByClass.get(roadClass);
    if (!acc || acc.vertexCount === 0) continue;
    const mesh = acc.toMesh(`${slug}:roads-${roadClass}`, scene, materials.road[roadClass], offset);
    roadMeshes.push(mesh);
    meshes.push(mesh);
    stats.roadTriangles += acc.triangleCount;
  }

  // --- Parks: centroid ownership, world-space UVs so grain tiles across seams. ---
  const parks = new VertexAccumulator();
  for (const park of map.parks) {
    const ring = sanitizeRing(park.footprint);
    if (ring.length < 3) {
      stats.droppedParks++;
      continue;
    }
    const [localX, localZ] = ringCentroid(ring);
    const world = localToWorld(chunk, localX, localZ);
    if (manifest.ownerAt(world.x, world.z) !== slug) {
      stats.droppedParks++;
      continue;
    }
    stats.keptParks++;
    stats.parkTriangles += addFlatPolygon(parks, ring, PARK_Y, (x, z) => [
      (x + offset.x) / PARK_TILE_METRES,
      (z + offset.z) / PARK_TILE_METRES,
    ]);
  }
  if (parks.vertexCount > 0) {
    const mesh = parks.toMesh(`${slug}:parks`, scene, materials.park, offset);
    parkMeshes.push(mesh);
    meshes.push(mesh);
  }

  const fragment: ChunkFragment = {
    slug,
    offset,
    meshes,
    wallMeshes,
    roofMesh,
    roadMeshes,
    parkMeshes,
    colliders,
    stats,
    setEnabled(enabled: boolean): void {
      for (const mesh of meshes) mesh.setEnabled(enabled);
    },
    addShadowCasters(generator: ShadowGenerator): void {
      for (const mesh of wallMeshes) generator.addShadowCaster(mesh, false);
      if (roofMesh) generator.addShadowCaster(roofMesh, false);
    },
    removeShadowCasters(generator: ShadowGenerator): void {
      for (const mesh of wallMeshes) generator.removeShadowCaster(mesh, false);
      if (roofMesh) generator.removeShadowCaster(roofMesh, false);
    },
    dispose(): void {
      for (const mesh of meshes) mesh.dispose();
    },
  };
  return fragment;
}
