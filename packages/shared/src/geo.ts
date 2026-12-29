/**
 * WGS84 -> UTM zone 43N (EPSG:32643) forward projection (Snyder / USGS formulas).
 * The map pipeline (tools/map-pipeline/build-sector18.mjs) duplicates these
 * formulas in plain JS; keep the two in sync.
 */

export interface LatLon {
  lat: number;
  lon: number;
}

export interface UtmCoordinate {
  easting: number;
  northing: number;
}

export interface WorldPoint {
  x: number;
  z: number;
}

const WGS84_A = 6378137.0;
const WGS84_F = 1 / 298.257223563;
const UTM_K0 = 0.9996;
const UTM_FALSE_EASTING = 500000;
/** Zone 43 spans 72E-78E, so the central meridian is 75E. */
const ZONE43_CENTRAL_MERIDIAN_DEG = 75;

const E2 = WGS84_F * (2 - WGS84_F);
const EP2 = E2 / (1 - E2);
const DEG_TO_RAD = Math.PI / 180;

function meridionalArc(phi: number): number {
  const e4 = E2 * E2;
  const e6 = e4 * E2;
  return (
    WGS84_A *
    ((1 - E2 / 4 - (3 * e4) / 64 - (5 * e6) / 256) * phi -
      ((3 * E2) / 8 + (3 * e4) / 32 + (45 * e6) / 1024) * Math.sin(2 * phi) +
      ((15 * e4) / 256 + (45 * e6) / 1024) * Math.sin(4 * phi) -
      ((35 * e6) / 3072) * Math.sin(6 * phi))
  );
}

/** Project a WGS84 coordinate to UTM zone 43N (easting/northing in metres). */
export function utm43n(lat: number, lon: number): UtmCoordinate {
  const phi = lat * DEG_TO_RAD;
  const lambda = lon * DEG_TO_RAD;
  const lambda0 = ZONE43_CENTRAL_MERIDIAN_DEG * DEG_TO_RAD;

  const sinPhi = Math.sin(phi);
  const cosPhi = Math.cos(phi);
  const tanPhi = Math.tan(phi);

  const n = WGS84_A / Math.sqrt(1 - E2 * sinPhi * sinPhi);
  const t = tanPhi * tanPhi;
  const c = EP2 * cosPhi * cosPhi;
  const a = cosPhi * (lambda - lambda0);
  const a2 = a * a;
  const a3 = a2 * a;
  const a4 = a2 * a2;
  const a5 = a4 * a;
  const a6 = a4 * a2;
  const m = meridionalArc(phi);

  const easting =
    UTM_FALSE_EASTING +
    UTM_K0 *
      n *
      (a +
        ((1 - t + c) * a3) / 6 +
        ((5 - 18 * t + t * t + 72 * c - 58 * EP2) * a5) / 120);

  const northing =
    UTM_K0 *
    (m +
      n *
        tanPhi *
        (a2 / 2 +
          ((5 - t + 9 * c + 4 * c * c) * a4) / 24 +
          ((61 - 58 * t + t * t + 600 * c - 330 * EP2) * a6) / 720));

  return { easting, northing };
}

/**
 * Project a WGS84 coordinate into local world space relative to `origin`.
 * World axes: +X = east, -Z = north, +Y = up (so x = easting - originE,
 * z = -(northing - originN)).
 */
export function projectToWorld(lat: number, lon: number, origin: LatLon): WorldPoint {
  const p = utm43n(lat, lon);
  const o = utm43n(origin.lat, origin.lon);
  return {
    x: p.easting - o.easting,
    z: -(p.northing - o.northing),
  };
}
