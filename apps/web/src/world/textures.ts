import { DynamicTexture } from '@babylonjs/core/Materials/Textures/dynamicTexture';
import { Texture } from '@babylonjs/core/Materials/Textures/texture';
import type { Scene } from '@babylonjs/core/scene';
import { createRng, hashString } from '@ncr/shared';
import type { BuildingKind, Rng } from '@ncr/shared';

/**
 * Procedural placeholder textures. One facade tile covers 2 bays x 2 floors so
 * window lighting does not repeat identically on every storey of a building.
 */

export const FACADE_TILE_SIZE = 128;
export const FACADE_BAYS = 2;
export const FACADE_FLOORS = 2;
export const BAY_METRES = 7.0;
export const FLOOR_METRES = 3.2;

export interface FacadeTextures {
  diffuse: DynamicTexture;
  emissive: DynamicTexture;
}

interface FacadeStyle {
  wall: number;
  windowInsetX: number;
  windowTop: number;
  windowBottom: number;
  litChance: number;
}

const FACADE_STYLE: Record<BuildingKind, FacadeStyle> = {
  commercial: { wall: 206, windowInsetX: 9, windowTop: 12, windowBottom: 53, litChance: 0.62 },
  residential: { wall: 196, windowInsetX: 12, windowTop: 14, windowBottom: 51, litChance: 0.5 },
  education: { wall: 202, windowInsetX: 10, windowTop: 12, windowBottom: 50, litChance: 0.36 },
  religious: { wall: 210, windowInsetX: 16, windowTop: 14, windowBottom: 50, litChance: 0.56 },
  industrial: { wall: 188, windowInsetX: 8, windowTop: 11, windowBottom: 48, litChance: 0.4 },
  other: { wall: 198, windowInsetX: 11, windowTop: 13, windowBottom: 51, litChance: 0.46 },
};

type Ctx = ReturnType<DynamicTexture['getContext']>;

const WARM_LIGHTS: ReadonlyArray<readonly [number, number, number]> = [
  [255, 194, 116],
  [255, 172, 92],
  [255, 214, 150],
  [226, 230, 255],
];

function gray(value: number, alpha = 1): string {
  const v = Math.max(0, Math.min(255, Math.round(value)));
  return alpha >= 1 ? `rgb(${v},${v},${v})` : `rgba(${v},${v},${v},${alpha})`;
}

function makeDynamicTexture(name: string, size: number, scene: Scene): DynamicTexture {
  const texture = new DynamicTexture(name, size, scene, true);
  texture.hasAlpha = false;
  texture.wrapU = Texture.WRAP_ADDRESSMODE;
  texture.wrapV = Texture.WRAP_ADDRESSMODE;
  return texture;
}

function drawWindow(
  ctx: Ctx,
  x0: number,
  y0: number,
  x1: number,
  y1: number,
  wall: number,
): void {
  const w = x1 - x0;
  const h = y1 - y0;
  ctx.fillStyle = gray(wall - 54);
  ctx.fillRect(x0 - 3, y0 - 3, w + 6, h + 6);

  const glass = ctx.createLinearGradient(0, y0, 0, y1);
  glass.addColorStop(0, 'rgb(24,30,38)');
  glass.addColorStop(0.55, 'rgb(40,48,58)');
  glass.addColorStop(1, 'rgb(20,24,30)');
  ctx.fillStyle = glass;
  ctx.fillRect(x0, y0, w, h);

  // Slanted sky reflection across the pane.
  ctx.fillStyle = 'rgba(196,210,224,0.14)';
  ctx.beginPath();
  ctx.moveTo(x0 + w * 0.16, y0);
  ctx.lineTo(x0 + w * 0.42, y0);
  ctx.lineTo(x0 + w * 0.18, y1);
  ctx.lineTo(x0, y1);
  ctx.lineTo(x0, y0 + h * 0.28);
  ctx.closePath();
  ctx.fill();

  ctx.fillStyle = gray(wall - 62);
  ctx.fillRect(x0 + w / 2 - 1.5, y0, 3, h);
  ctx.fillRect(x0, y0 + h * 0.42, w, 2.5);

  ctx.fillStyle = gray(wall + 16);
  ctx.fillRect(x0 - 5, y1 + 2, w + 10, 4);
}

function drawLitWindow(
  ctx: Ctx,
  x0: number,
  y0: number,
  x1: number,
  y1: number,
  rng: Rng,
): void {
  const w = x1 - x0;
  const h = y1 - y0;
  const color = WARM_LIGHTS[Math.floor(rng() * WARM_LIGHTS.length)] ?? WARM_LIGHTS[0]!;
  const brightness = 0.72 + rng() * 0.28;
  const [r, g, b] = color;

  ctx.fillStyle = `rgba(${r},${g},${b},${0.35 * brightness})`;
  ctx.fillRect(x0 - 2, y0 - 2, w + 4, h + 4);
  ctx.fillStyle = `rgba(${r},${g},${b},${0.9 * brightness})`;
  ctx.fillRect(x0 + 2, y0 + 2, w - 4, h - 4);

  // Curtains or half-drawn blinds leave the lower or upper pane darker.
  if (rng() < 0.55) {
    ctx.fillStyle = `rgba(0,0,0,${0.25 + rng() * 0.3})`;
    const cover = (h - 4) * (0.22 + rng() * 0.32);
    ctx.fillRect(x0 + 2, rng() < 0.5 ? y0 + 2 : y1 - 2 - cover, w - 4, cover);
  }
  // Mullion silhouette.
  ctx.fillStyle = 'rgba(0,0,0,0.6)';
  ctx.fillRect(x0 + w / 2 - 1.5, y0, 3, h);
  ctx.fillRect(x0, y0 + h * 0.42, w, 2.5);
}

