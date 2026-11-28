// Web Mercator screen positions for MapWorld overlays, computed from the same camera the map gets (pitch is always 0),
// so a label never lags the tiles by a frame. Spec: components/specs/MapWorld.md.
import type {Cam} from '../anim';

const TILE = 512; // MapLibre: the world is 512 * 2^zoom px wide

const world = (lng: number, lat: number) => ({
  x: (lng + 180) / 360,
  y: (1 - Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360)) / Math.PI) / 2,
});

/** the screen position of [lng, lat] in a w×h MapWorld at camera `cam` (x = lng, y = lat, zoom = map zoom level) */
export const project = (cam: Cam, w: number, h: number, [lng, lat]: [number, number]) => {
  const size = TILE * 2 ** cam.zoom;
  const a = world(lng, lat);
  const c = world(cam.x, cam.y);
  const dx = (a.x - c.x) * size;
  const dy = (a.y - c.y) * size;
  const r = (cam.rotate * Math.PI) / 180;
  return {x: w / 2 + dx * Math.cos(r) - dy * Math.sin(r), y: h / 2 + dx * Math.sin(r) + dy * Math.cos(r)};
};

/** screen pixels per metre at the camera's latitude (for sizing a pin or a label gap) */
export const pxPerMetre = (cam: Cam) => (TILE * 2 ** cam.zoom) / (40075016.686 * Math.cos((cam.y * Math.PI) / 180));

/**
 * The camera centre that puts [lng, lat] at screen point (sx, sy) of a w×h MapWorld at `zoom` (rotate 0):
 * "the cell at y 760" becomes camera keys.
 */
export const centerFor = ([lng, lat]: [number, number], zoom: number, sx: number, sy: number, w: number, h: number): {x: number; y: number} => {
  const size = TILE * 2 ** zoom;
  const p = world(lng, lat);
  const cx = p.x - (sx - w / 2) / size;
  const cy = p.y - (sy - h / 2) / size;
  return {x: cx * 360 - 180, y: (Math.atan(Math.sinh(Math.PI * (1 - 2 * cy))) * 180) / Math.PI};
};
