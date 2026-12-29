import type { MapCounts } from '@ncr/shared';

/**
 * World manifest (`public/maps/world.json`): the 20 Noida chunks, their world
 * placement, overlap metadata and the five travel chains. Everything here is
 * pure data/geometry so the streaming rules can be unit-reasoned about.
 */

export type ChunkKind = 'sector' | 'corridor';

export interface WorldBounds {
  minX: number;
  minZ: number;
  maxX: number;
  maxZ: number;
}

export interface WorldOffset {
  x: number;
  z: number;
}

export interface ChunkNeighbor {
  slug: string;
  overlapXm: number;
  overlapZm: number;
  relation: string;
}

export interface WorldChunkDef {
  slug: string;
  name: string;
  kind: ChunkKind;
  map: string;
  bbox: { south: number; west: number; north: number; east: number };
  origin: { lat: number; lon: number };
  worldOffset: WorldOffset;
  localBounds: WorldBounds;
  worldBounds: WorldBounds;
  sizeBytes: number;
  counts: MapCounts;
  neighbors: ChunkNeighbor[];
}

export interface WorldLinkDef {
  fromSlug: string;
  toSlug: string;
  via: string;
  roadNames: string[];
  /** Ordered chunk slugs from `fromSlug` to `toSlug`, inclusive. */
  routeSlugChain: string[];
  distanceM: number;
  source: string;
}

export interface WorldManifestMeta {
  name: string;
  anchor: { lat: number; lon: number };
  attribution: string;
  license: string;
  tileSizeM?: number;
  overlapM?: number;
  generatedAt?: string;
  projection?: string;
  coordinateRule?: string;
}

export interface WorldManifestData {
  meta: WorldManifestMeta;
  chunks: WorldChunkDef[];
  links: WorldLinkDef[];
}

export const DEFAULT_START_SLUG = 'sector18';
const OWNERSHIP_EPSILON = 1e-6;