/** Grayscale facade (tinted by material.diffuseColor) plus a warm emissive window mask. */
export function createFacadeTextures(scene: Scene, kind: BuildingKind): FacadeTextures {
  const style = FACADE_STYLE[kind];
  const size = FACADE_TILE_SIZE;
  const cell = size / FACADE_BAYS;
  const diffuse = makeDynamicTexture(`facade-diffuse-${kind}`, size, scene);
  const emissive = makeDynamicTexture(`facade-emissive-${kind}`, size, scene);

  const dctx = diffuse.getContext();
  const rng = createRng(hashString(`facade-diffuse-${kind}`));
  dctx.fillStyle = gray(style.wall);
  dctx.fillRect(0, 0, size, size);

  // Mottled plaster so large walls do not read as flat plastic.
  for (let i = 0; i < 120; i++) {
    const shade = style.wall + (rng() - 0.5) * 30;
    dctx.fillStyle = gray(shade, 0.28);
    dctx.fillRect(rng() * size, rng() * size, 5 + rng() * 20, 3 + rng() * 14);
  }
  // Floor slab band at the bottom of every storey.
  dctx.fillStyle = gray(style.wall - 26, 0.75);
  dctx.fillRect(0, size - 7, size, 7);
  dctx.fillStyle = gray(style.wall + 10, 0.55);
  dctx.fillRect(0, 0, size, 2);

  const ectx = emissive.getContext();
  const erng = createRng(hashString(`facade-emissive-${kind}`));
  ectx.fillStyle = '#000';
  ectx.fillRect(0, 0, size, size);

  for (let col = 0; col < FACADE_BAYS; col++) {
    for (let row = 0; row < FACADE_FLOORS; row++) {
      const cellX = col * cell;
      const cellY = row * cell;
      const jitter = (rng() - 0.5) * 4;
      const x0 = cellX + style.windowInsetX + jitter;
      const x1 = cellX + cell - style.windowInsetX + jitter;
      const y0 = cellY + style.windowTop;
      const y1 = cellY + style.windowBottom;
      drawWindow(dctx, x0, y0, x1, y1, style.wall);

      if (erng() < style.litChance) {
        drawLitWindow(ectx, x0, y0, x1, y1, erng);
      } else if (erng() < 0.35) {
        // Unlit but occupied: a faint cool TV/phone glow inside.
        ectx.fillStyle = 'rgba(70, 86, 120, 0.22)';
        ectx.fillRect(x0 + 4, y0 + 4, x1 - x0 - 8, (y1 - y0) * 0.4);
      }
    }
  }

  diffuse.update();
  emissive.update();
  return { diffuse, emissive };
}

export interface GrainOptions {
  seed: number;
  base?: number;
  spread?: number;
  streakChance?: number;
  uScale?: number;
  vScale?: number;
  size?: number;
}

/** Tileable grayscale grain used (tinted) on ground, roads and parks. */
export function createGrainTexture(scene: Scene, name: string, options: GrainOptions): DynamicTexture {
  const size = options.size ?? 128;
  const base = options.base ?? 208;
  const spread = options.spread ?? 26;
  const texture = makeDynamicTexture(name, size, scene);
  texture.uScale = options.uScale ?? 1;
  texture.vScale = options.vScale ?? 1;
  const ctx = texture.getContext();
  const rng = createRng(options.seed);

  ctx.fillStyle = gray(base);
  ctx.fillRect(0, 0, size, size);

  for (let i = 0; i < 260; i++) {
    const shade = base + (rng() - 0.5) * spread * 2;
    ctx.fillStyle = gray(shade, 0.35);
    const speck = 1 + rng() * 3.5;
    ctx.fillRect(rng() * size, rng() * size, speck, speck);
  }
  for (let i = 0; i < 24; i++) {
    const shade = base + (rng() - 0.5) * spread * 2.4;
    ctx.fillStyle = gray(shade, 0.22);
    ctx.beginPath();
    ctx.arc(rng() * size, rng() * size, 4 + rng() * 14, 0, Math.PI * 2);
    ctx.fill();
  }
  // Occasional tar streaks / worn patches.
  const streaks = Math.round((options.streakChance ?? 0.15) * 12);
  for (let i = 0; i < streaks; i++) {
    ctx.strokeStyle = gray(base - spread * 1.6, 0.3);
    ctx.lineWidth = 1 + rng() * 2;
    ctx.beginPath();
    const x = rng() * size;
    const y = rng() * size;
    ctx.moveTo(x, y);
    ctx.lineTo(x + (rng() - 0.5) * 34, y + (rng() - 0.5) * 34);
    ctx.stroke();
  }

  texture.update();
  return texture;
}
