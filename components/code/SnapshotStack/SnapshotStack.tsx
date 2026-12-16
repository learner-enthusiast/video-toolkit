// Spec: components/specs/SnapshotStack.md
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, mono, accent2A} from '../theme';
import {draw, ease, popIn, sp} from '../anim';
import {useBox} from '../layout/BoxProvider';
import {fillBox} from '../layout/FillProbe';
import {areas} from '../layout/box';

export type SnapshotStackProps = {
  /** 2 or 3 file cards */
  files: {name: string; lines?: string[]}[];
  at: number;
  /** the tray tips into perspective */
  tipAt: number;
  /** copies start stacking and the number starts running */
  stackAt: number;
  count: number;
  countDur?: number;
  copies?: number;
  /** the counter's words, before the number */
  label?: string;
  /** `countAt`: the frame the number starts to count (default `at`, when the chip pops). `beside`: on the counter's row, not under it */
  sizeChip?: {label?: string; from: string; to: string; at: number; countAt?: number; beside?: boolean; dim?: boolean; pulseAt?: number};
  panel?: {rows: {label: string; value: string; accent?: boolean}[]; at: number};
  out?: number;
};

const TILT = 26;
const FAR = 0.55; // screen scale of the last copy
const GLYPH = 0.6; // mono advance / font size
const LIP = 16; // the tray's front edge
const MIN_TEXT = 33; // the tip shrinks card text by about 13%: 33 reads as 28 or more on screen

/** "1.3 MB" -> [1.3, 1 decimal, " MB"] */
const parseSize = (s: string): [number, number, string] => {
  const m = s.match(/^([\d.]+)(.*)$/);
  if (!m) return [NaN, 0, s];
  return [Number(m[1]), m[1].split('.')[1]?.length ?? 0, m[2]];
};
const countSize = (from: string, to: string, p: number) => {
  const [a, da, ua] = parseSize(from);
  const [b, db, ub] = parseSize(to);
  if (p >= 1 || Number.isNaN(a) || Number.isNaN(b) || ua !== ub) return p >= 0.5 ? to : from;
  return `${(a + (b - a) * p).toFixed(Math.max(da, db))}${ub}`;
};

/** the largest type (up to `want`) at which `chars` fit in `width` */
const fitText = (text: string, width: number, want: number) => {
  const size = Math.min(Math.max(want, MIN_TEXT), Math.floor(width / (Math.max(1, text.length) * GLYPH)));
  if (size < MIN_TEXT) throw new Error(`SnapshotStack: "${text}" does not fit its card at ${MIN_TEXT}px; shorten it`);
  return size;
};

