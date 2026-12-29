import type {
  WorldBounds,
  WorldChunkDef,
  WorldManifest,
} from '../../world/WorldManifest';

export interface MinimapPlayer {
  x: number;
  z: number;
  heading: number;
}

export interface MinimapState {
  currentSlug: string | null;
  activeSlugs: readonly string[];
  /** Travel-chain neighbours of the current chunk (subtle pending highlight). */
  chainSlugs: readonly string[];
}

export interface WorldMinimap {
  draw(player: MinimapPlayer, state: MinimapState): void;
}

/** CSS pixel size of the minimap canvas; backing store is 2x. */
export const MINIMAP_CSS_SIZE = 216;

const SECTOR_FILL = 'rgba(86, 124, 170, 0.30)';
const CORRIDOR_FILL = 'rgba(110, 116, 140, 0.16)';
const ACTIVE_FILL = 'rgba(94, 170, 205, 0.32)';
const CURRENT_FILL = 'rgba(255, 210, 74, 0.28)';
const SECTOR_STROKE = 'rgba(180, 205, 235, 0.42)';
const CORRIDOR_STROKE = 'rgba(180, 190, 210, 0.24)';
const ACTIVE_STROKE = 'rgba(140, 210, 240, 0.85)';
const CURRENT_STROKE = '#ffd24a';
const CHAIN_STROKE = 'rgba(255, 210, 74, 0.55)';

function stateKey(state: MinimapState): string {
  return `${state.currentSlug ?? ''}|${[...state.activeSlugs].sort().join(',')}|${[...state.chainSlugs].sort().join(',')}`;
}

/**
 * World-scale, north-up minimap. All chunks in the manifest are drawn as
 * worldBounds rectangles over a fixed world extent (cached until the current /
 * active / chain sets change); the player arrow is stamped on each draw.
 */
export function createWorldMinimap(canvas: HTMLCanvasElement, manifest: WorldManifest): WorldMinimap {
  const size = canvas.width;
  const unit = size / MINIMAP_CSS_SIZE;
  const ctx = canvas.getContext('2d');
  if (!ctx) throw new Error('Minimap requires a 2D canvas context');

  let minX = Infinity;
  let maxX = -Infinity;
  let minZ = Infinity;
  let maxZ = -Infinity;
  for (const chunk of manifest.chunks) {
    const b = chunk.worldBounds;
    if (b.minX < minX) minX = b.minX;
    if (b.maxX > maxX) maxX = b.maxX;
    if (b.minZ < minZ) minZ = b.minZ;
    if (b.maxZ > maxZ) maxZ = b.maxZ;
  }
  if (!Number.isFinite(minX)) {
    minX = -1;
    maxX = 1;
    minZ = -1;
    maxZ = 1;
  }
  const pad = 8 * unit;
  const spanX = Math.max(maxX - minX, 1);
  const spanZ = Math.max(maxZ - minZ, 1);
  const scale = Math.min((size - pad * 2) / spanX, (size - pad * 2) / spanZ);
  const offX = (size - spanX * scale) / 2 - minX * scale;
  const offZ = (size - spanZ * scale) / 2 - minZ * scale;
  const toX = (x: number): number => x * scale + offX;
  const toY = (z: number): number => z * scale + offZ;

  const base = document.createElement('canvas');
  base.width = size;
  base.height = size;
  const bctx = base.getContext('2d');
  if (!bctx) throw new Error('Minimap requires a 2D canvas context');
  let cachedKey = '';

  const drawChunkRect = (
    chunk: WorldChunkDef,
    fill: string,
    stroke: string,
    lineWidth: number,
    dash: number[] = [],
  ): void => {
    const b: WorldBounds = chunk.worldBounds;
    const x = toX(b.minX);
    const y = toY(b.minZ);
    const w = (b.maxX - b.minX) * scale;
    const h = (b.maxZ - b.minZ) * scale;
    bctx.fillStyle = fill;
    bctx.fillRect(x, y, w, h);
    bctx.setLineDash(dash);
    bctx.strokeStyle = stroke;
    bctx.lineWidth = lineWidth;
    bctx.strokeRect(x, y, w, h);
    bctx.setLineDash([]);
  };

  const drawBase = (state: MinimapState): void => {
    const active = new Set(state.activeSlugs);
    const chain = new Set(state.chainSlugs);
    const current = state.currentSlug;
    bctx.clearRect(0, 0, size, size);
    bctx.fillStyle = '#0b1118';
    bctx.fillRect(0, 0, size, size);

    // Three passes so active chunks sit above base chunks and current wins.
    const pass = (predicate: (chunk: WorldChunkDef) => boolean, draw: (chunk: WorldChunkDef) => void): void => {
      for (const chunk of manifest.chunks) {
        if (predicate(chunk)) draw(chunk);
      }
    };

    pass(
      (chunk) => chunk.slug !== current && !active.has(chunk.slug),
      (chunk) => {
        const isSector = chunk.kind === 'sector';
        if (chain.has(chunk.slug)) {
          drawChunkRect(chunk, CORRIDOR_FILL, CHAIN_STROKE, 1.2 * unit, [3 * unit, 2.5 * unit]);
        } else {
          drawChunkRect(
            chunk,
            isSector ? SECTOR_FILL : CORRIDOR_FILL,
            isSector ? SECTOR_STROKE : CORRIDOR_STROKE,
            1 * unit,
          );
        }
      },
    );
    pass(
      (chunk) => chunk.slug !== current && active.has(chunk.slug),
      (chunk) => drawChunkRect(chunk, ACTIVE_FILL, ACTIVE_STROKE, 1.4 * unit),
    );
    pass(
      (chunk) => chunk.slug === current,
      (chunk) => drawChunkRect(chunk, CURRENT_FILL, CURRENT_STROKE, 2 * unit),
    );
  };

  return {
    draw(player: MinimapPlayer, state: MinimapState): void {
      const key = stateKey(state);
      if (key !== cachedKey) {
        cachedKey = key;
        drawBase(state);
      }
      ctx.clearRect(0, 0, size, size);
      ctx.drawImage(base, 0, 0);

      const px = Math.max(10 * unit, Math.min(size - 10 * unit, toX(player.x)));
      const py = Math.max(10 * unit, Math.min(size - 10 * unit, toY(player.z)));
      // Heading 0 faces +Z, which is down on a north-up map.
      const fx = Math.sin(player.heading);
      const fy = Math.cos(player.heading);
      const sx = Math.cos(player.heading);
      const sy = -Math.sin(player.heading);
      const tip = 7 * unit;
      const tail = 4.2 * unit;
      const half = 4.4 * unit;

      ctx.beginPath();
      ctx.arc(px, py, 8 * unit, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(255, 210, 74, 0.22)';
      ctx.fill();

      ctx.beginPath();
      ctx.moveTo(px + fx * tip, py + fy * tip);
      ctx.lineTo(px - fx * tail + sx * half, py - fy * tail + sy * half);
      ctx.lineTo(px - fx * tail - sx * half, py - fy * tail - sy * half);
      ctx.closePath();
      ctx.fillStyle = '#ffd24a';
      ctx.fill();
      ctx.lineWidth = 1.5 * unit;
      ctx.strokeStyle = '#0b0f14';
      ctx.stroke();
    },
  };
}
