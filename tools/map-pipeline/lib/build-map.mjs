// Generic raw OSM snapshot -> static map JSON (MapData) conversion.
// Sector-specific values (bbox, origin, spawn, name, routing) come from a
// validated sector config (see lib/config.mjs).

import { makeProjector } from './geo.mjs';

export const BOUNDS_MARGIN_M = 30;
export const ROAD_KEEP_MARGIN_M = 80;
export const MIN_BUILDING_AREA_M2 = 4;
export const MIN_PARK_AREA_M2 = 10;
export const POINT_EPSILON_M = 0.05;
export const DEFAULT_PARK_MAX_AREA_M2 = 250000;
export const MIN_BUILDING_HEIGHT_M = 3;
export const MAX_BUILDING_HEIGHT_M = 350;
const MAX_OSM_HEIGHT_TAG_M = 350;
const MAX_OSM_LEVELS = 80;
const MIN_TEMPORAL_HEIGHT_M = 3;
const MAX_TEMPORAL_HEIGHT_M = 90;
const REFERENCE_CONFIDENCES = new Set(['high', 'medium', 'low']);

// ---------------------------------------------------------------------------
// Small helpers
// ---------------------------------------------------------------------------

const clamp = (value, min, max) => (value < min ? min : value > max ? max : value);
const round1 = (value) => Math.round(value * 10) / 10;
const round2 = (value) => Math.round(value * 100) / 100;

/** FNV-1a hash of a stable id, mixed into a uint32. */
function hashId(value) {
  let hash = 0x811c9dc5;
  for (let i = 0; i < value.length; i++) {
    hash ^= value.charCodeAt(i);
    hash = Math.imul(hash, 0x01000193);
  }
  return hash >>> 0;
}

/** Deterministic 0..1 value for a stable id (same mixer as the fallback heights). */
function hashUnit(value) {
  let t = (hashId(value) + 0x6d2b79f5) >>> 0;
  t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
}

function cleanName(value) {
  if (typeof value !== 'string') return undefined;
  const trimmed = value.trim();
  return trimmed.length > 0 ? trimmed : undefined;
}

function insideBounds(x, z, bounds, margin = 0) {
  return (
    x >= bounds.minX - margin &&
    x <= bounds.maxX + margin &&
    z >= bounds.minZ - margin &&
    z <= bounds.maxZ + margin
  );
}

/** Project an OSM geometry list [{lat, lon}, ...] into raw world [x, z] pairs. */
function projectGeometry(geometry, project) {
  const points = [];
  for (const node of geometry) {
    if (!node || !Number.isFinite(node.lat) || !Number.isFinite(node.lon)) continue;
    points.push(project(node.lat, node.lon));
  }
  return points;
}

function uniqueCoordinateCount(geometry) {
  const seen = new Set();
  for (const node of geometry) {
    if (!node || !Number.isFinite(node.lat) || !Number.isFinite(node.lon)) continue;
    seen.add(`${node.lat.toFixed(7)},${node.lon.toFixed(7)}`);
  }
  return seen.size;
}

/** Drop points closer than POINT_EPSILON_M to the previous kept point. */
function dedupeConsecutive(points) {
  const out = [];
  for (const p of points) {
    const prev = out[out.length - 1];
    if (prev && Math.hypot(p[0] - prev[0], p[1] - prev[1]) <= POINT_EPSILON_M) continue;
    out.push(p);
  }
  return out;
}

/** Closed ring cleanup: consecutive duplicates removed and the repeated closing point dropped. */
function cleanRing(points) {
  const out = dedupeConsecutive(points);
  if (out.length > 1) {
    const first = out[0];
    const last = out[out.length - 1];
    if (Math.hypot(last[0] - first[0], last[1] - first[1]) <= POINT_EPSILON_M) out.pop();
  }
  return out;
}

function ringArea(ring) {
  let sum = 0;
  for (let i = 0; i < ring.length; i++) {
    const a = ring[i];
    const b = ring[(i + 1) % ring.length];
    sum += a[0] * b[1] - b[0] * a[1];
  }
  return Math.abs(sum) / 2;
}

function ringCentroid(ring) {
  let twiceArea = 0;
  let cx = 0;
  let cz = 0;
  for (let i = 0; i < ring.length; i++) {
    const a = ring[i];
    const b = ring[(i + 1) % ring.length];
    const cross = a[0] * b[1] - b[0] * a[1];
    twiceArea += cross;
    cx += (a[0] + b[0]) * cross;
    cz += (a[1] + b[1]) * cross;
  }
  if (Math.abs(twiceArea) < 1e-9) {
    const avg = ring.reduce((acc, p) => [acc[0] + p[0], acc[1] + p[1]], [0, 0]);
    return [avg[0] / ring.length, avg[1] / ring.length];
  }
  return [cx / (3 * twiceArea), cz / (3 * twiceArea)];
}