export const SnapshotStack: React.FC<SnapshotStackProps> = ({
  files, at, tipAt, stackAt, count, countDur = 90, copies = 28, label = 'commit #', sizeChip, panel, out = 1e9,
}) => {
  const f = useCurrentFrame();
  const box = useBox();
  if (f < at) return null;
  const o = ease(f, out - 8, out, 1, 0);
  if (o <= 0) return null;

  const {main, foot} = areas(box);
  const W = box.w;
  const tall = box.aspect === 'tall';
  // the counter block: under the caption band in FULL, along the bottom of the card otherwise
  const countFs = Math.round(box.fs(tall ? 52 : 48));
  const chipFs = Math.max(28, Math.round(box.fs(32)));
  const countH = countFs + 40;
  const chipH = sizeChip ? chipFs + 26 : 0;
  const beside = Boolean(sizeChip?.beside);
  const blockH = countH + (sizeChip && !beside ? 16 + chipH : 0);
  const blockTop = foot ? foot.y + Math.max(0, (foot.h - blockH) / 2) : box.h - blockH - 12;
  const top = box.aspect === 'tall' ? 16 : 30;
  const bottom = foot ? main.h - 20 : blockTop - 28;

  const TW = W * 0.9;
  const TH = Math.min(tall ? 420 : 320, (bottom - top) * 0.5);
  const F = TW * 2.2;
  const tipP = f < tipAt ? 0 : sp(f, tipAt, {damping: 18, stiffness: 90, mass: 0.9});
  const deg = Math.min(30, TILT * tipP);
  const th = (deg * Math.PI) / 180;
  /** tray-local point (origin at its centre) after the tip, matching CSS perspective(F) rotateX(th) */
  const tip = (x: number, y: number): [number, number] => {
    const k = F / (F - y * Math.sin(th));
    return [x * k, y * Math.cos(th) * k];
  };
  // where the tray ends up once tipped, and the vanishing height that puts the last copy at the top
  const thEnd = (TILT * Math.PI) / 180;
  const endK = (y: number) => F / (F - y * Math.sin(thEnd));
  const halfTop = (TH / 2) * Math.cos(thEnd) * endK(-TH / 2);
  const halfBottom = (TH / 2) * Math.cos(thEnd) * endK(TH / 2) + LIP;
  const endY = bottom - halfBottom;
  const startY = (top + bottom) / 2;
  const cy = startY + (endY - startY) * tipP;
  const cx = W / 2;
  const vy = (top - (endY - halfTop) * FAR) / (1 - FAR);

  // copies and the number run on one eased clock
  const run = ease(f, stackAt, stackAt + countDur);
  const shown = Math.min(copies, Math.max(0, Math.round(Math.min(copies, count - 1))));
  const number = count <= 1 ? count : 1 + Math.floor((count - 1) * run + 1e-6);

  // cards inside the tray
  const pad = 22, gap = 18;
  const cardW = (TW - pad * 2 - gap * (files.length - 1)) / files.length;
  const cardH = TH - pad * 2;
  const textW = cardW - 32;
  const nameFs = Math.min(...files.map((fl) => fitText(fl.name, textW, Math.round(box.fs(34)))));
  const lines = files.flatMap((fl) => fl.lines ?? []);
  const lineFs = lines.length ? Math.min(...lines.map((l) => fitText(l, textW, Math.min(nameFs, Math.round(box.fs(31)))))) : MIN_TEXT;
  const maxLines = Math.max(0, Math.floor((cardH - 32 - nameFs * 1.3 - 12) / (lineFs * 1.45)));

  const quad = (x0: number, y0: number, x1: number, y1: number, s: number, ccy: number) =>
    [[x0, y0], [x1, y0], [x1, y1], [x0, y1]].map(([x, y]) => {
      const [px, py] = tip(x, y);
      return [cx + px * s, ccy + py * s] as [number, number];
    });
  const poly = (p: [number, number][]) => `M${p.map(([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`).join('L')}Z`;
  const lip = (p: [number, number][], s: number) =>
    `M${p[3][0]} ${p[3][1]}v${LIP * s}L${p[2][0]} ${p[2][1] + LIP * s}v${-LIP * s}`;
  const cardQuads = (s: number, ccy: number) =>
    files.map((_, i) => {
      const x0 = -TW / 2 + pad + i * (cardW + gap);
      return poly(quad(x0, -TH / 2 + pad, x0 + cardW, TH / 2 - pad, s, ccy));
    });

  // far to near, so each copy covers the one behind it
  const stack = [];
  for (let i = shown; i >= 1; i--) {
    const p = Math.max(0, Math.min(1, run * shown - (i - 1)));
    if (p <= 0) continue;
    const depth = i - 1 + p;
    const s = 1 / (1 + (depth / shown) * (1 / FAR - 1));
    const ccy = vy + (endY - vy) * s;
    const front = quad(-TW / 2, -TH / 2, TW / 2, TH / 2, s, ccy);
    stack.push(
      <g key={i} opacity={Math.min(1, p * 2) * (1 - 0.45 * (depth / shown))}>
        <path d={poly(front)} fill={C.surface} stroke={C.textDim} strokeWidth={2} />
        {cardQuads(s, ccy).map((d, k) => <path key={k} d={d} fill="none" stroke={C.textDim} strokeWidth={1.2} opacity={0.6} />)}
      </g>,
    );
  }

  const frontQ = quad(-TW / 2, -TH / 2, TW / 2, TH / 2, 1, cy);
  const perim = frontQ.reduce((n, p, i) => n + Math.hypot(frontQ[(i + 1) % 4][0] - p[0], frontQ[(i + 1) % 4][1] - p[1]), 0);
  const line = draw(f, at, at + 18, perim);

  const panelP = panel && f >= panel.at ? sp(f, panel.at, {damping: 18, stiffness: 110}) : 0;
  const panelW = W * 0.68;
  const rowFs = Math.round(box.fs(34));
  const dim = sizeChip?.dim;
  const chip = sizeChip && (
          <div style={popIn(f, sizeChip.at)}>
          <div style={{transform: `scale(${1 + 0.3 * (sizeChip.pulseAt === undefined ? 0 : ease(f, sizeChip.pulseAt, sizeChip.pulseAt + 8) * ease(f, sizeChip.pulseAt + 8, sizeChip.pulseAt + 20, 1, 0.35))})`}}>
            <div {...fillBox('key', 'snap-size')} style={{display: 'flex', alignItems: 'center', gap: 16, height: chipH, boxSizing: 'border-box', padding: '0 22px', border: `2px solid ${dim ? C.border : C.accent2}`, borderRadius: R, background: C.surface, boxShadow: dim ? 'none' : `0 0 0 6px ${accent2A(0.18)}`, fontFamily: mono, fontWeight: 700, fontSize: chipFs, color: dim ? C.textDim : C.text, whiteSpace: 'nowrap'}}>
              {sizeChip.label && <span style={{color: C.textDim, fontWeight: 500}}>{sizeChip.label}</span>}
              <span>{countSize(sizeChip.from, sizeChip.to, ease(f, sizeChip.countAt ?? sizeChip.at, (sizeChip.countAt ?? sizeChip.at) + 24))}</span>
            </div>
          </div>
          </div>
  );

  return (
    <div style={{position: 'relative', width: W, height: box.h, opacity: o, pointerEvents: 'none'}}>
      <svg width={W} height={box.h} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}} fill="none" strokeLinejoin="round" strokeLinecap="round">
        {stack}
        <path d={poly(frontQ)} fill={C.surface} fillOpacity={ease(f, at + 6, at + 16)} />
        <path d={poly(frontQ)} stroke={C.text} strokeWidth={3} strokeDasharray={line.strokeDasharray} strokeDashoffset={line.strokeDashoffset} />
        <path d={lip(frontQ, 1)} stroke={C.text} strokeWidth={3} opacity={ease(f, at + 12, at + 22)} />
      </svg>
      {/* the cards, tipped by the same projection as the outlines */}
      <div {...fillBox('key', 'snap-tray')} style={{position: 'absolute', left: cx - TW / 2, top: cy - TH / 2, width: TW, height: TH, transform: `perspective(${F}px) rotateX(${deg}deg)`}}>
        {files.map((fl, i) => (
          <div key={fl.name} style={{position: 'absolute', left: pad + i * (cardW + gap), top: pad, width: cardW, height: cardH}}>
            <div style={{width: '100%', height: '100%', boxSizing: 'border-box', padding: '14px 14px', border: BORDER, borderRadius: R, background: C.paper, overflow: 'hidden', ...popIn(f, at + 8 + i * 5)}}>
              <div style={{fontFamily: mono, fontWeight: 700, fontSize: nameFs, color: C.text, whiteSpace: 'nowrap', fontVariantLigatures: 'none'}}>{fl.name}</div>
              <div style={{height: 2, background: C.border, margin: '8px 0 10px'}} />
              {(fl.lines ?? []).slice(0, maxLines).map((l, k) => (
                <div key={k} style={{fontFamily: mono, fontWeight: 500, fontSize: lineFs, lineHeight: 1.45, color: C.textDim, whiteSpace: 'pre', fontVariantLigatures: 'none'}}>{l}</div>
              ))}
            </div>
          </div>
        ))}
      </div>
      <div style={{position: 'absolute', left: 0, width: W, top: blockTop, display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 20}}>
        <div style={popIn(f, at + 10)}>
          <div {...fillBox('payoff', 'snap-count')} style={{display: 'flex', alignItems: 'center', height: countH, boxSizing: 'border-box', padding: '0 30px', border: BORDER, borderRadius: R, background: C.surface, boxShadow: SHADOW, fontFamily: mono, fontWeight: 700, fontSize: countFs, color: C.text, whiteSpace: 'pre', fontVariantLigatures: 'none'}}>
            {label}
            {/* reserve the last number's width, so the chip never grows mid-count */}
            <span style={{display: 'inline-block', width: `${String(count).length}ch`, color: C.accent}}>{number}</span>
          </div>
        </div>
        {beside && chip}
      </div>
      {sizeChip && !beside && (
        <div style={{position: 'absolute', left: 0, width: W, top: blockTop + countH + 16, display: 'flex', justifyContent: 'center'}}>
          {chip}
        </div>
      )}
      {panel && panelP > 0 && (
        <div style={{position: 'absolute', left: (W - panelW) / 2, top: tall ? top - 6 : Math.max(top, (bottom - top) * 0.3), width: panelW, opacity: Math.min(1, panelP * 1.6), transform: `translateX(${(1 - panelP) * W * 0.12}px)`}}>
          <div {...fillBox('key', 'snap-panel')} style={{boxSizing: 'border-box', padding: 14, border: BORDER, borderRadius: R, background: C.surface, boxShadow: SHADOW}}>
            {panel.rows.map((row, i) => {
              // the wipe starts once the row has settled, and runs under the words
              const settled = panel.at + 18 + i * 5;
              const fill = row.accent ? ease(f, settled, settled + 10) : 0;
              const onFill = row.accent ? ease(f, settled + 8, settled + 13) : 0;
              const look = (color: string) => (
                <div style={{display: 'flex', justifyContent: 'space-between', gap: 24, padding: '10px 18px', fontFamily: mono, fontWeight: 700, fontSize: rowFs, color, whiteSpace: 'nowrap', fontVariantLigatures: 'none'}}>
                  <span>{row.label}</span>
                  <span>{row.value}</span>
                </div>
              );
              return (
                <div key={i} style={{position: 'relative', ...popIn(f, panel.at + 4 + i * 5)}}>
                  {fill > 0 && <div style={{position: 'absolute', inset: 0, borderRadius: R, background: C.accent, clipPath: `inset(0 ${(1 - fill) * 100}% 0 0 round ${R}px)`}} />}
                  <div style={{position: 'relative', opacity: 1 - onFill}}>{look(C.text)}</div>
                  {onFill > 0 && <div style={{position: 'absolute', inset: 0, opacity: onFill}}>{look(C.onAccent)}</div>}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};
