// Convert a sector raw OSM snapshot into the game's static map JSON.
// Usage: node tools/map-pipeline/build-map.mjs <slug-or-config>

import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import {
  REFERENCE_BUILDINGS_PATH,
  TEMPORAL_HEIGHTS_PATH,
  loadSectorConfig,
  rawPathForSlug,
  resolveOutputPath,
} from './lib/config.mjs';
import { buildMapWithStats, indexReferenceBuildings, polylineLength } from './lib/build-map.mjs';

function parseArgs(argv) {
  let input;
  for (const arg of argv) {
    if (arg.startsWith('--')) throw new Error(`Unknown option ${arg}`);
    if (input === undefined) input = arg;
    else throw new Error(`Unexpected argument ${arg}`);
  }
  if (!input) {
    throw new Error('Missing <slug-or-config>. Usage: node tools/map-pipeline/build-map.mjs <slug-or-config>');
  }
  return { input };
}

const countBy = (list, key) => {
  const result = {};
  for (const item of list) result[item[key]] = (result[item[key]] || 0) + 1;
  return result;
};

async function readJsonFile(path, label) {
  let text;
  try {
    text = await readFile(path, 'utf8');
  } catch (cause) {
    throw new Error(
      `Could not read ${label} ${path}: ${cause instanceof Error ? cause.message : cause}`,
    );
  }
  try {
    return JSON.parse(text);
  } catch (cause) {
    throw new Error(
      `Invalid JSON in ${label} ${path}: ${cause instanceof Error ? cause.message : cause}`,
    );
  }
}

export async function runBuildCli(argv = process.argv.slice(2)) {
  try {
    const { input } = parseArgs(argv);
    const { config } = await loadSectorConfig(input);
    const rawPath = rawPathForSlug(config.slug);
    const outPath = resolveOutputPath(config);

    let rawText;
    try {
      rawText = await readFile(rawPath, 'utf8');
    } catch (cause) {
      throw new Error(
        `Could not read raw snapshot ${rawPath}: ${cause instanceof Error ? cause.message : cause}. ` +
          `Run "node tools/map-pipeline/fetch-map.mjs ${config.slug}" first.`,
      );
    }
    let raw;
    try {
      raw = JSON.parse(rawText);
    } catch (cause) {
      throw new Error(
        `Invalid JSON in raw snapshot ${rawPath}: ${cause instanceof Error ? cause.message : cause}`,
      );
    }

    // Curated reference overrides and temporal heights are build-time inputs
    // only; they are read once here and never bundled into the built map.
    const reference = indexReferenceBuildings(
      await readJsonFile(REFERENCE_BUILDINGS_PATH, 'reference buildings'),
    );
    const temporal = await readJsonFile(TEMPORAL_HEIGHTS_PATH, 'temporal heights');
    const { map, skipped } = buildMapWithStats(raw, config, { reference, temporal });
    const { buildings, roads, pois, routes, parks, bounds, spawn } = map;

    await mkdir(dirname(outPath), { recursive: true });
    const json = `${JSON.stringify(map)}\n`;
    await writeFile(outPath, json, 'utf8');

    // ----- Report -------------------------------------------------------------
    const spawnBlocked = buildings.some(
      ({ collider: [minX, minZ, maxX, maxZ] }) =>
        spawn.x > minX - 1.1 && spawn.x < maxX + 1.1 && spawn.z > minZ - 1.1 && spawn.z < maxZ + 1.1,
    );

    console.log(
      `[map:build] source snapshot: ${raw.fetchedAt ?? 'unknown'} from ${raw.source ?? 'unknown'}`,
    );
    console.log(`[map:build] wrote ${outPath} (${Buffer.byteLength(json)} bytes)`);
    console.log(
      `[map:build] bounds: x ${bounds.minX}..${bounds.maxX}, z ${bounds.minZ}..${bounds.maxZ}; spawn (${spawn.x}, ${spawn.z}) heading ${spawn.heading}${spawnBlocked ? ' [WARNING: inside a building collider + car radius]' : ''}`,
    );
    const heightSources = countBy(buildings, 'heightSource');
    const referenceApplied = heightSources.reference ?? 0;
    console.log(
      `[map:build] buildings: ${buildings.length} (skipped ${skipped.buildings}) kinds ${JSON.stringify(countBy(buildings, 'kind'))} heightSources ${JSON.stringify(heightSources)}`,
    );
    console.log(
      `[map:build] reference overrides: ${referenceApplied} applied (${reference.size} curated entries in ${REFERENCE_BUILDINGS_PATH})`,
    );
    console.log(
      `[map:build] roads: ${roads.length} (skipped ${skipped.roads}) classes ${JSON.stringify(countBy(roads, 'class'))}`,
    );
    console.log(`[map:build] pois: ${pois.length} (skipped ${skipped.pois} unnamed/outside)`);
    console.log(`[map:build] parks: ${parks.length} (skipped ${skipped.parks})`);
    for (const route of routes) {
      console.log(
        `[map:build] route ${route.id}: ${route.points.length} pts, ${Math.round(polylineLength(route.points, true))} m, ${route.speed} m/s`,
      );
    }
  } catch (error) {
    console.error(`[map:build] ${error instanceof Error ? error.message : String(error)}`);
    process.exitCode = 1;
  }
}

const isMain =
  process.argv[1] !== undefined && import.meta.url === pathToFileURL(resolve(process.argv[1])).href;
if (isMain) await runBuildCli();