export function polylineLength(points, closed = false) {
  let length = 0;
  const last = closed ? points.length : points.length - 1;
  for (let i = 0; i < last; i++) {
    const a = points[i];
    const b = points[(i + 1) % points.length];
    length += Math.hypot(b[0] - a[0], b[1] - a[1]);
  }
  return length;
}

/**
 * Liang-Barsky segment/axis-aligned-rectangle clip. Returns [t0, t1] along
 * a -> b that lies inside rect, or null when the segment misses it.
 */
function clipSegmentToRect(a, b, rect) {
  let t0 = 0;
  let t1 = 1;
  const dx = b[0] - a[0];
  const dz = b[1] - a[1];
  const p = [-dx, dx, -dz, dz];
  const q = [a[0] - rect.minX, rect.maxX - a[0], a[1] - rect.minZ, rect.maxZ - a[1]];
  for (let i = 0; i < 4; i++) {
    if (p[i] === 0) {
      if (q[i] < 0) return null;
      continue;
    }
    const r = q[i] / p[i];
    if (p[i] < 0) {
      if (r > t1) return null;
      if (r > t0) t0 = r;
    } else {
      if (r < t0) return null;
      if (r < t1) t1 = r;
    }
  }
  if (t0 > t1) return null;
  return [t0, t1];
}

/**
 * Trim a polyline to rect by clipping each segment. A way that leaves and
 * re-enters yields separate runs; only the longest contiguous in-bounds run is
 * kept.
 */
function trimPolylineToRect(points, rect) {
  const runs = [];
  let current = null;
  for (let i = 0; i < points.length - 1; i++) {
    const a = points[i];
    const b = points[i + 1];
    const clip = clipSegmentToRect(a, b, rect);
    if (!clip) {
      current = null;
      continue;
    }
    const [t0, t1] = clip;
    if (t1 - t0 <= 1e-12) continue;
    const dx = b[0] - a[0];
    const dz = b[1] - a[1];
    const p0 = [a[0] + dx * t0, a[1] + dz * t0];
    const p1 = [a[0] + dx * t1, a[1] + dz * t1];
    const last = current?.[current.length - 1];
    if (last && Math.hypot(p0[0] - last[0], p0[1] - last[1]) <= 1e-6) {
      if (Math.hypot(p1[0] - last[0], p1[1] - last[1]) > 1e-9) current.push(p1);
    } else {
      current = [p0, p1];
      runs.push(current);
    }
  }
  let best = null;
  let bestLength = 0;
  for (const run of runs) {
    const cleaned = dedupeConsecutive(run);
    if (cleaned.length < 2) continue;
    const length = polylineLength(cleaned);
    if (length > bestLength) {
      best = cleaned;
      bestLength = length;
    }
  }
  return best;
}

/** Split a polyline into consecutive chunks no longer than maxLength metres. */
function splitPolyline(points, maxLength) {
  if (!(polylineLength(points) > maxLength)) return [points];
  const chunks = [];
  let current = [points[0]];
  let currentLength = 0;
  for (let i = 0; i < points.length - 1; i++) {
    const segEnd = points[i + 1];
    let start = points[i];
    let segLength = Math.hypot(segEnd[0] - start[0], segEnd[1] - start[1]);
    while (segLength > 0 && currentLength + segLength > maxLength + 1e-9) {
      const remaining = maxLength - currentLength;
      if (remaining > 1e-9) {
        const fraction = remaining / segLength;
        const cut = [
          start[0] + (segEnd[0] - start[0]) * fraction,
          start[1] + (segEnd[1] - start[1]) * fraction,
        ];
        current.push(cut);
        chunks.push(current);
        current = [cut];
        currentLength = 0;
        start = cut;
        segLength = Math.hypot(segEnd[0] - start[0], segEnd[1] - start[1]);
      } else {
        // Current chunk already sits at maxLength: close it before cutting.
        chunks.push(current);
        current = [start];
        currentLength = 0;
      }
    }
    if (segLength > 1e-9) {
      current.push(segEnd);
      currentLength += segLength;
    }
  }
  if (current.length >= 2) chunks.push(current);
  return chunks;
}

/** Number of route points sitting exactly on the map bounds edges. */
function edgePointCount(points, bounds) {
  let count = 0;
  for (const [x, z] of points) {
    if (x === bounds.minX || x === bounds.maxX || z === bounds.minZ || z === bounds.maxZ) count++;
  }
  return count;
}

/** Geometry coordinates for a way or relation (nodes carry lat/lon directly). */
function collectGeometry(element) {
  if (element.type === 'way') return Array.isArray(element.geometry) ? element.geometry : [];
  if (element.type === 'relation' && Array.isArray(element.members)) {
    const coords = [];
    for (const member of element.members) {
      if (Array.isArray(member.geometry)) coords.push(...member.geometry);
    }
    return coords;
  }
  return [];
}

