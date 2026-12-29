// Build the global world manifest (apps/web/public/maps/world.json by default):
// place every map chunk in one UTM 43N world frame from world.config.json and
// derive border neighbors from the actual worldBounds of the built maps.
// Usage: node tools/map-pipeline/build-world.mjs [--out <path>]

import { mkdir, readdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, relative, resolve, sep } from 'node:path';
import { pathToFileURL } from 'node:url';
import { REPO_ROOT, SECTORS_DIR, SLUG_PATTERN } from './lib/config.mjs';
import {
  COORDINATE_RULE,
  NEIGHBOR_TOLERANCE_M,
  PROJECTION_DESCRIPTION,
  WORLD_LINKS_PATH,
  WORLD_NAME,
  computeNeighborPairs,
  computeWorldOffset,
  connectedComponents,
  loadWorldConfig,
  loadWorldLinks,
  neighborsBySlug,
  round2,
  shiftBounds,
} from './lib/world.mjs';

const MAP_READ_RETRIES = 5;
const MAP_READ_RETRY_DELAY_MS = 1500;
const KINDS = new Set(['sector', 'corridor']);
const COUNT_KEYS = ['buildings', 'roads', 'pois', 'routes', 'parks'];

const isFiniteNumber = (value) => typeof value === 'number' && Number.isFinite(value);
const delay = (ms) => new Promise((resolveDelay) => setTimeout(resolveDelay, ms));
const compareSlugs = (a, b) => (a < b ? -1 : a > b ? 1 : 0);

function parseArgs(argv) {
  let out;
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === '--out') {
      out = argv[++i];
      if (!out) throw new Error('--out requires a path');
    } else if (arg.startsWith('--out=')) {
      out = arg.slice('--out='.length);
      if (!out) throw new Error('--out requires a path');
    } else if (arg.startsWith('--')) {
      throw new Error(`Unknown option ${arg}`);
    } else {
      throw new Error(`Unexpected argument ${arg}`);
    }
  }
  return { out };
}

/** Minimal validation of a raw chunk config (enough to place it in the world). */
function validateChunkConfig(raw, configPath) {
  const fail = (message) => {
    throw new Error(`Invalid sector config ${configPath}: ${message}`);
  };
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) fail('expected a JSON object');
  if (typeof raw.slug !== 'string' || !SLUG_PATTERN.test(raw.slug)) {
    fail(`slug must match ${SLUG_PATTERN} (got ${JSON.stringify(raw.slug)})`);
  }
  const slug = raw.slug;

  const originRaw = raw.origin;
  if (!originRaw || typeof originRaw !== 'object' || Array.isArray(originRaw)) {
    fail('origin must be an object { lat, lon }');
  }
  if (!isFiniteNumber(originRaw.lat) || !isFiniteNumber(originRaw.lon)) {
    fail('origin.lat and origin.lon must be finite numbers');
  }
  if (originRaw.lat < -90 || originRaw.lat > 90 || originRaw.lon < -180 || originRaw.lon > 180) {
    fail('origin coordinates are outside valid lat/lon ranges');
  }
  const origin = { lat: originRaw.lat, lon: originRaw.lon };

  const bboxRaw = raw.bbox;
  if (!bboxRaw || typeof bboxRaw !== 'object' || Array.isArray(bboxRaw)) {
    fail('bbox must be an object { south, west, north, east }');
  }
  for (const key of ['south', 'west', 'north', 'east']) {
    if (!isFiniteNumber(bboxRaw[key])) fail(`bbox.${key} must be a finite number`);
  }
  const bbox = { south: bboxRaw.south, west: bboxRaw.west, north: bboxRaw.north, east: bboxRaw.east };

  let kind = 'sector';
  if (raw.kind !== undefined) {
    if (typeof raw.kind !== 'string' || !KINDS.has(raw.kind)) {
      fail(`kind must be one of ${[...KINDS].join(', ')} when present`);
    }
    kind = raw.kind;
  }

  if (raw.sectorId !== undefined && !isFiniteNumber(raw.sectorId)) {
    fail('sectorId must be a finite number when present');
  }
  for (const key of ['role', 'travelGroup', 'segment']) {
    if (raw[key] !== undefined && typeof raw[key] !== 'string') {
      fail(`${key} must be a string when present`);
    }
  }
  if (raw.name !== undefined && typeof raw.name !== 'string') {
    fail('name must be a string when present');
  }

  let output = `apps/web/public/maps/${slug}.json`;
  if (raw.output !== undefined) {
    if (typeof raw.output !== 'string' || raw.output.trim().length === 0) {
      fail('output must be a non-empty string when present');
    }
    output = raw.output.trim();
  }

  return {
    slug,
    name: raw.name?.trim() || slug,
    ...(raw.sectorId !== undefined ? { sectorId: raw.sectorId } : {}),
    kind,
    ...(raw.role !== undefined ? { role: raw.role } : {}),
    ...(raw.travelGroup !== undefined ? { travelGroup: raw.travelGroup } : {}),
    ...(raw.segment !== undefined ? { segment: raw.segment } : {}),
    bbox,
    origin,
    mapPath: resolve(REPO_ROOT, output),
  };
}

