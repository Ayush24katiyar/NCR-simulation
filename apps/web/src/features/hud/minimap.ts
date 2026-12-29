import type { MapData, RoadClass } from '@ncr/shared';

export interface MinimapPoint {
  x: number;
  z: number;
}

export interface MinimapPlayer extends MinimapPoint {
  heading: number;
}

export interface Minimap {
  /** Draw the player and traffic over the cached static base map. */
  draw(player: MinimapPlayer, traffic: readonly MinimapPoint[]): void;
}

const ROAD_DRAW_ORDER: readonly RoadClass[] = ['foot', 'local', 'major'];
const ROAD_COLOURS: Record<RoadClass, string> = {
  foot: '#6f757d',
  local: '#9da3ab',
  major: '#d4d7dc',
};

/**
 * North-up minimap of the slice. The static layer (parks, roads, buildings) is
 * rendered once into an offscreen canvas; each draw() only stamps the cached
 * image plus traffic dots and the player marker.
 */
export function createMinimap(canvas: HTMLCanvasElement, map: MapData): Minimap {
  const size = canvas.width;
  const ctx = canvas.getContext('2d');
  if (!ctx) throw new Error('Minimap requires a 2D canvas context');

  const unit = size / 180;
  const bounds = map.bounds;
  const centerX = (bounds.minX + bounds.maxX) / 2;
  const centerZ = (bounds.minZ + bounds.maxZ) / 2;
  const pad = 6 * unit;
  const scale = Math.min(
    (size - pad * 2) / Math.max(bounds.maxX - bounds.minX, 1),
    (size - pad * 2) / Math.max(bounds.maxZ - bounds.minZ, 1),
  );
  const toX = (x: number): number => size / 2 + (x - centerX) * scale;
  const toY = (z: number): number => size / 2 + (z - centerZ) * scale;

  const base = document.createElement('canvas');
  base.width = size;
  base.height = size;
  const bctx = base.getContext('2d');
  if (!bctx) throw new Error('Minimap requires a 2D canvas context');
  bctx.fillStyle = '#0c1117';
  bctx.fillRect(0, 0, size, size);

  // Subtle frame around the slice bounds.
  bctx.strokeStyle = 'rgba(255, 255, 255, 0.08)';
  bctx.lineWidth = unit;
  bctx.strokeRect(
    toX(bounds.minX),
    toY(bounds.minZ),
    (bounds.maxX - bounds.minX) * scale,
    (bounds.maxZ - bounds.minZ) * scale,
  );

  for (const park of map.parks) {
    if (park.footprint.length < 3) continue;
    bctx.beginPath();
    park.footprint.forEach(([x, z], index) => {
      if (index === 0) bctx.moveTo(toX(x), toY(z));
      else bctx.lineTo(toX(x), toY(z));
    });
    bctx.closePath();
    bctx.fillStyle = '#23402c';
    bctx.fill();
  }

  bctx.lineCap = 'round';
  bctx.lineJoin = 'round';
  for (const roadClass of ROAD_DRAW_ORDER) {
    bctx.strokeStyle = ROAD_COLOURS[roadClass];
    for (const road of map.roads) {
      if (road.class !== roadClass || road.points.length < 2) continue;
      bctx.lineWidth = Math.min(9 * unit, Math.max(1.2 * unit, road.width * scale));
      bctx.beginPath();
      road.points.forEach(([x, z], index) => {
        if (index === 0) bctx.moveTo(toX(x), toY(z));
        else bctx.lineTo(toX(x), toY(z));
      });
      bctx.stroke();
    }
  }

  bctx.fillStyle = '#212a35';
  bctx.strokeStyle = '#39434f';
  bctx.lineWidth = 0.6 * unit;
  for (const building of map.buildings) {
    if (building.footprint.length < 3) continue;
    bctx.beginPath();
    building.footprint.forEach(([x, z], index) => {
      if (index === 0) bctx.moveTo(toX(x), toY(z));
      else bctx.lineTo(toX(x), toY(z));
    });
    bctx.closePath();
    bctx.fill();
    bctx.stroke();
  }

  const draw = (player: MinimapPlayer, traffic: readonly MinimapPoint[]): void => {
    ctx.clearRect(0, 0, size, size);
    ctx.drawImage(base, 0, 0);

    ctx.fillStyle = '#ffb066';
    for (const dot of traffic) {
      ctx.beginPath();
      ctx.arc(toX(dot.x), toY(dot.z), 1.7 * unit, 0, Math.PI * 2);
      ctx.fill();
    }

    const px = toX(player.x);
    const py = toY(player.z);
    // Heading 0 faces +Z, which is down on a north-up map.
    const fx = Math.sin(player.heading);
    const fy = Math.cos(player.heading);
    const sx = Math.cos(player.heading);
    const sy = -Math.sin(player.heading);
    const tip = 7.5 * unit;
    const tail = 4.5 * unit;
    const half = 4.4 * unit;

    ctx.beginPath();
    ctx.arc(px, py, 7 * unit, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(255, 210, 74, 0.2)';
    ctx.fill();

    ctx.beginPath();
    ctx.moveTo(px + fx * tip, py + fy * tip);
    ctx.lineTo(px - fx * tail + sx * half, py - fy * tail + sy * half);
    ctx.lineTo(px - fx * tail - sx * half, py - fy * tail - sy * half);
    ctx.closePath();
    ctx.fillStyle = '#ffd24a';
    ctx.fill();
    ctx.lineWidth = 1.4 * unit;
    ctx.strokeStyle = '#0b0f14';
    ctx.stroke();
  };

  return { draw };
}