// ---------------------------------------------------------------------------
// Tag mapping
// ---------------------------------------------------------------------------

const COMMERCIAL_BUILDINGS = new Set(['commercial', 'retail', 'supermarket', 'mall', 'kiosk']);
const RESIDENTIAL_BUILDINGS = new Set(['residential', 'apartments', 'house', 'dormitory']);
const EDUCATION_BUILDINGS = new Set(['school', 'university', 'college', 'kindergarten']);
const RELIGIOUS_BUILDINGS = new Set([
  'church',
  'temple',
  'mosque',
  'hindu_temple',
  'muslim',
  'religious',
]);
const INDUSTRIAL_BUILDINGS = new Set(['industrial', 'warehouse', 'garage']);

function buildingKind(tags) {
  const building = (tags.building || '').toLowerCase();
  if (COMMERCIAL_BUILDINGS.has(building) || tags.shop) return 'commercial';
  if (RESIDENTIAL_BUILDINGS.has(building)) return 'residential';
  if (EDUCATION_BUILDINGS.has(building)) return 'education';
  if (RELIGIOUS_BUILDINGS.has(building)) return 'religious';
  if (INDUSTRIAL_BUILDINGS.has(building)) return 'industrial';
  return 'other';
}

/** Closed landuse rings from the raw snapshot, used for opt-in kind inference. */
function collectLandusePolygons(elements, project) {
  const polygons = [];
  for (const element of elements) {
    if (element.type !== 'way' || !element.tags?.landuse) continue;
    const geometry = collectGeometry(element);
    if (geometry.length < 4) continue;
    const first = geometry[0];
    const last = geometry[geometry.length - 1];
    if (!first || !last || first.lat !== last.lat || first.lon !== last.lon) continue;
    const ring = cleanRing(projectGeometry(geometry, project));
    if (ring.length < 3) continue;
    const area = ringArea(ring);
    if (!(area > 0)) continue;
    polygons.push({ landuse: element.tags.landuse.trim().toLowerCase(), ring, area });
  }
  return polygons;
}

function pointInRing(x, z, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, zi] = ring[i];
    const [xj, zj] = ring[j];
    if (zi > z !== zj > z && x < ((xj - xi) * (z - zi)) / (zj - zi) + xi) {
      inside = !inside;
    }
  }
  return inside;
}

/** Smallest-area landuse polygon containing the point, mapped to a building kind. */
function inferKindFromLanduse(x, z, landusePolygons) {
  let best = null;
  for (const polygon of landusePolygons) {
    if (!pointInRing(x, z, polygon.ring)) continue;
    if (!best || polygon.area < best.area) best = polygon;
  }
  if (!best) return null;
  if (best.landuse === 'residential') return 'residential';
  if (best.landuse === 'industrial') return 'industrial';
  if (best.landuse === 'commercial' || best.landuse === 'retail') return 'commercial';
  return null;
}

/** Fallback massing ranges [min, max] in metres for buildings without usable height data. */
export const FALLBACK_HEIGHT_M = {
  commercial: [8, 14],
  residential: [9, 16],
  education: [10, 16],
  religious: [9, 16],
  industrial: [6, 10],
  other: [7, 12],
};