async function loadChunkConfigs() {
  let entries;
  try {
    entries = await readdir(SECTORS_DIR);
  } catch (cause) {
    throw new Error(`Could not read sectors directory ${SECTORS_DIR}: ${cause instanceof Error ? cause.message : cause}`);
  }
  const files = entries.filter((entry) => entry.endsWith('.json')).sort();
  if (files.length === 0) throw new Error(`No sector configs found in ${SECTORS_DIR}`);

  const configs = [];
  const seen = new Set();
  for (const file of files) {
    const configPath = resolve(SECTORS_DIR, file);
    const text = await readFile(configPath, 'utf8');
    let raw;
    try {
      raw = JSON.parse(text);
    } catch (cause) {
      throw new Error(`Invalid JSON in sector config ${configPath}: ${cause instanceof Error ? cause.message : cause}`);
    }
    const config = validateChunkConfig(raw, configPath);
    if (seen.has(config.slug)) throw new Error(`Duplicate chunk slug "${config.slug}" in ${configPath}`);
    seen.add(config.slug);
    configs.push({ ...config, configPath });
  }
  return configs.sort((a, b) => compareSlugs(a.slug, b.slug));
}

function parseChunkMap(text, config) {
  let map;
  try {
    map = JSON.parse(text);
  } catch (cause) {
    throw new Error(`invalid/partial JSON (${cause instanceof Error ? cause.message : cause})`);
  }
  if (!map || typeof map !== 'object' || Array.isArray(map)) throw new Error('map JSON is not an object');

  const boundsRaw = map.bounds;
  if (!boundsRaw || typeof boundsRaw !== 'object') throw new Error('map JSON has no bounds');
  for (const key of ['minX', 'minZ', 'maxX', 'maxZ']) {
    if (!isFiniteNumber(boundsRaw[key])) throw new Error(`map bounds.${key} must be a finite number`);
  }
  if (boundsRaw.minX > boundsRaw.maxX || boundsRaw.minZ > boundsRaw.maxZ) {
    throw new Error('map bounds are inverted');
  }
  const localBounds = {
    minX: boundsRaw.minX,
    minZ: boundsRaw.minZ,
    maxX: boundsRaw.maxX,
    maxZ: boundsRaw.maxZ,
  };

  // The map's local coordinates must be relative to the config origin; a stale
  // map with a different meta.origin would otherwise be placed wrongly.
  const mapOrigin = map.meta?.origin;
  if (mapOrigin && isFiniteNumber(mapOrigin.lat) && isFiniteNumber(mapOrigin.lon)) {
    if (Math.abs(mapOrigin.lat - config.origin.lat) > 1e-9 || Math.abs(mapOrigin.lon - config.origin.lon) > 1e-9) {
      throw new Error(
        `map meta.origin (${mapOrigin.lat}, ${mapOrigin.lon}) does not match config origin (${config.origin.lat}, ${config.origin.lon}); rebuild the map`,
      );
    }
  }

  const counts = {};
  for (const key of COUNT_KEYS) {
    if (!Array.isArray(map[key])) throw new Error(`map JSON has no "${key}" array`);
    counts[key] = map[key].length;
  }
  return { localBounds, counts };
}

