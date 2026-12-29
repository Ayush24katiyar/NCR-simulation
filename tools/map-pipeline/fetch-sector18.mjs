// Fetch the Sector 18 OSM snapshot (thin wrapper around fetch-map.mjs).
// Usage: npm run map:fetch  (or: node tools/map-pipeline/fetch-sector18.mjs)

import { runFetchCli } from './fetch-map.mjs';

await runFetchCli(['sector18']);
