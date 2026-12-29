import { SECTOR18_GIGS } from '@ncr/content';
import type { MapData } from '@ncr/shared';
import { createMinimap } from './minimap';
import type { Minimap, MinimapPoint } from './minimap';

export interface HudState {
  speedKmh: number;
  fps: number;
  frameMs: number;
  x: number;
  z: number;
  heading: number;
  traffic: readonly MinimapPoint[];
}

const ATTRIBUTION = '© OpenStreetMap contributors · ODbL';
const MINIMAP_SIZE = 360; // 2x backing store for a 180px CSS canvas

/**
 * DOM overlay: title, current gig, time preset, minimap with attribution, control
 * hints, speed and rolling frame stats. Pointer events pass through to the canvas.
 */
export class Hud {
  private readonly root: HTMLDivElement;
  private readonly presetNameEl: HTMLElement;
  private readonly speedEl: HTMLElement;
  private readonly perfEl: HTMLElement;
  private readonly minimap: Minimap;

  constructor(parent: HTMLElement, map: MapData) {
    const root = document.createElement('div');
    root.className = 'hud';

    const gig = SECTOR18_GIGS[0];
    const gigTitle = gig ? `Gig: ${gig.title} · ₹${gig.rewardRupees}` : 'Gig: none scheduled';
    const gigSummary = gig ? `<div class="hud-gig-summary">${escapeHtml(gig.summary)}</div>` : '';

    root.innerHTML = `
      <section class="hud-title panel" aria-label="Location and gig">
        <div class="hud-title-main">NOIDA NCR — Sector 18 / Atta Market</div>
        <div class="hud-title-sub">single-player slice</div>
        <div class="hud-gig">
          <div class="hud-gig-title">${escapeHtml(gigTitle)}</div>
          ${gigSummary}
        </div>
      </section>
      <div class="hud-right">
        <div class="hud-preset panel" aria-live="polite">
          <span class="hud-preset-label">Time</span>
          <span class="hud-preset-name">Dusk</span>
        </div>
        <div class="hud-minimap panel">
          <canvas class="hud-minimap-canvas" width="${MINIMAP_SIZE}" height="${MINIMAP_SIZE}" aria-label="Sector 18 minimap"></canvas>
          <div class="hud-attribution">${ATTRIBUTION}</div>
        </div>
      </div>
      <div class="hud-controls panel">WASD/Arrows drive · Space brake · R reset · T cycle time · drag mouse orbit · wheel zoom</div>
      <div class="hud-stats panel" aria-label="Speed and frame rate">
        <div><span class="hud-speed-value">0</span><span class="hud-speed-unit">km/h</span></div>
        <div class="hud-perf">– fps · – ms</div>
      </div>
    `;
    parent.appendChild(root);

    this.root = root;
    this.presetNameEl = root.querySelector<HTMLElement>('.hud-preset-name')!;
    this.speedEl = root.querySelector<HTMLElement>('.hud-speed-value')!;
    this.perfEl = root.querySelector<HTMLElement>('.hud-perf')!;
    const canvas = root.querySelector<HTMLCanvasElement>('.hud-minimap-canvas')!;
    this.minimap = createMinimap(canvas, map);
  }

  setPresetName(name: string): void {
    this.presetNameEl.textContent = name;
  }

  update(state: HudState): void {
    this.speedEl.textContent = String(Math.round(Math.max(0, state.speedKmh)));
    this.perfEl.textContent = `${Math.round(state.fps)} fps · ${state.frameMs.toFixed(1)} ms`;
    this.minimap.draw(
      { x: state.x, z: state.z, heading: state.heading },
      state.traffic,
    );
  }

  dispose(): void {
    this.root.remove();
  }
}

function escapeHtml(text: string): string {
  return text
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;');
}
