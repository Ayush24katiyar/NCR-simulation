import { CreateGround } from '@babylonjs/core/Meshes/Builders/groundBuilder';
import type { Mesh } from '@babylonjs/core/Meshes/mesh';
import type { Scene } from '@babylonjs/core/scene';
import type { ChunkRecord, ChunkStore } from './ChunkStore';
import type { Environment } from './Environment';
import { GROUND_SIZE_M, GROUND_Y } from './SharedMaterials';
import type { SharedMaterials } from './SharedMaterials';
import { boundsContain, distanceToBounds } from './WorldManifest';
import type { WorldManifest } from './WorldManifest';

/**
 * Decides which chunks to preload, activate, sleep and evict. Runs its
 * pre-movement tick at ~4 Hz (plus immediately when the player crosses into a
 * different chunk); sleep/evict happen in a post-render tick so deactivation
 * never lands in the activation frame.
 */

export const DIRECTOR_INTERVAL_MS = 250;
/** Chunks with AABB distance <= this become Active (meshes enabled). */
export const ENABLE_RADIUS_M = 900;
/** Active chunks sleep once farther than this (hysteresis over ENABLE_RADIUS_M). */
export const SLEEP_RADIUS_M = 950;
/** Built chunks farther than this are evicted unless current/next. */
export const EVICT_RADIUS_M = 2500;
/** Maximum number of resident (built) chunks kept in memory. */
export const RESIDENT_CAP = 12;
/** Only active chunks within this distance cast shadows. */
export const SHADOW_RADIUS_M = 120;
export const SHADOW_RELEASE_RADIUS_M = 140;
/** Border neighbours preload inside this AABB distance. */
export const NEIGHBOR_PRELOAD_M = 450;
/** Minimum look-ahead preload distance for the travel chain. */
export const MIN_AHEAD_PRELOAD_M = 200;
export const AHEAD_SECONDS = 8;
export const FRONTIER_MARGIN_M = 0.5;
export const MARKER_RADIUS_M = 0.45;
export const GROUND_SNAP_M = 200;

export interface StreamingDirectorOptions {
  scene: Scene;
  manifest: WorldManifest;
  store: ChunkStore;
  materials: SharedMaterials;
  environment: Environment;
}

function round(value: number, decimals = 2): number {
  if (!Number.isFinite(value)) return 0;
  const factor = 10 ** decimals;
  return Math.round(value * factor) / factor;
}

export class StreamingDirector {
  readonly ground: Mesh;

  private readonly scene: Scene;
  private readonly manifest: WorldManifest;
  private readonly store: ChunkStore;
  private readonly environment: Environment;

  currentSlug: string | null = null;

  private lastTickAt = Number.NEGATIVE_INFINITY;
  private lastPostTickAt = Number.NEGATIVE_INFINITY;
  private initialPrefetchDone = false;
  private readonly shadowMembers = new Set<string>();
  private glowSlug: string | null = null;
  private glowMeshes: Mesh[] = [];

  constructor(options: StreamingDirectorOptions) {
    this.scene = options.scene;
    this.manifest = options.manifest;
    this.store = options.store;
    this.environment = options.environment;

    // Single persistent ground plane; it follows the player snapped to 200 m.
    this.ground = CreateGround(
      'world-ground',
      { width: GROUND_SIZE_M, height: GROUND_SIZE_M, subdivisions: 1 },
      this.scene,
    );
    this.ground.material = options.materials.ground;
    this.ground.position.y = GROUND_Y;
    this.ground.receiveShadows = true;
    this.ground.isPickable = false;
  }

  /** Activate the startup chunk and bind glow/shadow membership to it. */
  start(slug: string, x: number, z: number): void {
    this.currentSlug = slug;
    this.lastTickAt = Number.NEGATIVE_INFINITY;
    this.lastPostTickAt = Number.NEGATIVE_INFINITY;
    this.activateRecord(this.store.record(slug));
    this.applyGlow();
    this.updateShadowMembers(x, z);
    this.followGround(x, z);
  }

