// Global Noida world frame: every chunk keeps its local map coordinates and is
// placed in one UTM 43N frame anchored at world.config.json's anchor. Chunks
// are never assumed adjacent; neighbor edges are derived from world bounds.

import { existsSync } from 'node:fs';
import { readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { PIPELINE_DIR, SLUG_PATTERN } from './config.mjs';
import { projectToWorld } from './geo.mjs';

export const WORLD_CONFIG_PATH = join(PIPELINE_DIR, 'world.config.json');
export const WORLD_LINKS_PATH = join(PIPELINE_DIR, 'world.links.json');
export const DEFAULT_WORLD_OUTPUT = 'apps/web/public/maps/world.json';

export const WORLD_NAME = 'Noida NCR — World Manifest';
export const PROJECTION_DESCRIPTION =
  'WGS84 -> UTM 43N (EPSG:32643); world x = easting - anchorEasting; world z = -(northing - anchorNorthing); +X east, -Z north';
export const COORDINATE_RULE = 'worldPoint = localMapPoint + chunk.worldOffset (x,z)';
export const NEIGHBOR_TOLERANCE_M = 2;

const isFiniteNumber = (value) => typeof value === 'number' && Number.isFinite(value);

const compareSlugs = (a, b) => (a < b ? -1 : a > b ? 1 : 0);

/** Round to 2 decimals for JSON output and normalize -0. */
export function round2(value) {
  const rounded = Math.round(value * 100) / 100;
  return rounded === 0 ? 0 : rounded;
}

function validateBounds(bounds, label) {
  if (!bounds || typeof bounds !== 'object' || Array.isArray(bounds)) {
    throw new Error(`${label} must be an object { minX, minZ, maxX, maxZ }`);
  }
  for (const key of ['minX', 'minZ', 'maxX', 'maxZ']) {
    if (!isFiniteNumber(bounds[key])) throw new Error(`${label}.${key} must be a finite number`);
  }
  if (bounds.minX > bounds.maxX) throw new Error(`${label}.minX must be <= ${label}.maxX`);
  if (bounds.minZ > bounds.maxZ) throw new Error(`${label}.minZ must be <= ${label}.maxZ`);
  return { minX: bounds.minX, minZ: bounds.minZ, maxX: bounds.maxX, maxZ: bounds.maxZ };
}

/** Validate and normalize a raw world config object. */
export function validateWorldConfig(raw, label = 'world config') {
  const fail = (message) => {
    throw new Error(`Invalid ${label}: ${message}`);
  };
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) fail('expected a JSON object');

  const anchorRaw = raw.anchor;
  if (!anchorRaw || typeof anchorRaw !== 'object' || Array.isArray(anchorRaw)) {
    fail('anchor must be an object { lat, lon }');
  }
  if (!isFiniteNumber(anchorRaw.lat) || !isFiniteNumber(anchorRaw.lon)) {
    fail('anchor.lat and anchor.lon must be finite numbers');
  }
  if (anchorRaw.lat < -90 || anchorRaw.lat > 90 || anchorRaw.lon < -180 || anchorRaw.lon > 180) {
    fail('anchor coordinates are outside valid lat/lon ranges');
  }

  if (!isFiniteNumber(raw.tileSizeM) || !(raw.tileSizeM > 0)) {
    fail('tileSizeM must be a finite number > 0');
  }
  if (!isFiniteNumber(raw.overlapM) || raw.overlapM < 0) {
    fail('overlapM must be a finite number >= 0');
  }

  let output = DEFAULT_WORLD_OUTPUT;
  if (raw.output !== undefined) {
    if (typeof raw.output !== 'string' || raw.output.trim().length === 0) {
      fail('output must be a non-empty string when present');
    }
    output = raw.output.trim();
  }

  return {
    anchor: { lat: anchorRaw.lat, lon: anchorRaw.lon },
    tileSizeM: raw.tileSizeM,
    overlapM: raw.overlapM,
    output,
  };
}

/** Read and validate world.config.json. */
export async function loadWorldConfig(configPath = WORLD_CONFIG_PATH) {
  let text;
  try {
    text = await readFile(configPath, 'utf8');
  } catch (cause) {
    throw new Error(`Could not read world config ${configPath}: ${cause instanceof Error ? cause.message : cause}`);
  }
  let raw;
  try {
    raw = JSON.parse(text);
  } catch (cause) {
    throw new Error(`Invalid JSON in world config ${configPath}: ${cause instanceof Error ? cause.message : cause}`);
  }
  return validateWorldConfig(raw, configPath);
}

/**
 * Offset of a chunk's local origin in the shared world frame, using the same
 * UTM 43N projection as lib/geo.mjs. Rounded to 2 decimals as stored in the
 * manifest; worldBounds are shifted by this same rounded offset so
 * worldBounds === localBounds + worldOffset holds exactly in the JSON.
 */
export function computeWorldOffset(origin, anchor) {
  const offset = projectToWorld(origin.lat, origin.lon, anchor);
  return { x: round2(offset.x), z: round2(offset.z) };
}