function fail(message: string): never {
  throw new Error(`world.json: ${message}`);
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function numberAt(value: unknown, label: string): number {
  if (typeof value !== 'number' || !Number.isFinite(value)) fail(`${label} must be a finite number`);
  return value;
}

function stringAt(value: unknown, label: string): string {
  if (typeof value !== 'string' || value.length === 0) fail(`${label} must be a non-empty string`);
  return value;
}

function parseBounds(value: unknown, label: string): WorldBounds {
  if (!isRecord(value)) fail(`${label} must be an object`);
  const minX = numberAt(value.minX, `${label}.minX`);
  const minZ = numberAt(value.minZ, `${label}.minZ`);
  const maxX = numberAt(value.maxX, `${label}.maxX`);
  const maxZ = numberAt(value.maxZ, `${label}.maxZ`);
  if (maxX < minX || maxZ < minZ) fail(`${label} has inverted bounds`);
  return { minX, minZ, maxX, maxZ };
}

function parseCounts(value: unknown, label: string): MapCounts {
  const counts = isRecord(value) ? value : {};
  return {
    buildings: Math.max(0, Math.round(numberOrZero(counts.buildings))),
    roads: Math.max(0, Math.round(numberOrZero(counts.roads))),
    pois: Math.max(0, Math.round(numberOrZero(counts.pois))),
    routes: Math.max(0, Math.round(numberOrZero(counts.routes))),
    parks: Math.max(0, Math.round(numberOrZero(counts.parks))),
  };
}

function numberOrZero(value: unknown): number {
  return typeof value === 'number' && Number.isFinite(value) ? value : 0;
}

/** True when the point is inside the AABB, optionally grown by `margin` metres. */
export function boundsContain(bounds: WorldBounds, x: number, z: number, margin = 0): boolean {
  return (
    x >= bounds.minX - margin &&
    x <= bounds.maxX + margin &&
    z >= bounds.minZ - margin &&
    z <= bounds.maxZ + margin
  );
}

/** Shortest horizontal distance from the point to the AABB; 0 when inside. */
export function distanceToBounds(bounds: WorldBounds, x: number, z: number): number {
  const dx = Math.max(bounds.minX - x, 0, x - bounds.maxX);
  const dz = Math.max(bounds.minZ - z, 0, z - bounds.maxZ);
  return Math.hypot(dx, dz);
}

export function boundsCenter(bounds: WorldBounds): { x: number; z: number } {
  return { x: (bounds.minX + bounds.maxX) / 2, z: (bounds.minZ + bounds.maxZ) / 2 };
}

export function localToWorld(chunk: WorldChunkDef, x: number, z: number): { x: number; z: number } {
  return { x: x + chunk.worldOffset.x, z: z + chunk.worldOffset.z };
}

export function worldToLocal(chunk: WorldChunkDef, x: number, z: number): { x: number; z: number } {
  return { x: x - chunk.worldOffset.x, z: z - chunk.worldOffset.z };
}

function compareSlug(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}

export class WorldManifest {
  readonly meta: WorldManifestMeta;
  readonly chunks: readonly WorldChunkDef[];
  readonly links: readonly WorldLinkDef[];
  readonly mapsBaseUrl: string;

  private readonly bySlug = new Map<string, WorldChunkDef>();
  private readonly order: readonly WorldChunkDef[];
  private readonly chainIndex = new Map<string, number>();
  private readonly chainNeighborMap = new Map<string, string[]>();
  private readonly neighborMap = new Map<string, string[]>();

  private constructor(data: WorldManifestData, mapsBaseUrl: string) {
    this.meta = data.meta;
    this.chunks = data.chunks;
    this.links = data.links;
    this.mapsBaseUrl = mapsBaseUrl.endsWith('/') ? mapsBaseUrl : `${mapsBaseUrl}/`;
    for (const chunk of this.chunks) this.bySlug.set(chunk.slug, chunk);

    // Corridors are ranked by their earliest position in any travel chain so
    // that a chunk closer to Sector 18 wins an overlap against a later one.
    const chainPosition = new Map<string, number>();
    for (const link of this.links) {
      link.routeSlugChain.forEach((slug, index) => {
        const previous = chainPosition.get(slug);
        if (previous === undefined || index < previous) chainPosition.set(slug, index);
      });
    }
    for (const [slug, index] of chainPosition) this.chainIndex.set(slug, index);

    const rank = (chunk: WorldChunkDef): number =>
      chunk.kind === 'sector' ? 0 : this.chainIndex.get(chunk.slug) ?? Number.POSITIVE_INFINITY;

    this.order = [...this.chunks].sort((a, b) => {
      const kindDelta = (a.kind === 'sector' ? 0 : 1) - (b.kind === 'sector' ? 0 : 1);
      if (kindDelta !== 0) return kindDelta;
      const rankDelta = rank(a) - rank(b);
      if (rankDelta !== 0 && !(Number.isNaN(rankDelta))) return rankDelta;
      return compareSlug(a.slug, b.slug);
    });

    // Chain neighbours: prev/next around a slug in every link chain it belongs to.
    for (const chunk of this.chunks) this.chainNeighborMap.set(chunk.slug, []);
    for (const link of this.links) {
      const chain = link.routeSlugChain;
      for (let i = 0; i < chain.length; i++) {
        const list = this.chainNeighborMap.get(chain[i]!);
        if (!list) continue;
        for (const candidate of [chain[i - 1], chain[i + 1]]) {
          if (candidate && !list.includes(candidate)) list.push(candidate);
        }
      }
    }

    for (const chunk of this.chunks) {
      this.neighborMap.set(
        chunk.slug,
        chunk.neighbors.map((neighbor) => neighbor.slug).filter((slug) => this.bySlug.has(slug)),
      );
    }
  }

  static fromData(raw: unknown, mapsBaseUrl = './maps/'): WorldManifest {
    if (!isRecord(raw)) fail('root must be an object');
    if (!isRecord(raw.meta)) fail('meta must be an object');
    const metaRaw = raw.meta;
    const meta: WorldManifestMeta = {
      name: stringAt(metaRaw.name, 'meta.name'),
      anchor: {
        lat: numberAt(isRecord(metaRaw.anchor) ? metaRaw.anchor.lat : undefined, 'meta.anchor.lat'),
        lon: numberAt(isRecord(metaRaw.anchor) ? metaRaw.anchor.lon : undefined, 'meta.anchor.lon'),
      },
      attribution: stringAt(metaRaw.attribution, 'meta.attribution'),
      license: stringAt(metaRaw.license, 'meta.license'),
    };
    if (typeof metaRaw.tileSizeM === 'number') meta.tileSizeM = metaRaw.tileSizeM;
    if (typeof metaRaw.overlapM === 'number') meta.overlapM = metaRaw.overlapM;
    if (typeof metaRaw.generatedAt === 'string') meta.generatedAt = metaRaw.generatedAt;
    if (typeof metaRaw.projection === 'string') meta.projection = metaRaw.projection;
    if (typeof metaRaw.coordinateRule === 'string') meta.coordinateRule = metaRaw.coordinateRule;

    if (!Array.isArray(raw.chunks) || raw.chunks.length === 0) fail('chunks must be a non-empty array');
    const chunks: WorldChunkDef[] = raw.chunks.map((entry, index) => {
      const label = `chunks[${index}]`;
      if (!isRecord(entry)) fail(`${label} must be an object`);
      const kind = entry.kind;
      if (kind !== 'sector' && kind !== 'corridor') fail(`${label}.kind must be "sector" or "corridor"`);
      const worldOffsetRaw = entry.worldOffset;
      if (!isRecord(worldOffsetRaw)) fail(`${label}.worldOffset must be an object`);
      const bboxRaw = entry.bbox;
      if (!isRecord(bboxRaw)) fail(`${label}.bbox must be an object`);
      const originRaw = entry.origin;
      if (!isRecord(originRaw)) fail(`${label}.origin must be an object`);
      const neighborsRaw = Array.isArray(entry.neighbors) ? entry.neighbors : [];
      const neighbors: ChunkNeighbor[] = neighborsRaw.map((neighbor, n) => {
        if (!isRecord(neighbor)) fail(`${label}.neighbors[${n}] must be an object`);
        return {
          slug: stringAt(neighbor.slug, `${label}.neighbors[${n}].slug`),
          overlapXm: numberOrZero(neighbor.overlapXm),
          overlapZm: numberOrZero(neighbor.overlapZm),
          relation: typeof neighbor.relation === 'string' ? neighbor.relation : 'overlap',
        };
      });
      return {
        slug: stringAt(entry.slug, `${label}.slug`),
        name: stringAt(entry.name, `${label}.name`),
        kind,
        map: stringAt(entry.map, `${label}.map`),
        bbox: {
          south: numberAt(bboxRaw.south, `${label}.bbox.south`),
          west: numberAt(bboxRaw.west, `${label}.bbox.west`),
          north: numberAt(bboxRaw.north, `${label}.bbox.north`),
          east: numberAt(bboxRaw.east, `${label}.bbox.east`),
        },
        origin: {
          lat: numberAt(originRaw.lat, `${label}.origin.lat`),
          lon: numberAt(originRaw.lon, `${label}.origin.lon`),
        },
        worldOffset: {
          x: numberAt(worldOffsetRaw.x, `${label}.worldOffset.x`),
          z: numberAt(worldOffsetRaw.z, `${label}.worldOffset.z`),
        },
        localBounds: parseBounds(entry.localBounds, `${label}.localBounds`),
        worldBounds: parseBounds(entry.worldBounds, `${label}.worldBounds`),
        sizeBytes: numberOrZero(entry.sizeBytes),
        counts: parseCounts(entry.counts, `${label}.counts`),
        neighbors,
      };
    });

    const seen = new Set<string>();
    for (const chunk of chunks) {
      if (seen.has(chunk.slug)) fail(`duplicate chunk slug "${chunk.slug}"`);
      seen.add(chunk.slug);
    }
    for (const chunk of chunks) {
      for (const neighbor of chunk.neighbors) {
        if (!seen.has(neighbor.slug)) fail(`chunk "${chunk.slug}" references unknown neighbour "${neighbor.slug}"`);
      }
    }

    if (!Array.isArray(raw.links)) fail('links must be an array');
    const links: WorldLinkDef[] = raw.links.map((entry, index) => {
      const label = `links[${index}]`;
      if (!isRecord(entry)) fail(`${label} must be an object`);
      const fromSlug = stringAt(entry.fromSlug, `${label}.fromSlug`);
      const toSlug = stringAt(entry.toSlug, `${label}.toSlug`);
      if (!seen.has(fromSlug)) fail(`${label}.fromSlug "${fromSlug}" is not a chunk`);
      if (!seen.has(toSlug)) fail(`${label}.toSlug "${toSlug}" is not a chunk`);
      if (!Array.isArray(entry.routeSlugChain) || entry.routeSlugChain.length < 2) {
        fail(`${label}.routeSlugChain must have at least two chunks`);
      }
      const routeSlugChain = entry.routeSlugChain.map((slug, i) => {
        const value = stringAt(slug, `${label}.routeSlugChain[${i}]`);
        if (!seen.has(value)) fail(`${label}.routeSlugChain[${i}] "${value}" is not a chunk`);
        return value;
      });
      return {
        fromSlug,
        toSlug,
        via: typeof entry.via === 'string' ? entry.via : '',
        roadNames: Array.isArray(entry.roadNames)
          ? entry.roadNames.filter((name): name is string => typeof name === 'string')
          : [],
        routeSlugChain,
        distanceM: numberOrZero(entry.distanceM),
        source: typeof entry.source === 'string' ? entry.source : '',
      };
    });

    return new WorldManifest({ meta, chunks, links }, mapsBaseUrl);
  }

  chunk(slug: string): WorldChunkDef | undefined {
    return this.bySlug.get(slug);
  }

  has(slug: string): boolean {
    return this.bySlug.has(slug);
  }

  requireChunk(slug: string): WorldChunkDef {
    const found = this.bySlug.get(slug);
    if (!found) throw new Error(`Unknown world chunk "${slug}"`);
    return found;
  }

  /**
   * Ownership priority order (highest first): sectors beat corridors; sectors
   * are ordered by slug; corridors by their earliest index in any travel chain
   * (chunks outside every chain last), then by slug.
   */
  ownershipOrder(): readonly WorldChunkDef[] {
    return this.order;
  }

  /**
   * Slug of the chunk that owns a world point: the highest-priority chunk whose
   * worldBounds contain it. Null when the point is outside every chunk.
   */
  ownerAt(x: number, z: number): string | null {
    for (const chunk of this.order) {
      const b = chunk.worldBounds;
      if (
        x >= b.minX - OWNERSHIP_EPSILON &&
        x <= b.maxX + OWNERSHIP_EPSILON &&
        z >= b.minZ - OWNERSHIP_EPSILON &&
        z <= b.maxZ + OWNERSHIP_EPSILON
      ) {
        return chunk.slug;
      }
    }
    return null;
  }

  isOwnedBy(slug: string, x: number, z: number): boolean {
    return this.ownerAt(x, z) === slug;
  }

  /** Direct manifest neighbours that exist in the manifest. */
  neighborSlugs(slug: string): readonly string[] {
    return this.neighborMap.get(slug) ?? [];
  }

  /** Prev/next chunks around `slug` across every travel chain that contains it. */
  chainNeighbors(slug: string): readonly string[] {
    return this.chainNeighborMap.get(slug) ?? [];
  }

  /** Travel chains that pass through `slug`. */
  chainsFor(slug: string): readonly WorldLinkDef[] {
    return this.links.filter((link) => link.routeSlugChain.includes(slug));
  }

  /** Nearest chunk by AABB distance; ties resolve by ownership order. */
  nearestChunk(x: number, z: number): string | null {
    let best: string | null = null;
    let bestDistance = Number.POSITIVE_INFINITY;
    for (const chunk of this.order) {
      const d = distanceToBounds(chunk.worldBounds, x, z);
      if (d < bestDistance) {
        bestDistance = d;
        best = chunk.slug;
      }
    }
    return best;
  }
}

export async function loadWorldManifest(mapsBaseUrl = './maps/'): Promise<WorldManifest> {
  const base = mapsBaseUrl.endsWith('/') ? mapsBaseUrl : `${mapsBaseUrl}/`;
  const url = `${base}world.json`;
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`World manifest request failed (${response.status} ${response.statusText}): ${url}`);
  }
  const raw: unknown = await response.json();
  return WorldManifest.fromData(raw, base);
}
