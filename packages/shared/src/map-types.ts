/** Data shapes shared by the map pipeline, sim and web app. Coordinates are metres in world space (+X east, -Z north). */

export type Vec2 = [x: number, z: number];

/** Axis-aligned collider as [minX, minZ, maxX, maxZ]. */
export type ColliderBox = [minX: number, minZ: number, maxX: number, maxZ: number];

export type BuildingKind =
  | 'commercial'
  | 'residential'
  | 'education'
  | 'religious'
  | 'industrial'
  | 'other';

export type RoadClass = 'major' | 'local' | 'foot';

export type HeightSource = 'height' | 'levels' | 'temporal-2023' | 'reference' | 'fallback';

export interface MapBounds {
  minX: number;
  maxX: number;
  minZ: number;
  maxZ: number;
}

export interface BBox {
  south: number;
  west: number;
  north: number;
  east: number;
}

export interface BuildingDef {
  id: string;
  name?: string;
  kind: BuildingKind;
  height: number;
  heightSource?: HeightSource;
  /** Only present on curated reference overrides. */
  storeys?: number;
  archetype?: string;
  heightConfidence?: 'high' | 'medium' | 'low';
  footprint: Vec2[];
  collider: ColliderBox;
}

export interface RoadDef {
  id: string;
  name?: string;
  class: RoadClass;
  width: number;
  points: Vec2[];
}

export interface PoiDef {
  id: string;
  name: string;
  kind: string;
  x: number;
  z: number;
}

/** A closed loop polyline for ambient traffic. */
export interface RouteDef {
  id: string;
  points: Vec2[];
  speed: number;
}

export interface ParkDef {
  id: string;
  name?: string;
  footprint: Vec2[];
}

export interface SpawnPoint {
  x: number;
  z: number;
  heading: number;
}

export interface MapCounts {
  buildings: number;
  roads: number;
  pois: number;
  routes: number;
  parks: number;
}

export interface MapMeta {
  name: string;
  bbox: BBox;
  origin: { lat: number; lon: number };
  attribution: string;
  license: string;
  generatedAt: string;
  counts: MapCounts;
}

export interface MapData {
  meta: MapMeta;
  bounds: MapBounds;
  spawn: SpawnPoint;
  buildings: BuildingDef[];
  roads: RoadDef[];
  pois: PoiDef[];
  routes: RouteDef[];
  parks: ParkDef[];
}
