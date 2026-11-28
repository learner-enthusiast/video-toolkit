// A real map as a persistent world: one MapLibre map, moved with jumpTo from our camera() keys on every frame, with
// GeoJSON overlays styled from theme.ts. Deterministic: no map animation, and a frame is only captured once the map
// is idle. A tile or style failure cancels the render. Render with --gl=angle. Spec: components/specs/MapWorld.md.
// Needs maplibre-gl (tools/scaffold_remotion.py --maps).
import React, {useLayoutEffect, useRef, useState} from 'react';
import {useCurrentFrame, useDelayRender} from 'remotion';
import maplibregl from 'maplibre-gl';
import type {GeoJSONSource, LayerSpecification, Map as MapLibreMap} from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import {camera, type Cam, type CamKey} from '../anim';
import {C, R, inter, surfaceA} from '../theme';
import {mapStyle, OPENFREEMAP_TILEJSON} from './mapStyle';
import {project} from './mercator';

export {project, pxPerMetre} from './mercator';

/** one overlay: a GeoJSON source with one layer. Order in the array is the draw order. */
export type MapLayer = {
  id: string;
  type: 'fill' | 'line' | 'circle';
  data: GeoJSON.Feature | GeoJSON.FeatureCollection;
  /** MapLibre paint properties; colours from theme.ts. Recompute per frame to animate. */
  paint: Record<string, unknown>;
  layout?: Record<string, unknown>;
};

export type MapWorldProps = {
  w: number;
  h: number;
  /** x = longitude, y = latitude, zoom = map zoom level, rotate = clockwise degrees */
  cameraKeys: CamKey[];
  /** overlays for THIS frame (compute them from useCurrentFrame() in the parent) */
  layers?: MapLayer[];
  /** HTML over the map (pins, labels in brand fonts): place things with `at([lng, lat])` */
  overlay?: (at: (lngLat: [number, number]) => {x: number; y: number}, cam: Cam) => React.ReactNode;
  /** TileJSON of an OpenMapTiles-schema vector source */
  tilesUrl?: string;
  /** corner for the required attribution; pick one clear of the captions */
  attributionCorner?: 'top-left' | 'top-right' | 'bottom-left' | 'bottom-right';
  /** false only when a window clips the map and the parent draws ATTRIBUTION inside the visible part */
  attribution?: boolean;
  style?: React.CSSProperties;
};

// OpenFreeMap requires "© OpenMapTiles · Data from OpenStreetMap" on video
// Remotion injects REMOTION_* variables into the page's process.env (declared here: no @types/node needed).
declare const process: {env: Record<string, string | undefined>};

export const ATTRIBUTION = '© OpenStreetMap contributors · © OpenMapTiles';

const FRAME_TIMEOUT = 90000;
// a tile that stalls once gets two more tries on a fresh page; a source that stays down still fails the render
const RETRIES = 2;

