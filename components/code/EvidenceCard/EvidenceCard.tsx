// Spec: components/specs/EvidenceCard.md. The evidence flash: a captured page as a card inside the current world.
// Overview (headline to quote) -> zoom to the focus box -> marker sweep on the spoken words -> back. The page is
// never altered or retyped, only cropped and marked.
import React from 'react';
import {Img, staticFile, useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, bgA} from '../theme';
import {camera, ease, enter} from '../anim';
import {Logo} from '../glyphs';
import {SourceChip} from '../SourceChip/SourceChip';
import {fillBox} from '../layout/FillProbe';
import {Marker, type PxRect} from '../worlds/ArticleWall/ArticleWall';

export type EvidenceShot = {
  /** path under public/ */
  src: string;
  imgW: number;
  imgH: number;
  /** one rect per line of the quote, in the screenshot's own px (.boxes.json) */
  rects: PxRect[];
  /** the headline and date strip, when the capture saved it as its own file (manifest `head_file`) */
  head?: {src: string; imgH: number};
  /** captured in the page's dark colour scheme (sets the marker's blend) */
  dark?: boolean;
  /** dark capture whose light text must keep its own colour under the marker */
  keepText?: boolean;
  /** mark with a line under the words instead (text printed in the accent's own hue) */
  underline?: boolean;
  /** the underline's colour (default: the brand text colour, for dark captures) */
  underlineColor?: string;
};

export type EvidenceCardProps = {
  shot: EvidenceShot;
  /** outlet and date as printed on the page */
  source: string;
  date?: string;
  logo?: {file: string; w: number; h: number};
  at: number;
  out: number;
  /** the frames of the first and last spoken word of the quote */
  sweep: [number, number];
  /** the card on screen, px (the chip sits above it) */
  box: {x: number; y: number; w: number; h: number};
  /** how much the world behind steps back (0..1) */
  dim?: number;
  /** the most side margin the close-up may crop, image px (default 56): lower it when the page's text starts nearer its edge */
  sideMargin?: number;
  /** image px the close-up spans, centred on the quote, for a small label inside a wide chart (default: the text column) */
  focusW?: number;
  /** limit the dim scrim to this rect (e.g. the world card), so a docked head stays clear; default: the whole frame */
  scrimRect?: {x: number; y: number; w: number; h: number};
  /** cue or Creative-take id of the source chip (QA) */
  chipSrc?: string;
  /** image px the close-up starts at (a gap between two text lines), instead of centring the quote. The page then holds this
   *  framing the whole time (no overview), so size `box` to end in a gap too */
  closeTop?: number;
  /** frame the page starts to shrink into its own source chip (12 frames); the chip then stays put until `out`, with no exit */
  shrinkAt?: number;
  /** px of fade at the card's bottom edge, when the crop would end mid-line */
  fadeBottom?: number;
};

const ZOOM = 14;
const TEAR = 28;
/** page px kept under the quote in the overview */
const UNDER_QUOTE = 160;
const PAD = 20;
const MAX_MARGIN = 56;
/** screen px per image px: past this a 2x capture turns soft */
const MAX_SCALE = 2;
const CHIP_ROOM = 84;

