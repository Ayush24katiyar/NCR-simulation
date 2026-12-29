// Reusable Overpass download with retry and fallback endpoint.

import { mkdir, writeFile } from 'node:fs/promises';
import { dirname } from 'node:path';

export const ENDPOINTS = [
  'https://overpass-api.de/api/interpreter',
  'https://overpass.kumi.systems/api/interpreter',
];
export const USER_AGENT = 'ncr-simulator-map-pipeline/0.1';
export const MAX_ATTEMPTS = 3;
export const BACKOFF_MS = 5000;
export const REQUEST_TIMEOUT_MS = 120000;

export function buildQuery(bbox) {
  const b = `${bbox.south},${bbox.west},${bbox.north},${bbox.east}`;
  return `[out:json][timeout:90];
(
  way["building"](${b});
  way["highway"](${b});
  way["landuse"](${b});
  way["leisure"](${b});
  way["natural"](${b});
  way["waterway"](${b});
  nwr["amenity"](${b});
  nwr["shop"](${b});
  nwr["tourism"](${b});
  nwr["railway"](${b});
  nwr["office"](${b});
  nwr["leisure"](${b});
);
out geom tags;`;
}

const defaultSleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function attemptFetch(endpoint, query) {
  let response;
  try {
    response = await fetch(endpoint, {
      method: 'POST',
      headers: {
        'User-Agent': USER_AGENT,
        'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
        Accept: 'application/json',
      },
      body: `data=${encodeURIComponent(query)}`,
      signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
    });
  } catch (cause) {
    const error = new Error(`network error: ${cause instanceof Error ? cause.message : cause}`);
    error.retryable = true;
    throw error;
  }

  if (!response.ok) {
    const detail = (await response.text().catch(() => '')).replace(/\s+/g, ' ').trim().slice(0, 300);
    const error = new Error(`HTTP ${response.status} ${response.statusText}${detail ? ` - ${detail}` : ''}`);
    // 400/403/404 will not get better by retrying; 429 and 5xx might.
    error.retryable = response.status === 429 || response.status >= 500;
    throw error;
  }

  let data;
  try {
    data = await response.json();
  } catch (cause) {
    const error = new Error(`invalid JSON: ${cause instanceof Error ? cause.message : cause}`);
    error.retryable = true;
    throw error;
  }
  if (!data || !Array.isArray(data.elements) || data.elements.length === 0) {
    const error = new Error('Overpass response contained no elements');
    error.retryable = true;
    throw error;
  }
  return data;
}

export function summarizeElements(elements) {
  const counts = { nodes: 0, ways: 0, relations: 0, buildings: 0, highways: 0, amenities: 0, shops: 0 };
  for (const el of elements) {
    if (el.type === 'node') counts.nodes++;
    else if (el.type === 'way') counts.ways++;
    else if (el.type === 'relation') counts.relations++;
    const tags = el.tags || {};
    if (tags.building) counts.buildings++;
    if (tags.highway) counts.highways++;
    if (tags.amenity) counts.amenities++;
    if (tags.shop) counts.shops++;
  }
  return counts;
}

/**
 * Fetch an Overpass snapshot for `bbox`, trying each endpoint up to 3 times
 * with 5s/10s backoff. Returns the snapshot wrapper:
 * { source, bbox, fetchedAt, query, osm }. Throws an Error with `.failures`
 * (array of strings) if every attempt fails. Does not write anything.
 */
export async function fetchOverpassSnapshot({
  bbox,
  label = 'map',
  log = console.log,
  write = (text) => process.stdout.write(text),
  sleep = defaultSleep,
}) {
  const query = buildQuery(bbox);
  const failures = [];

  for (let e = 0; e < ENDPOINTS.length; e++) {
    const endpoint = ENDPOINTS[e];

    for (let attempt = 1; attempt <= MAX_ATTEMPTS; attempt++) {
      write(`[map:fetch] ${endpoint} attempt ${attempt}/${MAX_ATTEMPTS} ... `);
      try {
        const data = await attemptFetch(endpoint, query);
        log(`ok (${data.elements.length} elements)`);
        if (data.remark) log(`[map:fetch] Overpass remark: ${data.remark}`);

        const snapshot = {
          source: endpoint,
          bbox,
          fetchedAt: new Date().toISOString(),
          query,
          osm: data,
        };
        const counts = summarizeElements(data.elements);
        log(
          `[map:fetch] elements: ${data.elements.length} (nodes ${counts.nodes}, ways ${counts.ways}, relations ${counts.relations})`,
        );
        log(
          `[map:fetch] tagged: buildings ${counts.buildings}, highways ${counts.highways}, amenities ${counts.amenities}, shops ${counts.shops}`,
        );
        return snapshot;
      } catch (error) {
        const message = error instanceof Error ? error.message : String(error);
        log(`failed: ${message}`);
        failures.push(`${endpoint} attempt ${attempt}: ${message}`);

        if (error && error.retryable === false) {
          log(`[map:fetch] not retrying ${endpoint} (non-retryable response)`);
          break;
        }
        if (attempt < MAX_ATTEMPTS) {
          const delay = BACKOFF_MS * 2 ** (attempt - 1);
          log(`[map:fetch] retrying in ${delay / 1000}s...`);
          await sleep(delay);
        }
      }
    }

    if (e < ENDPOINTS.length - 1) {
      log(`[map:fetch] trying fallback endpoint ${ENDPOINTS[e + 1]}`);
    }
  }

  const error = new Error(`Could not fetch the ${label} snapshot`);
  error.failures = failures;
  throw error;
}

/** Write the raw snapshot wrapper as single-line JSON. */
export async function writeRawSnapshot(outPath, snapshot) {
  await mkdir(dirname(outPath), { recursive: true });
  await writeFile(outPath, `${JSON.stringify(snapshot)}\n`, 'utf8');
}

/**
 * Fetch a bbox and write the raw snapshot to `outPath` (only on success, so an
 * existing raw snapshot is left untouched on failure). Returns the snapshot.
 */
export async function fetchAndWriteSnapshot({ bbox, outPath, label = 'map', log = console.log, write, sleep }) {
  const snapshot = await fetchOverpassSnapshot({ bbox, label, log, write, sleep });
  await writeRawSnapshot(outPath, snapshot);
  log(`[map:fetch] saved ${outPath}`);
  return snapshot;
}
