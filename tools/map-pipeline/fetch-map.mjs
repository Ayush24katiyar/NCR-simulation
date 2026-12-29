// Fetch a sector OSM snapshot from Overpass and store the raw JSON wrapper.
// Usage: node tools/map-pipeline/fetch-map.mjs <slug-or-config> [--out <path>] [--dry-run]

import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { loadSectorConfig, rawPathForSlug } from './lib/config.mjs';
import { ENDPOINTS, buildQuery, fetchAndWriteSnapshot } from './lib/overpass.mjs';

function parseArgs(argv) {
  let input;
  let out;
  let dryRun = false;
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === '--dry-run') {
      dryRun = true;
    } else if (arg === '--out') {
      out = argv[++i];
      if (!out) throw new Error('--out requires a path');
    } else if (arg.startsWith('--out=')) {
      out = arg.slice('--out='.length);
      if (!out) throw new Error('--out requires a path');
    } else if (arg.startsWith('--')) {
      throw new Error(`Unknown option ${arg}`);
    } else if (input === undefined) {
      input = arg;
    } else {
      throw new Error(`Unexpected argument ${arg}`);
    }
  }
  if (!input) {
    throw new Error(
      'Missing <slug-or-config>. Usage: node tools/map-pipeline/fetch-map.mjs <slug-or-config> [--out <path>] [--dry-run]',
    );
  }
  return { input, out, dryRun };
}

export async function runFetchCli(argv = process.argv.slice(2)) {
  try {
    const { input, out, dryRun } = parseArgs(argv);
    const { config } = await loadSectorConfig(input);
    const rawPath = out ? resolve(process.cwd(), out) : rawPathForSlug(config.slug);
    const label = config.sectorId !== undefined ? `Sector ${config.sectorId}` : config.slug;

    if (dryRun) {
      const query = buildQuery(config.bbox);
      console.log(`[map:fetch] dry run for ${config.slug} (${config.name})`);
      console.log(
        `[map:fetch] bbox ${JSON.stringify(config.bbox)} endpoints ${ENDPOINTS.join(', ')}`,
      );
      console.log(`[map:fetch] would write ${rawPath}`);
      console.log(query);
      return;
    }

    try {
      await fetchAndWriteSnapshot({
        bbox: config.bbox,
        outPath: rawPath,
        label,
      });
    } catch (error) {
      if (error && Array.isArray(error.failures)) {
        console.error(`[map:fetch] Could not fetch the ${label} snapshot. Attempts:`);
        for (const failure of error.failures) console.error(`  - ${failure}`);
        console.error(
          '[map:fetch] Check network access, or re-run later; the existing raw snapshot (if any) was left untouched.',
        );
        process.exitCode = 1;
        return;
      }
      throw error;
    }
  } catch (error) {
    console.error(`[map:fetch] ${error instanceof Error ? error.message : String(error)}`);
    process.exitCode = 1;
  }
}

const isMain =
  process.argv[1] !== undefined && import.meta.url === pathToFileURL(resolve(process.argv[1])).href;
if (isMain) await runFetchCli();
