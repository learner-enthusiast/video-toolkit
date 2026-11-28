// MapWorld's basemap, built in code from theme tokens over OpenFreeMap's vector tiles (OpenMapTiles schema).
// No label, sprite, glyph or boundary layers: nothing fades in, nothing else is fetched, and no disputed border is drawn.
// Spec: components/specs/MapWorld.md.
import type {StyleSpecification} from 'maplibre-gl';
import {C} from '../theme';

export const OPENFREEMAP_TILEJSON = 'https://tiles.openfreemap.org/planet';

const MAJOR = ['motorway', 'trunk', 'primary', 'secondary'];
const MINOR = ['tertiary', 'minor', 'service'];

/** zoom-interpolated line width: [zoom, px] pairs */
const widths = (...stops: [number, number][]) => ['interpolate', ['exponential', 1.5], ['zoom'], ...stops.flat()];

export const mapStyle = (tilesUrl: string = OPENFREEMAP_TILEJSON): StyleSpecification => {
  // detail eases in with zoom: OpenMapTiles adds minor roads and buildings at whole zoom levels, which pops in a push
  const fadeIn = (from: number, to: number) => ['interpolate', ['linear'], ['zoom'], from, 0, to, 1];
  const road = (id: string, classes: string[], color: string, w: [number, number][], minzoom = 0, opacity?: unknown[]) => ({
    id,
    type: 'line' as const,
    source: 'base',
    'source-layer': 'transportation',
    minzoom,
    filter: ['in', ['get', 'class'], ['literal', classes]],
    layout: {'line-cap': 'round' as const, 'line-join': 'round' as const},
    paint: {'line-color': color, 'line-width': widths(...w), ...(opacity ? {'line-opacity': opacity} : {})},
  });
  return {
    version: 8,
    // every paint change is instant: the render decides each frame itself
    transition: {duration: 0, delay: 0},
    sources: {base: {type: 'vector', url: tilesUrl}},
    layers: [
      {id: 'background', type: 'background', paint: {'background-color': C.bg}},
      {id: 'park', type: 'fill', source: 'base', 'source-layer': 'park', paint: {'fill-color': C.fill}},
      {id: 'water', type: 'fill', source: 'base', 'source-layer': 'water', paint: {'fill-color': C.fade}},
      {id: 'waterway', type: 'line', source: 'base', 'source-layer': 'waterway', paint: {'line-color': C.fade, 'line-width': widths([10, 1], [16, 4])}},
      {id: 'building', type: 'fill', source: 'base', 'source-layer': 'building', minzoom: 13, paint: {'fill-color': C.tint, 'fill-opacity': fadeIn(13.1, 13.8)}},
      road('road-minor', MINOR, C.track, [[11, 0.4], [14, 1.6], [17, 9]], 11, fadeIn(11.9, 12.7)),
      road('road-major-casing', MAJOR, C.fade, [[8, 1.2], [12, 3.4], [14, 6.5], [17, 22]]),
      road('road-major', MAJOR, C.surface, [[8, 0.6], [12, 2], [14, 4.2], [17, 18]]),
      road('rail', ['rail'], C.textDim, [[10, 0.5], [16, 2]], 11),
    ] as StyleSpecification['layers'],
  };
};