  /**
   * Pre-movement tick. Activates Ready chunks inside the enable radius and
   * requests preloads by priority. Returns true when a chunk was activated
   * this frame (the caller should then skip the background build pump).
   */
  update(now: number, x: number, z: number, speed: number): boolean {
    const owner = this.manifest.ownerAt(x, z) ?? this.manifest.nearestChunk(x, z);
    if (!owner) return false;
    const crossed = owner !== this.currentSlug;
    if (!crossed && now - this.lastTickAt < DIRECTOR_INTERVAL_MS) return false;
    this.lastTickAt = now;
    const tickStartedAt = performance.now();
    this.currentSlug = owner;

    // 1. Activate current or any Ready/Sleeping chunk inside the enable radius.
    let activated = false;
    for (const rec of this.store.builtRecords()) {
      if (rec.state !== 'Ready' && rec.state !== 'Sleeping') continue;
      if (distanceToBounds(rec.def.worldBounds, x, z) <= ENABLE_RADIUS_M) {
        if (this.activateRecord(rec)) activated = true;
      }
    }
    if (crossed || activated) this.applyGlow();
    if (activated) {
      const current = this.store.record(owner);
      if (current.state === 'Active') {
        current.activateMs = round(performance.now() - tickStartedAt);
      }
    }

    // 2. Preloads: current -> chain prev/next -> manifest neighbours -> others.
    const ahead = Math.max(MIN_AHEAD_PRELOAD_M, speed * AHEAD_SECONDS);
    this.store.request(owner, 0);
    const chain = this.manifest.chainNeighbors(owner);
    for (const slug of chain) {
      const def = this.manifest.requireChunk(slug);
      const distance = distanceToBounds(def.worldBounds, x, z);
      // First tick after startup prefetches the chain successors regardless of distance.
      if (!this.initialPrefetchDone || distance < ahead) this.store.request(slug, 1);
    }
    this.initialPrefetchDone = true;
    const chainSet = new Set(chain);
    const neighbors = this.manifest.neighborSlugs(owner);
    const neighborSet = new Set(neighbors);
    for (const slug of neighbors) {
      if (slug === owner || chainSet.has(slug)) continue;
      const def = this.manifest.requireChunk(slug);
      if (distanceToBounds(def.worldBounds, x, z) < NEIGHBOR_PRELOAD_M) this.store.request(slug, 2);
    }
    for (const def of this.manifest.chunks) {
      const slug = def.slug;
      if (slug === owner || chainSet.has(slug) || neighborSet.has(slug)) continue;
      if (distanceToBounds(def.worldBounds, x, z) < NEIGHBOR_PRELOAD_M) this.store.request(slug, 3);
    }

    this.updateShadowMembers(x, z);
    return activated;
  }

  /**
   * Post-render tick (~4 Hz): sleep active chunks outside the hysteresis radius,
   * then evict chunks beyond 2.5 km or above the resident cap. The ground
   * follows the player every frame regardless of the tick interval.
   */
  postRender(now: number, x: number, z: number): void {
    this.followGround(x, z);
    if (now - this.lastPostTickAt < DIRECTOR_INTERVAL_MS) return;
    this.lastPostTickAt = now;

    for (const rec of this.store.builtRecords()) {
      if (rec.state !== 'Active') continue;
      if (rec.def.slug === this.currentSlug) continue;
      if (distanceToBounds(rec.def.worldBounds, x, z) > SLEEP_RADIUS_M) {
        this.store.deactivate(rec.def.slug);
      }
    }

    const protectedSlugs = new Set<string>();
    if (this.currentSlug) {
      protectedSlugs.add(this.currentSlug);
      for (const slug of this.manifest.chainNeighbors(this.currentSlug)) protectedSlugs.add(slug);
    }

    const built = this.store.builtRecords();
    const evictable = built
      .filter((rec) => !protectedSlugs.has(rec.def.slug))
      .map((rec) => ({ rec, distance: distanceToBounds(rec.def.worldBounds, x, z) }))
      .sort((a, b) => b.distance - a.distance);

    for (const { rec, distance } of evictable) {
      if (distance > EVICT_RADIUS_M) this.evictRecord(rec);
    }

    while (this.store.builtRecords().length > RESIDENT_CAP) {
      const victim = evictable.find(
        (entry) => entry.rec.fragment !== null && !protectedSlugs.has(entry.rec.def.slug),
      );
      if (!victim) break;
      this.evictRecord(victim.rec);
    }

    this.updateShadowMembers(x, z);
  }