export const MapWorld: React.FC<MapWorldProps> = ({w, h, cameraKeys, layers = [], overlay, tilesUrl = OPENFREEMAP_TILEJSON, attributionCorner = 'top-right', attribution = true, style}) => {
  const frame = useCurrentFrame();
  const cam = camera(frame, cameraKeys, 'level');
  const box = useRef<HTMLDivElement>(null);
  const {delayRender, continueRender, cancelRender} = useDelayRender();
  const [loading] = useState(() => delayRender('MapWorld: loading the map', {timeoutInMilliseconds: FRAME_TIMEOUT, retries: RETRIES}));
  const [map, setMap] = useState<MapLibreMap | null>(null);
  /** what the map currently shows, per overlay id, so only changes are sent */
  const sent = useRef(new Map<string, {data: string; paint: Record<string, string>}>());

  useLayoutEffect(() => {
    if (!box.current) return;
    const fail = (why: string) => cancelRender(new Error(`MapWorld: ${why}. Refusing to render a blank or partial map.`));
    const m = new maplibregl.Map({
      container: box.current,
      style: mapStyle(tilesUrl),
      center: [cam.x, cam.y],
      zoom: cam.zoom,
      bearing: -cam.rotate,
      pitch: 0,
      interactive: false,
      attributionControl: false,
      fadeDuration: 0,
      maxTileCacheSize: 512,
      canvasContextAttributes: {preserveDrawingBuffer: true, antialias: true},
    });
    m.on('error', (e) => fail(e.error?.message ?? 'tile or style error'));
    // never draw on the wrong card without saying so (tools/jobs/gl_env.sh sets the required name)
    const want = String(process.env.REMOTION_REQUIRE_GL ?? '');
    if (want) {
      const gl = m.getCanvas().getContext('webgl2');
      const info = gl?.getExtension('WEBGL_debug_renderer_info');
      const renderer = String(gl && info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : 'unknown');
      if (!renderer.toLowerCase().includes(want.toLowerCase())) fail(`the map would be drawn on "${renderer}", not on ${want}`);
    }
    m.on('load', () => {
      m.once('idle', () => {
        if (m.queryRenderedFeatures().length === 0) {
          fail('the basemap drew no features');
          return;
        }
        setMap(m);
        continueRender(loading);
      });
      m.triggerRepaint();
    });
    // no m.remove(): Remotion tears the page down itself (remotion-maps guide)
  }, []);

  const key = JSON.stringify([cam, layers]);
  useLayoutEffect(() => {
    if (!map) return;
    const handle = delayRender(`MapWorld: drawing frame ${frame}`, {timeoutInMilliseconds: FRAME_TIMEOUT, retries: RETRIES});
    const ids = new Set(layers.map((l) => l.id));
    for (const id of sent.current.keys()) if (!ids.has(id)) map.setLayoutProperty(id, 'visibility', 'none');
    for (const l of layers) {
      const data = JSON.stringify(l.data);
      const paint = Object.fromEntries(Object.entries(l.paint).map(([k, v]) => [k, JSON.stringify(v)]));
      const old = sent.current.get(l.id);
      if (!old) {
        map.addSource(l.id, {type: 'geojson', data: l.data, tolerance: 0});
        map.addLayer({id: l.id, type: l.type, source: l.id, paint: l.paint, layout: l.layout ?? {}} as LayerSpecification);
      } else {
        map.setLayoutProperty(l.id, 'visibility', 'visible');
        if (old.data !== data) (map.getSource(l.id) as GeoJSONSource).setData(l.data);
        for (const [k, v] of Object.entries(l.paint)) if (old.paint[k] !== paint[k]) map.setPaintProperty(l.id, k, v);
      }
      sent.current.set(l.id, {data, paint});
    }
    map.jumpTo({center: [cam.x, cam.y], zoom: cam.zoom, bearing: -cam.rotate, pitch: 0});
    const settle = () => {
      // idle can fire before a GeoJSON worker or a new tile has answered: wait until both really have
      if (map.loaded() && map.areTilesLoaded()) continueRender(handle);
      else {
        map.once('idle', settle);
        map.triggerRepaint();
      }
    };
    map.once('idle', settle);
    map.triggerRepaint(); // forces an idle even when nothing changed
    return () => {
      map.off('idle', settle);
      continueRender(handle);
    };
  }, [map, frame, key]);

  const [v, hz] = attributionCorner.split('-') as ['top' | 'bottom', 'left' | 'right'];
  return (
    <div style={{width: w, height: h, position: 'relative', overflow: 'hidden', background: C.bg, ...style}}>
      <div ref={box} style={{position: 'absolute', left: 0, top: 0, width: w, height: h}} />
      {overlay ? <div style={{position: 'absolute', inset: 0}}>{overlay((p) => project(cam, w, h, p), cam)}</div> : null}
      {attribution ? (
        <div style={{position: 'absolute', [v]: 10, [hz]: 10, fontFamily: inter, fontSize: 19, color: C.text, background: surfaceA(0.82), borderRadius: R / 2, padding: '3px 9px'}}>
          {ATTRIBUTION}
        </div>
      ) : null}
    </div>
  );
};
