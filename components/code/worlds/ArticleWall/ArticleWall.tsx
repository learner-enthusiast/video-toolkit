// Spec: components/specs/ArticleWall.md. Captured pages (pipeline/web-capture.md) laid out as a wall: the camera
// flies between them (ZoomPanFrame's idea, many stills on one canvas), a marker sweeps the exact sentence, a quote
// pulls out, and each page carries its source and date. Page content is never altered or retyped, only marked.
import React from 'react';
import {Img, staticFile, useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, inter, accent2A, bgA, headline} from '../../theme';
import {ease, enter} from '../../anim';
import {Logo} from '../../glyphs';
import {SourceChip} from '../../SourceChip/SourceChip';
import {WorldStage, type WorldProps} from '../_base/WorldStage';
import {FRAMES_9x16_TEXT, union, type Box} from '../_base/framing';
import type {LogoRef} from '../_base/bits';
import {fillBox} from '../../layout/FillProbe';

/** [x, y, w, h] in the screenshot's own pixels (tools/worlds/capture_article.mjs writes them) */
export type PxRect = [number, number, number, number];

export type WallPage = {
  id: string;
  /** path under public/ */
  src: string;
  imgW: number;
  imgH: number;
  /** top-left corner and width on the wall, world px */
  x: number;
  y: number;
  w: number;
  /** show only this many screenshot px from the top */
  cropH?: number;
  /** a slight pinned-up tilt in degrees */
  tilt?: number;
  /** the outlet and the date as printed on the page */
  source: string;
  date: string;
  logo?: LogoRef;
  /** the page was captured in its dark colour scheme (sets the marker's blend) */
  dark?: boolean;
};

export type WallMark = {
  id: string;
  page: string;
  /** one rect per line of the sentence, swept in order */
  rects: PxRect[];
  at: number;
  dur?: number;
};

/** `text` must be the page's own words, verbatim */
export type WallQuote = {at: number; out: number; text: string; by: string};

export type ArticleData = {pages: WallPage[]; marks?: WallMark[]; quotes?: WallQuote[]};

const CHIP_ROOM = 96;

const scaleOf = (p: WallPage) => p.w / p.imgW;
export const pageBox = (p: WallPage): Box => ({x: p.x, y: p.y - CHIP_ROOM, w: p.w, h: (p.cropH ?? p.imgH) * scaleOf(p) + CHIP_ROOM});

/** boxes the camera can focus: each page by id, and each mark by id */
export const wallBoxes = (data: ArticleData): Record<string, Box> => {
  const boxes: Record<string, Box> = {};
  for (const p of data.pages) boxes[p.id] = pageBox(p);
  for (const m of data.marks ?? []) {
    const p = data.pages.find((x) => x.id === m.page);
    if (!p) throw new Error(`ArticleWall: mark "${m.id}" is on unknown page "${m.page}"`);
    const k = scaleOf(p);
    const mark = union(m.rects.map(([x, y, w, h]) => ({x: p.x + x * k, y: p.y + y * k, w: w * k, h: h * k})));
    boxes[m.id] = mark;
    // the mark's lines across the page's full width, so no other line of the page is cut at the sides
    boxes[`${m.id}:column`] = {x: p.x, y: mark.y, w: p.w, h: mark.h};
  }
  return boxes;
};

/** the highlighter: also used by EvidenceCard */
export const Marker: React.FC<{m: WallMark; k: number; f: number; dark?: boolean; keepText?: boolean; underline?: boolean; color?: string}> = ({m, k, f, dark, keepText, underline, color}) => {
  if (f < m.at) return null;
  const total = m.rects.reduce((s, r) => s + r[2], 0);
  const swept = ease(f, m.at, m.at + (m.dur ?? 10 + 9 * m.rects.length)) * total;
  let before = 0;
  return (
    <>
      {m.rects.map(([x, y, w, h], i) => {
        const shown = Math.max(0, Math.min(w, swept - before));
        before += w;
        if (shown <= 0) return null;
        // for text printed in the marker's own hue: a line under the words, so the letters keep their contrast
        if (underline) return <div key={i} style={{position: 'absolute', left: (x - 4) * k, top: (y + h - (color ? 3 : 6)) * k, width: (shown + 8) * k, height: 6 * k, background: color ?? C.text, borderRadius: 3}} />;
        // a marker, not a box over the words: it blends by the PAGE's colours (not the brand's), so the letters stay
        return <div key={i} style={{position: 'absolute', left: (x - 4) * k, top: y * k, width: (shown + 8) * k, height: h * k, background: accent2A(dark ? 0.45 : 0.4), mixBlendMode: dark ? (keepText ? 'lighten' : 'screen') : 'multiply', borderRadius: 4}} />;
      })}
    </>
  );
};

