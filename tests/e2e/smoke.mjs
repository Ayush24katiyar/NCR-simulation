#!/usr/bin/env node
/**
 * Smoke test for the world-streaming viewer. Expects a server already running
 * (`npm run preview` on http://127.0.0.1:4173/ by default; override with
 * BASE_URL; note Vite preview may bind to localhost only, in which case use
 * BASE_URL=http://localhost:4173/). Launches local Chrome/Edge headless via
 * playwright-core, waits on window.__NCR_WORLD_DEBUG__ conditions (never fixed
 * sleeps for chunk readiness), verifies ownership counts against world.json
 * plus the map files, teleports through the sector 18 -> corridor-18-15 ->
 * sector 15 chain, takes screenshots and prints a JSON report.
 */
import { existsSync, mkdirSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, '../..');
const MAPS_DIR = path.join(REPO_ROOT, 'apps/web/public/maps');
const ARTIFACTS_DIR = path.join(REPO_ROOT, 'artifacts');
const BASE_URL = process.env.BASE_URL || 'http://127.0.0.1:4173/';
const SCREENSHOT_SECTOR18 = path.join(ARTIFACTS_DIR, 'world-sector18.png');
const SCREENSHOT_CORRIDOR = path.join(ARTIFACTS_DIR, 'world-corridor-18-15.png');
const VIEWPORT = { width: 1600, height: 900 };
// Headless Chrome uses SwiftShader (~3-6 fps), so every wait is generous.
const READY_TIMEOUT = 90000;
const STATE_TIMEOUT = 90000;
const PRESET_TIMEOUT = 20000;

