import { SECTOR18_GIGS } from '@ncr/content';
import type { WorldChunkDef, WorldManifest } from '../../world/WorldManifest';
import { MINIMAP_CSS_SIZE, createWorldMinimap } from './minimap';
import type { WorldMinimap } from './minimap';

export interface HudState {
  currentSlug: string | null;
  activeSlugs: readonly string[];
  chainSlugs: readonly string[];
  x: number;
  z: number;
  heading: number;
  speedMs: number;
  fps: number;
  frameMs: number;
  drawCalls: number;
  residentCount: number;
}

const ATTRIBUTION = '© OpenStreetMap contributors · ODbL';
/** 2x backing store for a 216 px CSS minimap. */
const MINIMAP_BACKING = MINIMAP_CSS_SIZE * 2;

function escapeHtml(text: string): string {
  return text
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;');
}

function formatCoordinate(value: number): string {
  return Number.isFinite(value) ? value.toFixed(0) : '–';
}

/**
 * DOM overlay for the world-streaming viewer: current chunk title, time
 * preset, world minimap with attribution, control hints and marker stats.
 * Pointer events pass through to the canvas.
 */
export class Hud {
  private readonly root: HTMLDivElement;
  private readonly titleMain: HTMLElement;
  private readonly kindTag: HTMLElement;
  private readonly noteEl: HTMLElement;
  private readonly presetNameEl: HTMLElement;
  private readonly streamEl: HTMLElement;
  private readonly coordsEl: HTMLElement;
  private readonly speedEl: HTMLElement;
  private readonly perfEl: HTMLElement;
  private readonly statsEl: HTMLElement;
  private readonly minimap: WorldMinimap;
  private readonly minimapCanvas: HTMLCanvasElement;

  constructor(parent: HTMLElement, manifest: WorldManifest) {
    const root = document.createElement('div');
    root.className = 'hud';

    root.innerHTML = `
      <section class="hud-title panel" aria-label="Current chunk">
        <div class="hud-title-kicker">NCR SIMULATION</div>
        <div class="hud-title-main">–</div>
        <div class="hud-title-tags">
          <span class="hud-kind-tag" data-kind="none">World</span>
          <span class="hud-title-sub">world streaming slice · no vehicles</span>
        </div>
        <div class="hud-note"></div>
      </section>
      <div class="hud-right">
        <div class="hud-preset panel" aria-live="polite">
          <span class="hud-preset-label">Time</span>
          <span class="hud-preset-name">Dusk</span>
        </div>
        <div class="hud-stream panel">
          <span class="hud-stream-label">Chunks</span>
          <span class="hud-stream-value">– active · – resident</span>
        </div>
        <div class="hud-minimap panel">
          <canvas class="hud-minimap-canvas" width="${MINIMAP_BACKING}" height="${MINIMAP_BACKING}" aria-label="World chunk minimap"></canvas>
          <div class="hud-attribution">${ATTRIBUTION}</div>
        </div>
      </div>
      <div class="hud-controls panel">WASD / Arrows move · Shift fast · R reset to Sector 18 spawn · T cycle time · drag orbit · wheel zoom · 1/2/3 speed</div>
      <div class="hud-stats panel" aria-label="Marker position and frame stats">
        <div class="hud-coords">X – · Z –</div>
        <div class="hud-speed"><span class="hud-speed-value">0.0</span><span class="hud-speed-unit">m/s</span></div>
        <div class="hud-perf">– fps · – ms</div>
        <div class="hud-stats-stream">– active · – draw calls</div>
      </div>
    `;
    parent.appendChild(root);

    this.root = root;
    this.titleMain = root.querySelector<HTMLElement>('.hud-title-main')!;
    this.kindTag = root.querySelector<HTMLElement>('.hud-kind-tag')!;
    this.noteEl = root.querySelector<HTMLElement>('.hud-note')!;
    this.presetNameEl = root.querySelector<HTMLElement>('.hud-preset-name')!;
    this.streamEl = root.querySelector<HTMLElement>('.hud-stream-value')!;
    this.coordsEl = root.querySelector<HTMLElement>('.hud-coords')!;
    this.speedEl = root.querySelector<HTMLElement>('.hud-speed-value')!;
    this.perfEl = root.querySelector<HTMLElement>('.hud-perf')!;
    this.statsEl = root.querySelector<HTMLElement>('.hud-stats-stream')!;
    this.minimapCanvas = root.querySelector<HTMLCanvasElement>('.hud-minimap-canvas')!;
    this.minimap = createWorldMinimap(this.minimapCanvas, manifest);
  }

  setPresetName(name: string): void {
    this.presetNameEl.textContent = name;
  }

  /** Update title, kind tag, gig note and minimap label for the active chunk. */
  setChunk(def: WorldChunkDef | null): void {
    this.titleMain.textContent = def ? def.name : 'World streaming';
    this.kindTag.textContent = def ? (def.kind === 'sector' ? 'Sector' : 'Corridor') : 'World';
    this.kindTag.dataset.kind = def ? def.kind : 'none';
    this.minimapCanvas.setAttribute('aria-label', def ? `Chunk minimap: ${def.name}` : 'World chunk minimap');

    if (def?.slug === 'sector18') {
      const gig = SECTOR18_GIGS[0];
      const gigTitle = gig ? `Gig: ${gig.title} · ₹${gig.rewardRupees}` : 'Gig: none scheduled';
      const gigSummary = gig ? `<div class="hud-gig-summary">${escapeHtml(gig.summary)}</div>` : '';
      this.noteEl.innerHTML = `<div class="hud-gig"><div class="hud-gig-title">${escapeHtml(gigTitle)}</div>${gigSummary}</div>`;
    } else {
      this.noteEl.innerHTML =
        '<div class="hud-explore">Explore the corridor — follow the roads to the next sector.</div>';
    }
  }

  update(state: HudState): void {
    this.coordsEl.textContent = `X ${formatCoordinate(state.x)} · Z ${formatCoordinate(state.z)}`;
    this.speedEl.textContent = state.speedMs.toFixed(1);
    this.perfEl.textContent = `${Math.round(state.fps)} fps · ${state.frameMs.toFixed(1)} ms`;
    this.streamEl.textContent = `${state.activeSlugs.length} active · ${state.residentCount} resident`;
    this.statsEl.textContent = `${state.activeSlugs.length} active · ${state.drawCalls} draw calls`;
    this.minimap.draw(
      { x: state.x, z: state.z, heading: state.heading },
      {
        currentSlug: state.currentSlug,
        activeSlugs: state.activeSlugs,
        chainSlugs: state.chainSlugs,
      },
    );
  }

  dispose(): void {
    this.root.remove();
  }
}