/** Read a built map JSON; retry while concurrent builders rewrite the file. */
async function loadChunkMap(config) {
  let lastError;
  for (let attempt = 0; attempt <= MAP_READ_RETRIES; attempt++) {
    try {
      const text = await readFile(config.mapPath, 'utf8');
      const { localBounds, counts } = parseChunkMap(text, config);
      return { localBounds, counts, sizeBytes: Buffer.byteLength(text, 'utf8') };
    } catch (cause) {
      lastError = cause;
      if (attempt < MAP_READ_RETRIES) await delay(MAP_READ_RETRY_DELAY_MS);
    }
  }
  throw new Error(
    `Could not read map JSON for "${config.slug}" at ${config.mapPath} after ${MAP_READ_RETRIES + 1} attempts: ${
      lastError instanceof Error ? lastError.message : lastError
    }`,
  );
}

function assertWorldBoundsConsistent(slug, localBounds, offset, worldBounds) {
  if (!isFiniteNumber(offset.x) || !isFiniteNumber(offset.z)) {
    throw new Error(`Chunk "${slug}" has a non-finite worldOffset`);
  }
  const expected = {
    minX: round2(localBounds.minX + offset.x),
    minZ: round2(localBounds.minZ + offset.z),
    maxX: round2(localBounds.maxX + offset.x),
    maxZ: round2(localBounds.maxZ + offset.z),
  };
  for (const key of ['minX', 'minZ', 'maxX', 'maxZ']) {
    if (!isFiniteNumber(worldBounds[key])) throw new Error(`Chunk "${slug}" has a non-finite worldBounds.${key}`);
    if (worldBounds[key] !== expected[key]) {
      throw new Error(
        `Chunk "${slug}" worldBounds.${key}=${worldBounds[key]} is inconsistent with localBounds + worldOffset (${expected[key]})`,
      );
    }
  }
}

export async function buildWorldManifest({ worldConfig, worldConfigPath }) {
  const configs = await loadChunkConfigs();
  const mapsDir = dirname(resolve(REPO_ROOT, worldConfig.output));
  const chunks = [];

  for (const config of configs) {
    const { localBounds, counts, sizeBytes } = await loadChunkMap(config);
    const worldOffset = computeWorldOffset(config.origin, worldConfig.anchor);
    const worldBounds = shiftBounds(localBounds, worldOffset, `localBounds for "${config.slug}"`);
    assertWorldBoundsConsistent(config.slug, localBounds, worldOffset, worldBounds);

    const mapLabel = relative(mapsDir, config.mapPath).split(sep).join('/');
    chunks.push({
      slug: config.slug,
      name: config.name,
      ...(config.sectorId !== undefined ? { sectorId: config.sectorId } : {}),
      kind: config.kind,
      ...(config.role !== undefined ? { role: config.role } : {}),
      ...(config.travelGroup !== undefined ? { travelGroup: config.travelGroup } : {}),
      ...(config.segment !== undefined ? { segment: config.segment } : {}),
      map: mapLabel,
      bbox: config.bbox,
      origin: config.origin,
      worldOffset,
      localBounds,
      worldBounds,
      sizeBytes,
      counts,
      neighbors: [],
    });
  }

  const pairs = computeNeighborPairs(chunks, NEIGHBOR_TOLERANCE_M);
  const neighbors = neighborsBySlug(
    chunks.map((chunk) => chunk.slug),
    pairs,
  );
  for (const chunk of chunks) chunk.neighbors = neighbors.get(chunk.slug) ?? [];

  const links = await loadWorldLinks(WORLD_LINKS_PATH);

  const manifest = {
    meta: {
      name: WORLD_NAME,
      anchor: { lat: worldConfig.anchor.lat, lon: worldConfig.anchor.lon },
      projection: PROJECTION_DESCRIPTION,
      coordinateRule: COORDINATE_RULE,
      tileSizeM: worldConfig.tileSizeM,
      overlapM: worldConfig.overlapM,
      generatedAt: new Date().toISOString(),
      attribution: '© OpenStreetMap contributors',
      license: 'ODbL 1.0',
    },
    chunks,
    links,
  };

  return { manifest, configs, pairs, chunks, links, worldConfigPath };
}