export type ArticleWallProps = WorldProps & {data: ArticleData; hud?: React.ReactNode};

const splitShots = (shots: ArticleWallProps['shots'], data: ArticleData) =>
  shots.map((s) => (!s.split && typeof s.focus === 'string' && (data.marks ?? []).some((m) => m.id === s.focus) ? {...s, split: {focus: `${s.focus}:column`, pad: 16}} : s));

export const ArticleWall: React.FC<ArticleWallProps> = ({data, hud, ...world}) => {
  const f = useCurrentFrame();
  const boxes = wallBoxes(data);
  return (
    <WorldStage {...world} shots={splitShots(world.shots, data)} frames={world.frames ?? FRAMES_9x16_TEXT} boxes={boxes} bounds={union(data.pages.map(pageBox))} fitDefaults={{pad: 40, maxZoom: 2}}
      hud={(view) => (
        <>
          {(data.quotes ?? []).map((q, i) => (f < q.at || f > q.out ? null : (
            <div key={`b${i}`} style={{position: 'absolute', left: view.view.x, top: view.view.y, width: view.view.w, height: view.view.h, background: bgA(0.96 * Math.min(ease(f, q.at, q.at + 10), ease(f, q.out - 8, q.out, 1, 0)))}} />
          )))}
          {(data.quotes ?? []).map((q, i) => {
            if (f < q.at || f > q.out) return null;
            return (
              <div key={i} style={{position: 'absolute', left: view.safe.x, width: view.safe.w, top: view.safe.y + view.safe.h / 2 - 170}}>
                <div style={{...enter(f, q.at, q.out, 40), background: C.surface, border: BORDER, borderLeft: `14px solid ${C.accent}`, borderRadius: R, boxShadow: SHADOW, padding: '30px 36px'}}>
                  <div style={{...headline, fontSize: 54, lineHeight: 1.2, color: C.text}}>“{q.text}”</div>
                  <div style={{marginTop: 16, fontFamily: inter, fontWeight: 800, fontSize: 28, color: C.textDim}}>{q.by}</div>
                </div>
              </div>
            );
          })}
          {hud}
        </>
      )}>
      {(view) => (
        <>
          {data.pages.map((p) => {
            const k = scaleOf(p);
            const h = (p.cropH ?? p.imgH) * k;
            const box = pageBox(p);
            // how close the camera's centre is to this page: far pages sit back
            const dist = Math.hypot(Math.max(box.x - view.cam.x, 0, view.cam.x - box.x - box.w), Math.max(box.y - view.cam.y, 0, view.cam.y - box.y - box.h));
            // pages only sit back in a close-up: in the overview every page is fully lit
            const close = Math.max(0, Math.min(1, (view.cam.zoom - 0.7) / 0.4));
            const away = Math.min(1, dist / 400) * close;
            return (
              <div key={p.id} style={{position: 'absolute', left: p.x, top: p.y, width: p.w, transform: `rotate(${p.tilt ?? 0}deg)`, opacity: 1 - 0.45 * away}}>
                <div style={{width: p.w, height: h, overflow: 'hidden', border: BORDER, borderRadius: R, boxShadow: SHADOW, background: C.surface, position: 'relative'}}>
                  <Img {...fillBox('capture', p.id, {file: p.src})} src={staticFile(p.src)} style={{width: p.w, height: p.imgH * k, display: 'block'}} />
                  {(data.marks ?? []).filter((m) => m.page === p.id).map((m) => <Marker key={m.id} m={m} k={k} f={f} dark={p.dark} />)}
                </div>
                <div style={{position: 'absolute', left: 0, top: -CHIP_ROOM + 12, display: 'flex', alignItems: 'center', gap: 14}}>
                  {p.logo && <Logo file={p.logo.file} w={p.logo.w} h={p.logo.h} />}
                  <SourceChip at={-100} size={30}>{p.source} · {p.date}</SourceChip>
                </div>
              </div>
            );
          })}
        </>
      )}
    </WorldStage>
  );
};
