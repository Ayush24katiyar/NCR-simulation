// Convert the raw Sector 18 OSM snapshot into the game's static map JSON.
// Thin wrapper around build-map.mjs + sectors/sector18.json.
// Usage: npm run map:build  (or: node tools/map-pipeline/build-sector18.mjs)

import { runBuildCli } from './build-map.mjs';

await runBuildCli(['sector18']);
