import type { ShadowGenerator } from '@babylonjs/core/Lights/Shadows/shadowGenerator';
import type { Scene } from '@babylonjs/core/scene';
import { createTraffic, routeLength, sampleRoute, stepTraffic } from '@ncr/sim';
import type { RouteSample, TrafficCar, TrafficRoute } from '@ncr/sim';
import type { MapData } from '@ncr/shared';
import {
  Hatchback,
  createTrafficMaterials,
  setTrafficLightLevel,
} from './Hatchback';
import type { TrafficMaterials } from './Hatchback';

/** Three pooled cars on each of the map's five ambient routes (15 total). */
export const CARS_PER_ROUTE = 3;
const MAX_FRAME_SECONDS = 0.1;

/**
 * Kinematic ambient traffic: @ncr/sim moves the cars along route loops and this
 * class maps each car's sample onto a pooled low-poly hatchback.
 */
export class TrafficSystem {
  private cars: TrafficCar[];
  private readonly routes: TrafficRoute[];
  private readonly visuals: Hatchback[] = [];
  private readonly materials: TrafficMaterials;
  private readonly samples: RouteSample[] = [];

  constructor(scene: Scene, map: MapData) {
    this.routes = map.routes.map((route) => ({ points: route.points }));
    this.materials = createTrafficMaterials(scene);

    const lengths = this.routes.map((route) => routeLength(route));
    const speeds = map.routes.map((route) => route.speed);
    const baseSpeed =
      speeds.length > 0 ? speeds.reduce((sum, speed) => sum + speed, 0) / speeds.length : 7.5;

    this.cars = createTraffic(this.routes.length, CARS_PER_ROUTE, lengths, baseSpeed);
    for (const car of this.cars) {
      const visual = new Hatchback(scene, this.materials, car.id);
      this.visuals.push(visual);
      this.samples.push({ x: 0, z: 0, heading: 0 });
    }
    this.applySamples();
  }

  get count(): number {
    return this.cars.length;
  }

  /** Latest world positions/headings, refreshed every update(). */
  get positions(): readonly RouteSample[] {
    return this.samples;
  }

  update(dtSeconds: number): void {
    const dt = Math.min(Math.max(Number.isFinite(dtSeconds) ? dtSeconds : 0, 0), MAX_FRAME_SECONDS);
    this.cars = stepTraffic(this.cars, this.routes, dt);
    this.applySamples();
  }

  setLightLevel(level: number): void {
    setTrafficLightLevel(this.materials, level);
  }

  addShadowCasters(generator: ShadowGenerator): void {
    for (const visual of this.visuals) {
      for (const caster of visual.casters) generator.addShadowCaster(caster, false);
    }
  }

  dispose(): void {
    for (const visual of this.visuals) visual.root.dispose(false, true);
  }

  private applySamples(): void {
    for (let i = 0; i < this.cars.length; i++) {
      const car = this.cars[i]!;
      const visual = this.visuals[i]!;
      const sample = sampleRoute(this.routes, car);
      const slot = this.samples[i]!;
      slot.x = sample.x;
      slot.z = sample.z;
      slot.heading = sample.heading;
      visual.setTransform(sample.x, sample.z, sample.heading);
    }
  }
}
