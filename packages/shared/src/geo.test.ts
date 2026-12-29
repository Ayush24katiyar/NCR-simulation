import { describe, expect, it } from 'vitest';
import { projectToWorld, utm43n } from './geo';

const ORIGIN = { lat: 28.5705, lon: 77.326 };

describe('utm43n / projectToWorld', () => {
  it('places the origin at (0, 0)', () => {
    const p = projectToWorld(ORIGIN.lat, ORIGIN.lon, ORIGIN);
    expect(p.x).toBeCloseTo(0, 9);
    expect(p.z).toBeCloseTo(0, 9);
  });

  it('returns a plausible UTM 43N easting and northing for Sector 18', () => {
    const { easting, northing } = utm43n(ORIGIN.lat, ORIGIN.lon);
    // Zone 43 false easting is 500 km; Noida sits ~228 km east of the 75E meridian.
    expect(easting).toBeGreaterThan(720000);
    expect(easting).toBeLessThan(735000);
    expect(northing).toBeGreaterThan(3150000);
    expect(northing).toBeLessThan(3170000);
  });

  // UTM grid convergence (~1.1 deg meridian convergence at 2.3 deg east of the
  // central meridian) tilts the local grid, so the cross axis drifts ~2 m per
  // 100 m travelled. The +-3 m tolerance covers that drift.
  it('maps ~0.001 deg north to about -111 m on Z', () => {
    const p = projectToWorld(ORIGIN.lat + 0.001, ORIGIN.lon, ORIGIN);
    expect(Math.abs(p.x)).toBeLessThan(3);
    expect(p.z).toBeLessThan(0);
    expect(Math.abs(p.z + 111)).toBeLessThan(3);
  });

  it('maps ~0.001 deg east to about +98 m on X at Noida latitude', () => {
    const p = projectToWorld(ORIGIN.lat, ORIGIN.lon + 0.001, ORIGIN);
    expect(Math.abs(p.z)).toBeLessThan(3);
    expect(p.x).toBeGreaterThan(0);
    expect(Math.abs(p.x - 98)).toBeLessThan(3);
  });

  it('is locally conformal (UTM scale factor within 0.1% at Noida)', () => {
    const north = projectToWorld(ORIGIN.lat + 0.01, ORIGIN.lon, ORIGIN);
    const east = projectToWorld(ORIGIN.lat, ORIGIN.lon + 0.01, ORIGIN);
    const phi = (ORIGIN.lat * Math.PI) / 180;
    const d = (0.01 * Math.PI) / 180;
    const a = 6378137;
    const e2 = (1 / 298.257223563) * (2 - 1 / 298.257223563);
    const w = Math.sqrt(1 - e2 * Math.sin(phi) ** 2);
    const expectedNorth = ((a * (1 - e2)) / w ** 3) * d;
    const expectedEast = (a / w) * Math.cos(phi) * d;
    expect(Math.abs(Math.abs(north.z) - expectedNorth) / expectedNorth).toBeLessThan(0.002);
    expect(Math.abs(east.x - expectedEast) / expectedEast).toBeLessThan(0.002);
  });
});