  /**
   * Frontier check for the debug marker: the point must sit inside at least one
   * built chunk's worldBounds (small epsilon) and outside every owned building
   * collider grown by the marker radius.
   */
  canStandAt(x: number, z: number): boolean {
    const built = this.store.builtRecords();
    let inside = false;
    for (const rec of built) {
      if (rec.fragment && boundsContain(rec.def.worldBounds, x, z, FRONTIER_MARGIN_M)) {
        inside = true;
        break;
      }
    }
    if (!inside) return false;

    for (const rec of built) {
      const fragment = rec.fragment;
      if (!fragment || fragment.colliders.length === 0) continue;
      const b = rec.def.worldBounds;
      // Owned colliders have their centre inside worldBounds; skip far chunks.
      if (x < b.minX - 400 || x > b.maxX + 400 || z < b.minZ - 400 || z > b.maxZ + 400) continue;
      for (const collider of fragment.colliders) {
        if (
          x >= collider[0] - MARKER_RADIUS_M &&
          x <= collider[2] + MARKER_RADIUS_M &&
          z >= collider[1] - MARKER_RADIUS_M &&
          z <= collider[3] + MARKER_RADIUS_M
        ) {
          return false;
        }
      }
    }
    return true;
  }

  get shadowChunks(): string[] {
    return [...this.shadowMembers];
  }

  get glowChunk(): string | null {
    return this.glowSlug;
  }

  dispose(): void {
    this.clearGlow();
    this.ground.dispose();
  }

  private activateRecord(rec: ChunkRecord): boolean {
    if (rec.state !== 'Ready' && rec.state !== 'Sleeping') return false;
    const fragment = this.store.activate(rec.def.slug);
    return fragment !== null;
  }

  private evictRecord(rec: ChunkRecord): void {
    const slug = rec.def.slug;
    const fragment = rec.fragment;
    if (!fragment) return;
    if (this.shadowMembers.has(slug)) {
      fragment.removeShadowCasters(this.environment.shadowGenerator);
      this.shadowMembers.delete(slug);
    }
    if (this.glowSlug === slug) this.clearGlow();
    this.store.evict(slug);
  }

  /** GlowLayer only includes the current chunk's facade meshes. */
  private applyGlow(): void {
    this.clearGlow();
    const slug = this.currentSlug;
    if (!slug) return;
    const rec = this.store.record(slug);
    if (rec.state !== 'Active' || !rec.fragment) return;
    for (const mesh of rec.fragment.wallMeshes) {
      this.environment.glow.addIncludedOnlyMesh(mesh);
      this.glowMeshes.push(mesh);
    }
    this.glowSlug = slug;
  }

  private clearGlow(): void {
    const glow = this.environment.glow;
    for (const mesh of this.glowMeshes) glow.removeIncludedOnlyMesh(mesh);
    this.glowMeshes = [];
    this.glowSlug = null;
  }

  private updateShadowMembers(x: number, z: number): void {
    const generator = this.environment.shadowGenerator;
    for (const rec of this.store.builtRecords()) {
      const slug = rec.def.slug;
      const distance = distanceToBounds(rec.def.worldBounds, x, z);
      const member = this.shadowMembers.has(slug);
      if (member && (rec.state !== 'Active' || !rec.fragment || distance > SHADOW_RELEASE_RADIUS_M)) {
        rec.fragment?.removeShadowCasters(generator);
        this.shadowMembers.delete(slug);
      } else if (!member && rec.state === 'Active' && rec.fragment && distance <= SHADOW_RADIUS_M) {
        rec.fragment.addShadowCasters(generator);
        this.shadowMembers.add(slug);
      }
    }
  }

  private followGround(x: number, z: number): void {
    const gx = Math.round(x / GROUND_SNAP_M) * GROUND_SNAP_M;
    const gz = Math.round(z / GROUND_SNAP_M) * GROUND_SNAP_M;
    if (gx !== this.ground.position.x || gz !== this.ground.position.z) {
      this.ground.position.x = gx;
      this.ground.position.z = gz;
    }
  }
}