/** Shift local map bounds by a chunk's worldOffset. */
export function shiftBounds(localBounds, offset, label = 'localBounds') {
  const local = validateBounds(localBounds, label);
  if (!offset || !isFiniteNumber(offset.x) || !isFiniteNumber(offset.z)) {
    throw new Error('worldOffset must be an object { x, z } with finite numbers');
  }
  const shifted = {
    minX: round2(local.minX + offset.x),
    minZ: round2(local.minZ + offset.z),
    maxX: round2(local.maxX + offset.x),
    maxZ: round2(local.maxZ + offset.z),
  };
  return validateBounds(shifted, 'worldBounds');
}

/**
 * World AABB intersection/touch test. Returns null when the boxes are more
 * than `tolerance` metres apart on either axis. A positive overlap on both
 * axes is "overlap"; touching edges or a gap within tolerance is "touch".
 */
export function boundsRelation(boundsA, boundsB, tolerance = NEIGHBOR_TOLERANCE_M) {
  const a = validateBounds(boundsA, 'boundsA');
  const b = validateBounds(boundsB, 'boundsB');
  const rawOverlapX = Math.min(a.maxX, b.maxX) - Math.max(a.minX, b.minX);
  const rawOverlapZ = Math.min(a.maxZ, b.maxZ) - Math.max(a.minZ, b.minZ);
  if (rawOverlapX < -tolerance || rawOverlapZ < -tolerance) return null;
  const overlapXm = round2(rawOverlapX);
  const overlapZm = round2(rawOverlapZ);
  return {
    overlapXm,
    overlapZm,
    relation: overlapXm > 0 && overlapZm > 0 ? 'overlap' : 'touch',
  };
}

/** Border-neighbor pairs between chunks, sorted deterministically by slug. */
export function computeNeighborPairs(chunks, tolerance = NEIGHBOR_TOLERANCE_M) {
  const sorted = [...chunks].sort((a, b) => compareSlugs(a.slug, b.slug));
  const pairs = [];
  for (let i = 0; i < sorted.length; i++) {
    for (let j = i + 1; j < sorted.length; j++) {
      const relation = boundsRelation(sorted[i].worldBounds, sorted[j].worldBounds, tolerance);
      if (relation) pairs.push({ a: sorted[i].slug, b: sorted[j].slug, ...relation });
    }
  }
  return pairs;
}

/** Symmetric per-chunk neighbor lists derived from neighbor pairs. */
export function neighborsBySlug(slugs, pairs) {
  const result = new Map(slugs.map((slug) => [slug, []]));
  for (const pair of pairs) {
    const entry = { overlapXm: pair.overlapXm, overlapZm: pair.overlapZm, relation: pair.relation };
    result.get(pair.a).push({ slug: pair.b, ...entry });
    result.get(pair.b).push({ slug: pair.a, ...entry });
  }
  for (const list of result.values()) list.sort((x, y) => compareSlugs(x.slug, y.slug));
  return result;
}

/** Connected components over neighbor pairs (the world's "islands"). */
export function connectedComponents(slugs, pairs) {
  const parent = new Map(slugs.map((slug) => [slug, slug]));
  const find = (slug) => {
    let root = slug;
    while (parent.get(root) !== root) root = parent.get(root);
    while (parent.get(slug) !== root) {
      const next = parent.get(slug);
      parent.set(slug, root);
      slug = next;
    }
    return root;
  };
  for (const { a, b } of pairs) {
    const rootA = find(a);
    const rootB = find(b);
    if (rootA !== rootB) parent.set(rootA, rootB);
  }
  const groups = new Map();
  for (const slug of slugs) {
    const root = find(slug);
    if (!groups.has(root)) groups.set(root, []);
    groups.get(root).push(slug);
  }
  return [...groups.values()]
    .map((group) => group.sort(compareSlugs))
    .sort((x, y) => compareSlugs(x[0], y[0]));
}

/**
 * Load tools/map-pipeline/world.links.json when present; otherwise [].
 * Schema: array of { fromSlug, toSlug, via?, roadNames?, routeSlugChain? };
 * entries are preserved verbatim so corridor work can extend them without
 * changing the manifest builder.
 */
export async function loadWorldLinks(linksPath = WORLD_LINKS_PATH, label = 'world links') {
  if (!existsSync(linksPath)) return [];
  let text;
  try {
    text = await readFile(linksPath, 'utf8');
  } catch (cause) {
    throw new Error(`Could not read ${label} ${linksPath}: ${cause instanceof Error ? cause.message : cause}`);
  }
  let raw;
  try {
    raw = JSON.parse(text);
  } catch (cause) {
    throw new Error(`Invalid JSON in ${label} ${linksPath}: ${cause instanceof Error ? cause.message : cause}`);
  }
  if (!Array.isArray(raw)) throw new Error(`Invalid ${label} ${linksPath}: expected an array of links`);
  raw.forEach((link, index) => {
    const where = `${label} ${linksPath}[${index}]`;
    if (!link || typeof link !== 'object' || Array.isArray(link)) throw new Error(`Invalid ${where}: expected an object`);
    if (typeof link.fromSlug !== 'string' || !SLUG_PATTERN.test(link.fromSlug)) {
      throw new Error(`Invalid ${where}: fromSlug must be a slug matching ${SLUG_PATTERN}`);
    }
    if (typeof link.toSlug !== 'string' || !SLUG_PATTERN.test(link.toSlug)) {
      throw new Error(`Invalid ${where}: toSlug must be a slug matching ${SLUG_PATTERN}`);
    }
  });
  return raw;
}