function parseMetres(value) {
  if (typeof value !== 'string') return null;
  const match = value.trim().match(/^([0-9]+(?:\.[0-9]+)?)\s*(m|metres?|meters?|ft|feet|')?/i);
  if (!match) return null;
  let metres = Number(match[1]);
  const unit = (match[2] || 'm').toLowerCase();
  if (unit === 'ft' || unit === 'feet' || unit === "'") metres *= 0.3048;
  return Number.isFinite(metres) ? metres : null;
}

/**
 * Index curated reference overrides by OSM id. Accepts either an object keyed
 * by id (values may omit `id`) or an array of entries with an `id` field, or a
 * pre-built Map. Invalid entries fail loudly so bad reference data cannot
 * silently change heights.
 */
export function indexReferenceBuildings(raw) {
  if (raw instanceof Map) return raw;
  const map = new Map();
  if (raw === undefined || raw === null) return map;
  let entries;
  if (Array.isArray(raw)) {
    entries = raw.map((entry) => [entry?.id, entry]);
  } else if (typeof raw === 'object') {
    entries = Object.entries(raw);
  } else {
    throw new Error('Reference buildings must be an object keyed by OSM id or an array of entries');
  }
  for (const [key, entry] of entries) {
    if (!entry || typeof entry !== 'object' || Array.isArray(entry)) {
      throw new Error(`Invalid reference building ${JSON.stringify(key)}: expected an object`);
    }
    const id = typeof entry.id === 'string' && entry.id.length > 0 ? entry.id : key;
    if (typeof id !== 'string' || !/^(way|node|relation)\/\d+$/.test(id)) {
      throw new Error(`Invalid reference building id ${JSON.stringify(id)}`);
    }
    if (!Number.isFinite(entry.heightM) || entry.heightM <= 0) {
      throw new Error(`Reference building ${id}: heightM must be a positive finite number`);
    }
    if (entry.confidence !== undefined && !REFERENCE_CONFIDENCES.has(entry.confidence)) {
      throw new Error(`Reference building ${id}: confidence must be high, medium or low`);
    }
    if (map.has(id)) throw new Error(`Duplicate reference building id ${id}`);
    map.set(id, { ...entry, id });
  }
  return map;
}

/** Lookup table for temporal heights, accepting the full extractor JSON. */
function temporalBuildingsLookup(temporal) {
  if (!temporal || typeof temporal !== 'object') return null;
  if (temporal.buildings && typeof temporal.buildings === 'object' && !Array.isArray(temporal.buildings)) {
    return temporal.buildings;
  }
  return temporal;
}

/** Usable temporal p75 in metres, or null when the record must not be trusted. */
function temporalHeight(id, temporalLookup) {
  if (!temporalLookup) return null;
  const record = temporalLookup[id];
  if (!record || typeof record !== 'object') return null;
  const flagged = Array.isArray(record.flags) && record.flags.length > 0;
  if (record.usable !== true || record.status !== 'ok' || flagged) return null;
  if (!Number.isFinite(record.p75)) return null;
  if (record.p75 < MIN_TEMPORAL_HEIGHT_M || record.p75 > MAX_TEMPORAL_HEIGHT_M) return null;
  return record.p75;
}

/**
 * Height precedence: reference override, OSM height tag, OSM levels, usable
 * temporal 2023 p75, then deterministic kind fallback. Clamped to 3..350 m.
 */
function buildingHeight(tags, kind, id, referenceEntry, temporalLookup) {
  if (referenceEntry) {
    return {
      height: clamp(round1(referenceEntry.heightM), MIN_BUILDING_HEIGHT_M, MAX_BUILDING_HEIGHT_M),
      heightSource: 'reference',
      ...(Number.isFinite(referenceEntry.storeys) && referenceEntry.storeys > 0
        ? { storeys: referenceEntry.storeys }
        : {}),
      ...(typeof referenceEntry.archetype === 'string' && referenceEntry.archetype.trim().length > 0
        ? { archetype: referenceEntry.archetype.trim() }
        : {}),
      ...(REFERENCE_CONFIDENCES.has(referenceEntry.confidence)
        ? { heightConfidence: referenceEntry.confidence }
        : {}),
    };
  }
  const tagged = parseMetres(tags.height);
  if (tagged !== null && tagged >= 2 && tagged <= MAX_OSM_HEIGHT_TAG_M) {
    return {
      height: clamp(round1(tagged), MIN_BUILDING_HEIGHT_M, MAX_BUILDING_HEIGHT_M),
      heightSource: 'height',
    };
  }
  const levels = Number.parseFloat(tags['building:levels']);
  if (Number.isFinite(levels) && levels >= 1 && levels <= MAX_OSM_LEVELS) {
    return {
      height: clamp(round1(levels * 3.2), MIN_BUILDING_HEIGHT_M, MAX_BUILDING_HEIGHT_M),
      heightSource: 'levels',
    };
  }
  const temporal = temporalHeight(id, temporalLookup);
  if (temporal !== null) {
    return {
      height: clamp(round1(temporal), MIN_BUILDING_HEIGHT_M, MAX_BUILDING_HEIGHT_M),
      heightSource: 'temporal-2023',
    };
  }
  const [min, max] = FALLBACK_HEIGHT_M[kind];
  const height = min + hashUnit(id) * (max - min);
  return {
    height: clamp(round1(height), MIN_BUILDING_HEIGHT_M, MAX_BUILDING_HEIGHT_M),
    heightSource: 'fallback',
  };
}

const SKIPPED_HIGHWAYS = new Set([
  'proposed',
  'construction',
  'bus_stop',
  'raceway',
  'services',
  'corridor',
]);
const MAJOR_HIGHWAYS = new Set([
  'motorway',
  'motorway_link',
  'trunk',
  'trunk_link',
  'primary',
  'primary_link',
  'secondary',
  'secondary_link',
  'tertiary',
  'tertiary_link',
]);
const LOCAL_HIGHWAYS = new Set([
  'residential',
  'service',
  'living_street',
  'unclassified',
  'road',
]);
const FOOT_HIGHWAYS = new Set(['footway', 'pedestrian', 'steps', 'path', 'cycleway']);

function roadClassFor(highway) {
  const value = (highway || '').toLowerCase();
  if (!value || SKIPPED_HIGHWAYS.has(value)) return null;
  if (MAJOR_HIGHWAYS.has(value)) return 'major';
  if (LOCAL_HIGHWAYS.has(value)) return 'local';
  if (FOOT_HIGHWAYS.has(value)) return 'foot';
  return null;
}

function roadWidth(tags, highway, roadClass) {
  if (typeof tags.width === 'string') {
    const match = tags.width.trim().match(/^([0-9]+(?:\.[0-9]+)?)\s*m?$/i);
    if (match) {
      const width = Number(match[1]);
      if (width >= 1.5 && width <= 40) return round1(width);
    }
  }
  const lanes = Number.parseInt(tags.lanes, 10);
  if (Number.isFinite(lanes) && lanes >= 1 && lanes <= 10) return round1(lanes * 3.2 + 2);

  if (roadClass === 'major') {
    if (
      highway.startsWith('motorway') ||
      highway.startsWith('trunk') ||
      highway.startsWith('primary')
    ) {
      return 14;
    }
    if (highway.startsWith('secondary')) return 12;
    return 9;
  }
  if (roadClass === 'local') {
    switch (highway) {
      case 'residential':
        return 7;
      case 'service':
        return 5;
      case 'living_street':
        return 5.5;
      default:
        return 6;
    }
  }
  return 2.2;
}

const POI_KIND_KEYS = ['amenity', 'shop', 'tourism', 'railway', 'office', 'leisure'];
const PARK_LEISURE = new Set(['park', 'garden', 'playground']);
const PARK_LANDUSE = new Set(['grass', 'forest', 'recreation_ground']);

/** Named POI from a node, or the geometry-average centre of a way/relation. */
function buildPoi(element, tags, id, project, bounds) {
  const kindKey = POI_KIND_KEYS.find(
    (key) => typeof tags[key] === 'string' && tags[key].trim().length > 0,
  );
  if (!kindKey) return { poi: null, skipped: false };
  const name = cleanName(tags.name);
  if (!name) return { poi: null, skipped: true };

  let x;
  let z;
  if (element.type === 'node') {
    if (!Number.isFinite(element.lat) || !Number.isFinite(element.lon)) {
      return { poi: null, skipped: true };
    }
    [x, z] = project(element.lat, element.lon);
  } else {
    const points = projectGeometry(collectGeometry(element), project);
    if (points.length === 0) return { poi: null, skipped: true };
    x = points.reduce((sum, p) => sum + p[0], 0) / points.length;
    z = points.reduce((sum, p) => sum + p[1], 0) / points.length;
  }
  if (!insideBounds(x, z, bounds)) return { poi: null, skipped: true };
  return {
    poi: {
      id,
      name,
      kind: tags[kindKey].trim().toLowerCase(),
      x: round2(x),
      z: round2(z),
    },
    skipped: false,
  };
}

// ---------------------------------------------------------------------------
// Route generation
// ---------------------------------------------------------------------------

/**
 * Offset an open polyline sideways by `offset` metres. The offset direction is
 * the right-hand normal of the travel direction: for direction (dx, dz) (with
 * +Z the heading-0 forward axis) the right normal is (dz, -dx), matching the
 * vehicle sim where positive steering turns toward +X.
 */
function offsetPolyline(points, offset) {
  const out = [];
  const count = points.length;
  for (let i = 0; i < count; i++) {
    const prev = points[Math.max(0, i - 1)];
    const next = points[Math.min(count - 1, i + 1)];
    let tx = next[0] - prev[0];
    let tz = next[1] - prev[1];
    const len = Math.hypot(tx, tz);
    if (len < 1e-9) continue;
    tx /= len;
    tz /= len;
    const nx = tz;
    const nz = -tx;
    out.push([points[i][0] + nx * offset, points[i][1] + nz * offset]);
  }
  return out;
}

/** Drop intermediate points closer than minDistance so the loop stays compact. */
function simplifyPolyline(points, minDistance) {
  if (points.length <= 2) return points.slice();
  const out = [points[0]];
  for (let i = 1; i < points.length - 1; i++) {
    const last = out[out.length - 1];
    if (Math.hypot(points[i][0] - last[0], points[i][1] - last[1]) >= minDistance) {
      out.push(points[i]);
    }
  }
  out.push(points[points.length - 1]);
  return out;
}

/**
 * Closed loop for right-hand traffic: out along one side of the road, back
 * along the other side (laneOffsetM lane offset), clamped to the map bounds.
 */
function buildLoop(centerline, bounds, laneOffsetM) {
  const forward = simplifyPolyline(offsetPolyline(centerline, laneOffsetM), 1.5);
  const backward = simplifyPolyline(
    offsetPolyline(centerline.slice().reverse(), laneOffsetM),
    1.5,
  );
  const loop = [];
  for (const point of [...forward, ...backward]) {
    const clamped = [
      round2(clamp(point[0], bounds.minX, bounds.maxX)),
      round2(clamp(point[1], bounds.minZ, bounds.maxZ)),
    ];
    const prev = loop[loop.length - 1];
    if (prev && prev[0] === clamped[0] && prev[1] === clamped[1]) continue;
    loop.push(clamped);
  }
  if (loop.length > 1) {
    const first = loop[0];
    const last = loop[loop.length - 1];
    if (first[0] === last[0] && first[1] === last[1]) loop.pop();
  }
  return loop;
}

/**
 * Closed loop for the in-bounds strategy: the centerline was trimmed with a
 * laneOffsetM + 1 m inset, so offsetting stays strictly inside bounds and no
 * clamping is needed. Returns [] if any point would fall outside bounds or on
 * an edge.
 */
function buildInBoundsLoop(centerline, bounds, laneOffsetM) {
  const forward = simplifyPolyline(offsetPolyline(centerline, laneOffsetM), 1.5);
  const backward = simplifyPolyline(
    offsetPolyline(centerline.slice().reverse(), laneOffsetM),
    1.5,
  );
  const loop = [];
  for (const point of [...forward, ...backward]) {
    const rounded = [round2(point[0]), round2(point[1])];
    if (!insideBounds(rounded[0], rounded[1], bounds)) return [];
    if (
      rounded[0] === bounds.minX ||
      rounded[0] === bounds.maxX ||
      rounded[1] === bounds.minZ ||
      rounded[1] === bounds.maxZ
    ) {
      return [];
    }
    const prev = loop[loop.length - 1];
    if (prev && prev[0] === rounded[0] && prev[1] === rounded[1]) continue;
    loop.push(rounded);
  }
  if (loop.length > 1) {
    const first = loop[0];
    const last = loop[loop.length - 1];
    if (first[0] === last[0] && first[1] === last[1]) loop.pop();
  }
  return loop;
}

// ---------------------------------------------------------------------------
// Build
// ---------------------------------------------------------------------------

/**
 * Build the full MapData object from a raw snapshot wrapper and normalized
 * sector config. Also returns skip counters used by the CLI report.
 */
export function buildMapWithStats(raw, config, options = {}) {
  const elements = raw?.osm?.elements;
  if (!Array.isArray(elements)) {
    throw new Error('Raw snapshot has no osm.elements array; run the fetch-map CLI first.');
  }

  const referenceById = indexReferenceBuildings(options.reference);
  const temporalLookup = temporalBuildingsLookup(options.temporal);
  const bbox = config.bbox;
  const project = makeProjector(config.origin);
  const routing = config.routing;
  const laneOffsetM = routing.laneOffsetM;
  const routeCount = routing.routeCount;
  const routeMinLengthM = routing.minRouteLengthM;
  const speedMin = routing.speedMin;
  const speedMax = routing.speedMax;
  const parkMaxAreaM2 = config.parkMaxAreaM2 ?? DEFAULT_PARK_MAX_AREA_M2;
  const strategy = routing.strategy === 'in-bounds' ? 'in-bounds' : 'legacy';
  const maxCenterlineM = routing.maxCenterlineM;
  const excludeService = strategy === 'in-bounds' ? (routing.excludeService ?? true) : false;
  const inferKinds = config.inferKindsFromLanduse === true;
  const polygonOverhangMaxM = config.polygonOverhangMaxM ?? null;
  const landusePolygons = inferKinds ? collectLandusePolygons(elements, project) : [];

  // Bounds: projected bbox corners plus a margin on every side.
  const corners = [
    [bbox.south, bbox.west],
    [bbox.south, bbox.east],
    [bbox.north, bbox.west],
    [bbox.north, bbox.east],
  ].map(([lat, lon]) => project(lat, lon));
  const cornerXs = corners.map((p) => p[0]);
  const cornerZs = corners.map((p) => p[1]);
  const bounds = {
    minX: Math.floor(Math.min(...cornerXs) - BOUNDS_MARGIN_M),
    maxX: Math.ceil(Math.max(...cornerXs) + BOUNDS_MARGIN_M),
    minZ: Math.floor(Math.min(...cornerZs) - BOUNDS_MARGIN_M),
    maxZ: Math.ceil(Math.max(...cornerZs) + BOUNDS_MARGIN_M),
  };

  const ringWithinOverhang = (ring) =>
    polygonOverhangMaxM === null ||
    ring.every(([x, z]) => insideBounds(x, z, bounds, polygonOverhangMaxM));

  const [spawnX, spawnZ] = project(config.spawn.lat, config.spawn.lon);
  const spawn = { x: round2(spawnX), z: round2(spawnZ), heading: config.spawn.heading };

  const buildings = [];
  const roads = [];
  const pois = [];
  const parks = [];
  const drivableRoads = [];
  const skipped = { buildings: 0, roads: 0, pois: 0, parks: 0 };

  for (const element of elements) {
    const tags = element.tags || {};
    const id = `${element.type}/${element.id}`;

    // ----- POIs: named nodes/ways/relations with a POI tag ------------------
    const poi = buildPoi(element, tags, id, project, bounds);
    if (poi.poi) pois.push(poi.poi);
    else if (poi.skipped) skipped.pois++;

    // ----- Buildings: way["building"] with >= 4 unique coordinates ---------
    if (element.type === 'way' && tags.building && tags.building.toLowerCase() !== 'no') {
      const geometry = collectGeometry(element);
      if (geometry.length < 4 || uniqueCoordinateCount(geometry) < 4) {
        skipped.buildings++;
        continue;
      }
      const rawRing = cleanRing(projectGeometry(geometry, project));
      if (rawRing.length < 3) {
        skipped.buildings++;
        continue;
      }
      const area = ringArea(rawRing);
      if (area < MIN_BUILDING_AREA_M2) {
        skipped.buildings++;
        continue;
      }
      // Curated reference landmarks are kept even when their footprint overhangs
      // the map bounds (the collider is still clipped below); their geometry
      // must otherwise still be valid.
      const referenceEntry = referenceById.get(id);
      if (!referenceEntry && !ringWithinOverhang(rawRing)) {
        skipped.buildings++;
        continue;
      }
      const [cx, cz] = ringCentroid(rawRing);
      if (!insideBounds(cx, cz, bounds)) {
        skipped.buildings++;
        continue;
      }

      let kind = buildingKind(tags);
      if (inferKinds && kind === 'other' && !tags.shop) {
        const inferred = inferKindFromLanduse(cx, cz, landusePolygons);
        if (inferred) kind = inferred;
      }
      const { height, heightSource, storeys, archetype, heightConfidence } = buildingHeight(
        tags,
        kind,
        id,
        referenceEntry,
        temporalLookup,
      );
      const xs = rawRing.map((p) => p[0]);
      const zs = rawRing.map((p) => p[1]);
      const collider = [
        round2(Math.max(bounds.minX, Math.min(...xs))),
        round2(Math.max(bounds.minZ, Math.min(...zs))),
        round2(Math.min(bounds.maxX, Math.max(...xs))),
        round2(Math.min(bounds.maxZ, Math.max(...zs))),
      ];
      if (!(collider[2] > collider[0]) || !(collider[3] > collider[1])) {
        skipped.buildings++;
        continue;
      }

      const building = {
        id,
        ...(cleanName(tags.name) ? { name: cleanName(tags.name) } : {}),
        kind,
        height,
        heightSource,
        ...(storeys !== undefined ? { storeys } : {}),
        ...(archetype !== undefined ? { archetype } : {}),
        ...(heightConfidence !== undefined ? { heightConfidence } : {}),
        footprint: rawRing.map((p) => [round2(p[0]), round2(p[1])]),
        collider,
      };
      buildings.push(building);
      continue;
    }

    // ----- Roads: way["highway"] ------------------------------------------
    if (element.type === 'way' && tags.highway) {
      const highway = tags.highway.toLowerCase();
      const roadClass = roadClassFor(highway);
      if (!roadClass) {
        skipped.roads++;
        continue;
      }
      const geometry = collectGeometry(element);
      if (geometry.length < 2) {
        skipped.roads++;
        continue;
      }
      const projected = projectGeometry(geometry, project);
      if (strategy === 'in-bounds' && (roadClass === 'major' || roadClass === 'local')) {
        const drivablePoints = dedupeConsecutive(projected);
        if (drivablePoints.length >= 2) {
          drivableRoads.push({ id, points: drivablePoints, service: highway === 'service' });
        }
      }
      const inBounds = projected.some((p) => insideBounds(p[0], p[1], bounds));
      if (!inBounds) {
        skipped.roads++;
        continue;
      }
      const points = dedupeConsecutive(
        projected.filter((p) => insideBounds(p[0], p[1], bounds, ROAD_KEEP_MARGIN_M)),
      ).map((p) => [round2(p[0]), round2(p[1])]);
      if (points.length < 2) {
        skipped.roads++;
        continue;
      }
      const name = cleanName(tags.name);
      roads.push({
        id,
        ...(name ? { name } : {}),
        class: roadClass,
        width: roadWidth(tags, highway, roadClass),
        points,
      });
    }

    // ----- Parks: green leisure/landuse polygons ----------------------------
    if (element.type === 'way') {
      const leisure = (tags.leisure || '').toLowerCase();
      const landuse = (tags.landuse || '').toLowerCase();
      const isPark = PARK_LEISURE.has(leisure) || PARK_LANDUSE.has(landuse);
      if (isPark) {
        const geometry = collectGeometry(element);
        const rawRing =
          geometry.length >= 3 && uniqueCoordinateCount(geometry) >= 3
            ? cleanRing(projectGeometry(geometry, project))
            : [];
        const area = rawRing.length >= 3 ? ringArea(rawRing) : 0;
        if (rawRing.length < 3 || area < MIN_PARK_AREA_M2 || area > parkMaxAreaM2) {
          skipped.parks++;
          continue;
        }
        if (!ringWithinOverhang(rawRing)) {
          skipped.parks++;
          continue;
        }
        const [cx, cz] = ringCentroid(rawRing);
        if (!insideBounds(cx, cz, bounds)) {
          skipped.parks++;
          continue;
        }
        const name = cleanName(tags.name);
        parks.push({
          id,
          ...(name ? { name } : {}),
          footprint: rawRing.map((p) => [round2(p[0]), round2(p[1])]),
        });
      }
    }
  }

  // ----- Routes: closed ambient-traffic loops on the longest drivable roads --
  const routes = [];
  const routeKey = (key) => `route/${key}`;
  if (strategy === 'in-bounds') {
    // Trim centerlines to an inset rect so lane offsets never touch the edges.
    const inset = laneOffsetM + 1;
    const rect = {
      minX: bounds.minX + inset,
      maxX: bounds.maxX - inset,
      minZ: bounds.minZ + inset,
      maxZ: bounds.maxZ - inset,
    };
    const candidates = [];
    for (const road of drivableRoads) {
      const trimmed = trimPolylineToRect(road.points, rect);
      if (!trimmed) continue;
      const trimmedLength = polylineLength(trimmed);
      if (!(trimmedLength >= routeMinLengthM)) continue;
      const chunks =
        maxCenterlineM !== undefined && trimmedLength > maxCenterlineM
          ? splitPolyline(trimmed, maxCenterlineM)
          : [trimmed];
      for (let i = 0; i < chunks.length; i++) {
        const points = chunks[i];
        if (points.length < 2) continue;
        const length = polylineLength(points);
        // Drops trailing/remainder chunks shorter than the route minimum.
        if (!(length >= routeMinLengthM)) continue;
        candidates.push({
          key: chunks.length > 1 ? `${road.id}/${i + 1}` : road.id,
          points,
          length,
          service: road.service,
        });
      }
    }
    const byLengthThenId = (a, b) => b.length - a.length || a.key.localeCompare(b.key);
    const selected = excludeService
      ? [
          ...candidates.filter((candidate) => !candidate.service).sort(byLengthThenId),
          ...candidates.filter((candidate) => candidate.service).sort(byLengthThenId),
        ].slice(0, routeCount)
      : [...candidates].sort(byLengthThenId).slice(0, routeCount);

    for (const candidate of selected) {
      const loop = buildInBoundsLoop(candidate.points, bounds, laneOffsetM);
      if (loop.length < 3) continue;
      const loopLength = polylineLength(loop, true);
      if (!(loopLength > 0)) continue;
      routes.push({
        id: routeKey(candidate.key),
        points: loop,
        speed: round2(
          speedMin + hashUnit(`route:${candidate.key}`) * (speedMax - speedMin),
        ),
      });
    }
  } else {
    const routeCandidates = roads
      .filter((road) => road.class === 'major' || road.class === 'local')
      .map((road) => ({ road, length: polylineLength(road.points) }))
      .filter(
        (candidate) => candidate.road.points.length >= 2 && candidate.length >= routeMinLengthM,
      )
      .sort((a, b) => b.length - a.length || a.road.id.localeCompare(b.road.id))
      .slice(0, routeCount);

    for (const { road } of routeCandidates) {
      const loop = buildLoop(road.points, bounds, laneOffsetM);
      if (loop.length < 3) continue;
      const loopLength = polylineLength(loop, true);
      if (!(loopLength > 0)) continue;
      routes.push({
        id: routeKey(road.id),
        points: loop,
        speed: round2(speedMin + hashUnit(`route:${road.id}`) * (speedMax - speedMin)),
      });
    }
  }

  const map = {
    meta: {
      name: config.name,
      bbox,
      origin: config.origin,
      attribution: '© OpenStreetMap contributors',
      license: 'ODbL 1.0',
      generatedAt: new Date().toISOString(),
      counts: {
        buildings: buildings.length,
        roads: roads.length,
        pois: pois.length,
        routes: routes.length,
        parks: parks.length,
      },
    },
    bounds,
    spawn,
    buildings,
    roads,
    pois,
    routes,
    parks,
  };

  const routeStats = routes.map((route) => ({
    id: route.id,
    points: route.points.length,
    lengthM: Math.round(polylineLength(route.points, true)),
    speed: route.speed,
    edgePoints: edgePointCount(route.points, bounds),
  }));

  return { map, skipped, routeStats };
}

/** Build the full MapData object from a raw snapshot wrapper and config. */
export function buildMap(raw, config) {
  return buildMapWithStats(raw, config).map;
}