export const EvidenceCard: React.FC<EvidenceCardProps> = ({shot, source, date, logo, at, out, sweep, box, dim = 0.55, sideMargin = MAX_MARGIN, focusW, scrimRect, chipSrc, fadeBottom, closeTop, shrinkAt}) => {
  const f = useCurrentFrame();
  if (f < at || f >= out) return null;
  const headH = shot.head ? shot.head.imgH + TEAR : 0;
  const rects: PxRect[] = shot.rects.map(([x, y, w, h]) => [x, y + headH, w, h]);
  const qx = Math.min(...rects.map((r) => r[0]));
  const qy = Math.min(...rects.map((r) => r[1]));
  const qw = Math.max(...rects.map((r) => r[0] + r[2])) - qx;
  const qh = Math.max(...rects.map((r) => r[1] + r[3])) - qy;
  const docH = headH + shot.imgH;
  const shown = Math.min(docH, qy + qh + UNDER_QUOTE);

  /** a framing at scale z that never shows past the page's edges (a narrow page is centred) */
  const frame = (z: number, x: number, y: number) => {
    const clamp = (v: number, view: number, size: number) => (size * z <= view ? size / 2 : Math.max(view / 2 / z, Math.min(size - view / 2 / z, v)));
    return {x: clamp(x, box.w, shot.imgW), y: clamp(y, box.h, docH), zoom: z};
  };
  const wideZ = Math.min(box.w / shot.imgW, box.h / shown);
  const wide = frame(wideZ, shot.imgW / 2, shown / 2);
  // the close-up keeps the page's whole text column, so no line is cut at the sides. The column's side margin is the
  // smaller gap beside the quote, at most a mobile page's usual margin
  const margin = Math.max(0, Math.min(qx, shot.imgW - qx - qw, sideMargin));
  const column = shot.imgW - margin * 2;
  const closeZ = Math.max(wideZ, Math.min((box.w - PAD) / (focusW ?? column), (box.h * 0.7) / qh, MAX_SCALE));
  const close = frame(closeZ, focusW ? qx + qw / 2 : shot.imgW / 2, closeTop === undefined ? qy + qh / 2 : closeTop + headH + box.h / 2 / closeZ);
  const zoomAt = Math.max(at, sweep[0] - ZOOM);
  const backAt = Math.max(sweep[1] + 4, out - 8 - ZOOM);
  const cam = closeTop !== undefined ? close : camera(f, [{at: 0, ...wide}, {at: zoomAt, ...close, dur: ZOOM}, {at: backAt, ...wide, dur: ZOOM}]);

  const leaving = shrinkAt === undefined ? ease(f, out - 8, out, 1, 0) : ease(f, shrinkAt, shrinkAt + 8, 1, 0);
  const shrunk = shrinkAt === undefined ? 0 : ease(f, shrinkAt, shrinkAt + 12);
  const page = (src: string, top: number, h: number) => <Img {...fillBox('capture', src, {file: src, pan: true})} src={staticFile(src)} style={{position: 'absolute', left: 0, top, width: shot.imgW, height: h}} />;
  return (
    <>
      <div style={{position: 'absolute', ...(scrimRect ? {left: scrimRect.x, top: scrimRect.y, width: scrimRect.w, height: scrimRect.h, borderRadius: R} : {inset: 0}), background: bgA(dim * Math.min(ease(f, at, at + 8), leaving))}} />
      <div style={{position: 'absolute', left: box.x, top: box.y - CHIP_ROOM, width: box.w, ...enter(f, at, shrinkAt === undefined ? out : 1e9, 40)}}>
        <div style={{...(shrinkAt === undefined ? {} : {position: 'relative', zIndex: 1}), height: CHIP_ROOM, display: 'flex', alignItems: 'center', gap: 14}}>
          {logo && <Logo file={logo.file} w={logo.w} h={logo.h} />}
          <SourceChip at={at + 2} size={30} src={chipSrc}>{date ? `${source} · ${date}` : source}</SourceChip>
        </div>
        {shrunk < 1 && <div style={{position: 'relative', width: box.w, height: box.h, overflow: 'hidden', border: BORDER, borderRadius: R, boxShadow: SHADOW, background: C.surface, boxSizing: 'border-box', ...(shrunk > 0 ? {transformOrigin: '0 0', transform: `translateY(${-CHIP_ROOM * 0.6 * shrunk}px) scale(${1 - 0.92 * shrunk})`, opacity: Math.min(1, (1 - shrunk) * 3)} : {})}}>
          <div style={{position: 'absolute', left: 0, top: 0, width: shot.imgW, height: docH, transformOrigin: '0 0', transform: `translate(${box.w / 2 - cam.x * cam.zoom}px, ${box.h / 2 - cam.y * cam.zoom}px) scale(${cam.zoom})`}}>
            {shot.head && page(shot.head.src, 0, shot.head.imgH)}
            {/* the torn edge: the page between the headline and the quote is left out, and says so */}
            {shot.head && <div style={{position: 'absolute', left: 0, top: shot.head.imgH + TEAR / 2 - 3, width: shot.imgW, borderTop: `6px dashed ${C.textDim}`}} />}
            {page(shot.src, headH, shot.imgH)}
            <Marker m={{id: 'quote', page: 'quote', rects, at: sweep[0], dur: Math.max(8, sweep[1] - sweep[0])}} k={1} f={f} dark={shot.dark} keepText={shot.keepText} underline={shot.underline} color={shot.underlineColor} />
          </div>
          {fadeBottom ? <div style={{position: 'absolute', left: 0, bottom: 0, width: '100%', height: fadeBottom, background: `linear-gradient(${bgA(0)}, ${bgA(1)})`}} /> : null}
        </div>}
      </div>
    </>
  );
};
