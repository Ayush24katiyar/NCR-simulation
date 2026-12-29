#!/usr/bin/env node
/**
 * Stage 0 smoke test for the built web slice. Expects a server already running
 * (vite preview on http://127.0.0.1:4173/ by default; override with BASE_URL).
 * Launches local Chrome/Edge headless via playwright-core, waits for the scene,
 * cycles presets, takes a night screenshot and prints a JSON report.
 */
import { existsSync, mkdirSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, '../..');
const ARTIFACTS_DIR = path.join(REPO_ROOT, 'artifacts');
const BASE_URL = process.env.BASE_URL || 'http://127.0.0.1:4173/';
const SCREENSHOT_PATH = path.join(ARTIFACTS_DIR, 'sector18-night.png');
const VIEWPORT = { width: 1600, height: 900 };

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

async function readDebug(page) {
  return page.evaluate(() => window.__NCR_DEBUG__ ?? null);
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

  const consoleErrors = [];
  const pageErrors = [];
  const result = {
    ok: false,
    baseUrl: BASE_URL,
    browser: executablePath,
    ready: false,
    debug: null,
    debugAfterPreset1: null,
    debugAfterPreset3: null,
    consoleErrors,
    pageErrors,
    screenshot: null,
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
      await page.waitForFunction(() => window.__NCR_READY__ === true, null, { timeout: 45000 });
      result.ready = true;
    } catch {
      result.overlayText = await readOverlayText(page).catch(() => '');
      result.debug = await readDebug(page).catch(() => null);
      const failureShot = path.join(ARTIFACTS_DIR, 'sector18-failure.png');
      await page.screenshot({ path: failureShot }).catch(() => {});
      result.screenshot = failureShot;
      return result;
    }

    await sleep(2500);
    result.debug = await readDebug(page);

    await page.evaluate(() => window.__NCR_SET_PRESET__?.(1));
    await sleep(800);
    result.debugAfterPreset1 = await readDebug(page);

    await page.evaluate(() => window.__NCR_SET_PRESET__?.(3));
    await sleep(1200);
    result.debugAfterPreset3 = await readDebug(page);

    await page.screenshot({ path: SCREENSHOT_PATH, fullPage: false });
    result.screenshot = SCREENSHOT_PATH;
    return result;
  } finally {
    await browser.close().catch(() => {});
  }
}

let result;
try {
  result = await main();
  const presetOk =
    result.debugAfterPreset3 === null || result.debugAfterPreset3.preset === 3;
  result.ok = result.ready && result.pageErrors.length === 0 && result.debug !== null && presetOk;
  if (result.ready && !result.debug) {
    result.note = 'Scene became ready but window.__NCR_DEBUG__ was never published.';
  }
} catch (error) {
  result = {
    ok: false,
    error: error instanceof Error ? error.message : String(error),
  };
}

console.log(JSON.stringify(result, null, 2));
process.exit(result.ok ? 0 : 1);
