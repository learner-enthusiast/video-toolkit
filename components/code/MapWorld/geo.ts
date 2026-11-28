// Small GeoJSON helpers for MapWorld overlays. Pure functions; the caller passes turf / h3-js results in.
// Spec: components/specs/MapWorld.md.

export const collection = (features: GeoJSON.Feature[]): GeoJSON.FeatureCollection => ({type: 'FeatureCollection', features});

export const pointF = (c: [number, number], properties: Record<string, unknown> = {}): GeoJSON.Feature => ({
  type: 'Feature',
  properties,
  geometry: {type: 'Point', coordinates: c},
});

export const lineF = (c: [number, number][], properties: Record<string, unknown> = {}): GeoJSON.Feature => ({
  type: 'Feature',
  properties,
  geometry: {type: 'LineString', coordinates: c},
});

/** `ring` may be open or closed */
export const polygonF = (ring: [number, number][], properties: Record<string, unknown> = {}): GeoJSON.Feature => {
  const [a, b] = [ring[0], ring[ring.length - 1]];
  const closed = a[0] === b[0] && a[1] === b[1] ? ring : [...ring, a];
  return {type: 'Feature', properties, geometry: {type: 'Polygon', coordinates: [closed]}};
};