function findBrowserExecutable() {
  const fromEnv = process.env.CHROME_PATH;
  if (fromEnv) {
    if (existsSync(fromEnv)) return fromEnv;
    throw new Error(`CHROME_PATH points to a missing file: ${fromEnv}`);
  }
  const programFiles = process.env.ProgramFiles || 'C:\\Program Files';
  const programFilesX86 = process.env['ProgramFiles(x86)'] || 'C:\\Program Files (x86)';
  const localAppData = process.env.LOCALAPPDATA || '';
  const candidates = [
    path.join(programFiles, 'Google', 'Chrome', 'Application', 'chrome.exe'),
    path.join(programFilesX86, 'Google', 'Chrome', 'Application', 'chrome.exe'),
    path.join(localAppData, 'Google', 'Chrome', 'Application', 'chrome.exe'),
    path.join(programFiles, 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
    path.join(programFilesX86, 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
    path.join(localAppData, 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    '/usr/bin/google-chrome',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
    '/usr/bin/microsoft-edge',
  ];
  for (const candidate of candidates) {
    if (candidate && existsSync(candidate)) return candidate;
  }
  throw new Error('No Chrome/Edge executable found. Set CHROME_PATH to a Chromium-based browser.');
}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

/**
 * Mirrors WorldManifest ownership in Node: sectors beat corridors; sectors by
 * slug; corridors by earliest index in any travel chain, then by slug.
 */
function computeExpectedOwnership() {
  const world = JSON.parse(readFileSync(path.join(MAPS_DIR, 'world.json'), 'utf8'));
  const chainPosition = new Map();
  for (const link of world.links) {
    link.routeSlugChain.forEach((slug, index) => {
      const previous = chainPosition.get(slug);
      if (previous === undefined || index < previous) chainPosition.set(slug, index);
    });
  }
  const rank = (chunk) => {
    if (chunk.kind === 'sector') return 0;
    return chainPosition.has(chunk.slug) ? chainPosition.get(chunk.slug) : Infinity;
  };
  const order = [...world.chunks].sort((a, b) => {
    const kindDelta = (a.kind === 'sector' ? 0 : 1) - (b.kind === 'sector' ? 0 : 1);
    if (kindDelta !== 0) return kindDelta;
    const ra = rank(a);
    const rb = rank(b);
    if (ra !== rb) return ra - rb;
    return a.slug < b.slug ? -1 : a.slug > b.slug ? 1 : 0;
  });
  const ownerAt = (x, z) => {
    for (const chunk of order) {
      const b = chunk.worldBounds;
      if (x >= b.minX - 1e-6 && x <= b.maxX + 1e-6 && z >= b.minZ - 1e-6 && z <= b.maxZ + 1e-6) {
        return chunk.slug;
      }
    }
    return null;
  };

  const perChunk = {};
  const keptIds = new Map();
  const rawIds = new Map();
  let totalKept = 0;
  let totalDropped = 0;
  let rawSharedBuildingIds = 0;
  for (const chunk of world.chunks) {
    const map = JSON.parse(readFileSync(path.join(MAPS_DIR, chunk.map), 'utf8'));
    let kept = 0;
    let dropped = 0;
    for (const building of map.buildings) {
      if (!rawIds.has(building.id)) rawIds.set(building.id, new Set());
      rawIds.get(building.id).add(chunk.slug);
      const col = building.collider;
      if (!Array.isArray(col) || col.length < 4) {
        dropped++;
        continue;
      }
      const cx = (col[0] + col[2]) / 2 + chunk.worldOffset.x;
      const cz = (col[1] + col[3]) / 2 + chunk.worldOffset.z;
      if (ownerAt(cx, cz) === chunk.slug) {
        kept++;
        if (!keptIds.has(building.id)) keptIds.set(building.id, []);
        keptIds.get(building.id).push(chunk.slug);
      } else {
        dropped++;
      }
    }
    perChunk[chunk.slug] = { kept, dropped, buildingsInMap: map.buildings.length };
    totalKept += kept;
    totalDropped += dropped;
  }
  const duplicateKeptBuildingIds = [];
  for (const [id, owners] of keptIds) {
    if (owners.length > 1) duplicateKeptBuildingIds.push({ id, owners });
  }
  for (const owners of rawIds.values()) {
    if (owners.size > 1) rawSharedBuildingIds++;
  }
  const keptBuildingIdsSharedAcrossChunks = duplicateKeptBuildingIds.length;
  const distToBounds = (bounds, x, z) => {
    const dx = Math.max(bounds.minX - x, 0, x - bounds.maxX);
    const dz = Math.max(bounds.minZ - z, 0, z - bounds.maxZ);
    return Math.hypot(dx, dz);
  };
  const sector18 = world.chunks.find((chunk) => chunk.slug === 'sector18');
  const sector15Map = JSON.parse(readFileSync(path.join(MAPS_DIR, 'sector15.json'), 'utf8'));
  const sector15 = world.chunks.find((chunk) => chunk.slug === 'sector15');
  const sector15Spawn = {
    x: sector15Map.spawn.x + sector15.worldOffset.x,
    z: sector15Map.spawn.z + sector15.worldOffset.z,
  };
  return {
    order: order.map((chunk) => chunk.slug),
    perChunk,
    totalKept,
    totalDropped,
    rawSharedBuildingIds,
    keptBuildingIdsSharedAcrossChunks,
    duplicateKeptBuildingIds,
    sector18DistanceFromSector15Spawn: Math.round(
      distToBounds(sector18.worldBounds, sector15Spawn.x, sector15Spawn.z),
    ),
  };
}

function summarizeDebug(debug) {
  if (!debug) return null;
  const chunks = {};
  for (const [slug, chunk] of Object.entries(debug.chunks)) {
    chunks[slug] = {
      state: chunk.state,
      active: chunk.active,
      resident: chunk.resident,
      keptBuildings: chunk.keptBuildings,
      droppedBuildings: chunk.droppedBuildings,
      fetchMs: chunk.fetchMs,
      buildMs: chunk.buildMs,
      activateMs: chunk.activateMs,
      activatedAt: chunk.activatedAt,
    };
  }
  return {
    currentSlug: debug.currentSlug,
    player: debug.player,
    activeChunks: debug.activeChunks,
    readyChunks: debug.readyChunks,
    residentCount: debug.residentCount,
    drawCalls: debug.drawCalls,
    fps: debug.fps,
    frameMs: debug.frameMs,
    frameMsP95: debug.frameMsP95,
    preset: debug.preset,
    presetName: debug.presetName,
    vehicles: debug.vehicles,
    shadowChunks: debug.shadowChunks,
    glowChunk: debug.glowChunk,
    chunks,
  };
}

async function waitForWorld(page, predicate, arg, timeout = STATE_TIMEOUT) {
  const deadline = Date.now() + timeout;
  let last = null;
  while (Date.now() < deadline) {
    last = await page.evaluate(() => window.__NCR_WORLD_DEBUG__ ?? null).catch(() => null);
    if (last && predicate(last, arg)) return last;
    await sleep(120);
  }
  const state = last?.chunks
    ? Object.entries(last.chunks)
        .filter(([, chunk]) => chunk.state !== 'Unloaded')
        .map(([slug, chunk]) => `${slug}:${chunk.state}`)
        .join(', ')
    : 'no debug state';
  throw new Error(`Timed out after ${timeout} ms waiting for world debug condition (current=${last?.currentSlug ?? 'n/a'}; ${state})`);
}

async function readOverlayText(page) {
  return page.evaluate(() => {
    const loading = document.getElementById('loading');
    if (!loading) return '';
    return (loading.textContent || '').replace(/\s+/g, ' ').trim();
  });
}

async function main() {
  const executablePath = findBrowserExecutable();
  mkdirSync(ARTIFACTS_DIR, { recursive: true });
  const expected = computeExpectedOwnership();

  const consoleErrors = [];
  const pageErrors = [];
  const result = {
    ok: false,
    baseUrl: BASE_URL,
    browser: executablePath,
    ready: false,
    ownership: {
      order: expected.order,
      totalKept: expected.totalKept,
      totalDropped: expected.totalDropped,
      rawSharedBuildingIdsAcrossChunks: expected.rawSharedBuildingIds,
      keptBuildingIdsSharedAcrossChunks: expected.keptBuildingIdsSharedAcrossChunks,
      duplicateKeptBuildingIds: expected.duplicateKeptBuildingIds.length,
      sector18DistanceFromSector15Spawn: expected.sector18DistanceFromSector15Spawn,
      perChunk: {
        sector18: expected.perChunk.sector18,
        'corridor-18-15': expected.perChunk['corridor-18-15'],
        sector15: expected.perChunk.sector15,
      },
    },
    startDebug: null,
    corridorDebug: null,
    sector15Debug: null,
    presetDebug: null,
    checks: {},
    screenshots: { sector18: null, corridor: null },
    consoleErrors,
    pageErrors,
  };

  const browser = await chromium.launch({
    executablePath,
    headless: true,
    args: [
      '--enable-webgl',
      '--ignore-gpu-blocklist',
      '--enable-unsafe-swiftshader',
      '--use-angle=swiftshader',
    ],
  });

  try {
    const context = await browser.newContext({ viewport: VIEWPORT, deviceScaleFactor: 1 });
    const page = await context.newPage();
    page.on('console', (message) => {
      if (message.type() === 'error') consoleErrors.push(message.text());
    });
    page.on('pageerror', (error) => {
      pageErrors.push(error instanceof Error ? error.message : String(error));
    });

    await page.goto(BASE_URL, { waitUntil: 'load', timeout: 60000 });

    try {
      await page.waitForFunction(() => window.__NCR_READY__ === true, null, {
        timeout: READY_TIMEOUT,
        polling: 150,
      });
      result.ready = true;
    } catch {
      result.overlayText = await readOverlayText(page).catch(() => '');
      result.startDebug = summarizeDebug(await page.evaluate(() => window.__NCR_WORLD_DEBUG__ ?? null).catch(() => null));
      const failureShot = path.join(ARTIFACTS_DIR, 'world-failure.png');
      await page.screenshot({ path: failureShot }).catch(() => {});
      result.screenshots.failure = failureShot;
      result.note = 'Timed out waiting for window.__NCR_READY__';
      return result;
    }

    let debug = await waitForWorld(
      page,
      (d) =>
        d.currentSlug === 'sector18' &&
        d.chunks.sector18?.state === 'Active' &&
        d.chunks.sector18?.active === true &&
        d.vehicles === 0,
      null,
    );
    result.startDebug = summarizeDebug(debug);
    result.checks.startChunkActive =
      debug.currentSlug === 'sector18' &&
      debug.chunks.sector18?.state === 'Active' &&
      debug.chunks.sector18?.active === true;
    result.checks.vehiclesZero = debug.vehicles === 0;
    result.checks.sector18GigNoteInDom = await page.evaluate(() => {
      const note = document.querySelector('.hud-note');
      return Boolean(note && /Gig:/.test(note.textContent || ''));
    });
    result.checks.basicDebugCompat = await page.evaluate(
      () =>
        Boolean(
          window.__NCR_DEBUG__ &&
            window.__NCR_DEBUG__.chunk === 'sector18' &&
            window.__NCR_DEBUG__.vehicles === 0 &&
            typeof window.__NCR_DEBUG__.fps === 'number',
        ),
    );

    await sleep(1500);
    await page.screenshot({ path: SCREENSHOT_SECTOR18, fullPage: false });
    result.screenshots.sector18 = SCREENSHOT_SECTOR18;

    // Presets 1 and 3 cycle through __NCR_SET_PRESET__, then return to default.
    result.presetDebug = [];
    for (const presetIndex of [1, 3, 2]) {
      await page.evaluate((index) => window.__NCR_SET_PRESET__(index), presetIndex);
      const presetDebug = await waitForWorld(page, (d, index) => d.preset === index, presetIndex, PRESET_TIMEOUT);
      result.presetDebug.push({ preset: presetDebug.preset, presetName: presetDebug.presetName });
    }
    result.checks.presetCycle =
      result.presetDebug[0].preset === 1 &&
      result.presetDebug[1].preset === 3 &&
      result.presetDebug[2].preset === 2;

    // Teleport to the corridor chunk's spawn; wait until it is built and Active.
    await page.evaluate(() => window.__NCR_GOTO_CHUNK__('corridor-18-15'));
    debug = await waitForWorld(
      page,
      (d) =>
        d.currentSlug === 'corridor-18-15' &&
        d.chunks['corridor-18-15']?.state === 'Active' &&
        d.chunks['corridor-18-15']?.active === true &&
        d.activeChunks.includes('corridor-18-15'),
      null,
    );
    result.corridorDebug = summarizeDebug(debug);
    result.checks.corridorActiveAndReady =
      debug.currentSlug === 'corridor-18-15' &&
      debug.chunks['corridor-18-15']?.state === 'Active' &&
      debug.chunks['corridor-18-15']?.resident === true;
    result.checks.corridorKindTagInDom = await page.evaluate(() => {
      const tag = document.querySelector('.hud-kind-tag');
      return Boolean(tag && tag.textContent === 'Corridor');
    });
    await sleep(1800);
    await page.screenshot({ path: SCREENSHOT_CORRIDOR, fullPage: false });
    result.screenshots.corridor = SCREENSHOT_CORRIDOR;

    // Teleport to sector 15's world spawn; wait until it is Active, then wait
    // for sector 18 (1632 m away) to sleep.
    await page.evaluate(() => window.__NCR_GOTO_CHUNK__('sector15'));
    debug = await waitForWorld(
      page,
      (d) =>
        d.currentSlug === 'sector15' &&
        d.chunks.sector15?.state === 'Active' &&
        d.chunks.sector15?.active === true,
      null,
    );
    result.checks.sector15Active = true;
    try {
      debug = await waitForWorld(
        page,
        (d) =>
          d.chunks.sector18 &&
          d.chunks.sector18.active === false &&
          d.chunks.sector18.state === 'Sleeping',
        null,
        45000,
      );
      result.checks.sector18Slept = true;
    } catch {
      debug = await page.evaluate(() => window.__NCR_WORLD_DEBUG__ ?? null);
      result.checks.sector18Slept = false;
    }
    result.sector15Debug = summarizeDebug(debug);

    const finalDebug = await page.evaluate(() => window.__NCR_WORLD_DEBUG__ ?? null);
    const runtimeChunks = finalDebug?.chunks ?? {};
    const countChecks = [
      ['sector18', 'sector18'],
      ['corridor-18-15', 'corridor-18-15'],
      ['sector15', 'sector15'],
    ].map(([slug, expectedKey]) => ({
      slug,
      expectedKept: expected.perChunk[expectedKey].kept,
      runtimeKept: runtimeChunks[slug]?.keptBuildings ?? null,
      expectedDropped: expected.perChunk[expectedKey].dropped,
      runtimeDropped: runtimeChunks[slug]?.droppedBuildings ?? null,
    }));
    result.ownershipRuntimes = countChecks;
    result.checks.ownershipCountsMatch = countChecks.every(
      (entry) =>
        entry.runtimeKept === entry.expectedKept && entry.runtimeDropped === entry.expectedDropped,
    );
    result.checks.noDuplicateBuildings = expected.duplicateKeptBuildingIds.length === 0;
    result.checks.sector18WouldSleepAtSector15 =
      expected.sector18DistanceFromSector15Spawn > 950;
    result.checks.attributionVisible = await page.evaluate(() => {
      const el = document.querySelector('.hud-attribution');
      return Boolean(el && /OpenStreetMap/.test(el.textContent || ''));
    });
    result.checks.noPageErrors = pageErrors.length === 0;

    result.checks.all = Object.values(result.checks).every(Boolean);
    return result;
  } finally {
    await browser.close().catch(() => {});
  }
}

let result;
try {
  result = await main();
  if (result.ok === false && Object.keys(result.checks ?? {}).length === 0) {
    result.ok = false;
  } else {
    result.ok = Boolean(result.ready && result.checks.all && result.pageErrors.length === 0);
  }
} catch (error) {
  result = {
    ok: false,
    error: error instanceof Error ? error.message : String(error),
  };
}

console.log(JSON.stringify(result, null, 2));
process.exit(result.ok ? 0 : 1);