function printSummary({ outPath, manifest, configs, pairs, chunks }) {
  const bytes = Buffer.byteLength(JSON.stringify(manifest, null, 2) + '\n', 'utf8');
  console.log(`[world] wrote ${outPath} (${bytes} bytes)`);

  const sectors = chunks.filter((chunk) => chunk.kind === 'sector').length;
  const corridors = chunks.filter((chunk) => chunk.kind === 'corridor').length;
  console.log(
    `[world] chunks: ${chunks.length} (${sectors} sector, ${corridors} corridor), links: ${manifest.links.length}, anchor (${manifest.meta.anchor.lat}, ${manifest.meta.anchor.lon})`,
  );
  for (const chunk of chunks) {
    const { worldOffset: o, worldBounds: b } = chunk;
    console.log(
      `[world]   ${chunk.slug} [${chunk.kind}] offset x=${o.x} z=${o.z} worldBounds x ${b.minX}..${b.maxX}, z ${b.minZ}..${b.maxZ}`,
    );
  }

  if (pairs.length === 0) {
    console.log(`[world] neighbor pairs (within ${NEIGHBOR_TOLERANCE_M} m): none`);
  } else {
    console.log(`[world] neighbor pairs (within ${NEIGHBOR_TOLERANCE_M} m): ${pairs.length}`);
    for (const pair of pairs) {
      console.log(
        `[world]   ${pair.a} <-> ${pair.b}: ${pair.relation} (overlapXm ${pair.overlapXm}, overlapZm ${pair.overlapZm})`,
      );
    }
  }

  const components = connectedComponents(
    chunks.map((chunk) => chunk.slug),
    pairs,
  );
  console.log(`[world] islands: ${components.map((component) => `[${component.join(', ')}]`).join(' ')}`);

  if (components.length > 1) {
    const isolated = chunks
      .filter((chunk) => chunk.neighbors.length === 0)
      .map((chunk) => chunk.slug);
    console.warn(
      `[world] warning: ${components.length} disconnected islands; chunks with no border neighbor within ${NEIGHBOR_TOLERANCE_M} m: ${isolated.join(', ') || 'none'}`,
    );
    console.warn('[world] warning: add corridor chunks (kind "corridor") or world.links.json travel links to bridge real gaps');
  }
}

export async function runBuildWorldCli(argv = process.argv.slice(2)) {
  try {
    const { out } = parseArgs(argv);
    const worldConfig = await loadWorldConfig();
    const built = await buildWorldManifest({ worldConfig });
    const outPath = out ? resolve(process.cwd(), out) : resolve(REPO_ROOT, worldConfig.output);
    const json = `${JSON.stringify(built.manifest, null, 2)}\n`;

    await mkdir(dirname(outPath), { recursive: true });
    await writeFile(outPath, json, 'utf8');

    printSummary({ outPath, ...built });
  } catch (error) {
    console.error(`[world] ${error instanceof Error ? error.message : String(error)}`);
    process.exitCode = 1;
  }
}

const isMain =
  process.argv[1] !== undefined && import.meta.url === pathToFileURL(resolve(process.argv[1])).href;
if (isMain) await runBuildWorldCli();
