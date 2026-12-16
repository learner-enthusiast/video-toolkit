// Spec: components/specs/CubeField.md
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, mono, inter, accentA} from '../theme';
import {ease, pop, popIn} from '../anim';
import {useBox} from '../layout/BoxProvider';
import {fillBox} from '../layout/FillProbe';

export type CubeCommit = {
  at: number;
  /** horizontal position of the commit node, 0 to 1 of w */
  x: number;
  label?: string;
  /** draw one accent line to this cube after the fan ('mark' = the marked cube) */
  highlightIndex?: number | 'mark';
};

export type CubeFieldProps = {
  /** default: the box (useBox) */
  w?: number;
  h?: number;
  count?: number;
  seed?: number;
  at: number;
  riseDur?: number;
  commits?: CubeCommit[];
  fanDur?: number;
  markIndex?: number;
  markAt?: number;
  markLabel?: string;
  newBlobAt?: number;
  newBlobLabel?: string;
  /** new nodes climbing from the marked cube to commit `to` (its index): one every `stagger` frames from `at`; the line pulses at `pulseAt` */
  path?: {at: number; to: number; nodes?: number; label?: string; stagger?: number; pulseAt?: number};
  out?: number;
};

const rng = (seed: number) => {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

const EDGES: [number, number][] = [[0, 1], [1, 3], [3, 2], [2, 0], [4, 5], [5, 7], [7, 6], [6, 4], [0, 4], [1, 5], [2, 6], [3, 7]];
const EL0 = 14; // camera elevation at the start of the rise (seen flat, so the disc is an ellipse)
const rad = (d: number) => (d * Math.PI) / 180;

/**
 * The field's shape in a box: a tall box gets a deeper, flatter-perspective plane, a square one a wide shallow one.
 * The half width `pw` is the largest that keeps the near edge inside `w` and the field between `top` and the bottom.
 */
const fieldShape = (w: number, h: number, tall: boolean, keepOut?: {y: number} | null) => {
  const q = tall ? 1 : 0.72; // depth / width
  const m = tall ? 4 : 2; // focal length / half width
  const el1 = tall ? 56 : 50;
  const kNear = m / (m - q * Math.cos(rad(el1)));
  const kFar = m / (m + q * Math.cos(rad(el1)));
  // the near rows stay above the caption band
  const bottom = (keepOut ? keepOut.y : h) - 16;
  const top = h * (tall ? 0.27 : 0.42);
  const sin = Math.sin(rad(el1));
  const pw = Math.min((w * 0.48) / kNear, (bottom - top) / (q * sin * (kNear + kFar)));
  return {pw, pd: pw * q, focal: pw * m, el1, cy: bottom - q * pw * sin * kNear, top: bottom - q * pw * sin * (kNear + kFar)};
};

export const CubeField: React.FC<CubeFieldProps> = ({
  w: wProp, h: hProp, count = 1000, seed = 7, at, riseDur = 30, commits = [], fanDur = 24,
  markIndex, markAt, markLabel = '', newBlobAt, newBlobLabel = 'new blob', path, out = 1e9,
}) => {
  const f = useCurrentFrame();
  const box = useBox();
  if (f < at) return null;
  const o = ease(f, out - 8, out, 1, 0);
  if (o <= 0) return null;
  const w = wProp ?? box.w, h = hProp ?? box.h;

  // one grid for every box, so a FULL <-> SPLIT switch only moves the cubes
  const cols = Math.max(2, Math.round(Math.sqrt(count * 1.15)));
  const rows = Math.ceil(count / cols);
  const shape = (k: 'pw' | 'pd' | 'focal' | 'el1' | 'cy' | 'top') =>
    wProp !== undefined || hProp !== undefined ? fieldShape(w, h, h / w >= 1.15)[k] : box.px((b) => fieldShape(b.w, b.h, b.aspect === 'tall', b.keepOut)[k]);
  const PW = shape('pw'), PD = shape('pd'), F = shape('focal'), EL1 = shape('el1'), cy = shape('cy'), fieldTop = shape('top');
  const cx = w / 2;
  const cell = Math.min((2 * PW) / cols, (2 * PD) / rows);
  const mark = markIndex ?? Math.min(count - 1, Math.floor(rows * 0.68) * cols + Math.floor(cols * 0.14));

  // seeded per-cube data: start point on a disc, rise delay, fan jitter and weight
  const r = rng(seed);
  const cubes = Array.from({length: count}, (_, i) => {
    const a = r() * Math.PI * 2, rr = Math.sqrt(r()) * 0.85;
    return {
      u0: Math.cos(a) * rr, v0: Math.sin(a) * rr,
      u1: ((i % cols) + 0.5) / cols * 2 - 1, v1: (Math.floor(i / cols) + 0.5) / rows * 2 - 1,
      delay: r() * 0.55, j: (r() - 0.5) * 1.6, band: Math.floor(r() * 3),
    };
  });

  const tiltP = ease(f, at, at + riseDur);
  const el = rad(EL0 + (EL1 - EL0) * tiltP);
  const sinE = Math.sin(el), cosE = Math.cos(el);
  const proj = (x: number, z: number, hh: number): [number, number] => {
    const depth = z * cosE - hh * sinE;
    const k = F / (F + depth);
    return [cx + x * k, cy - (z * sinE + hh * cosE) * k];
  };

  const centers: [number, number][] = [];
  const edgeB = ['', '', ''];
  let markD = '';
  let markPts: [number, number][] = [];
  cubes.forEach((c, i) => {
    const p = ease(f, at + c.delay * riseDur * 0.6, at + riseDur * (0.45 + c.delay * 0.55));
    const u = c.u0 + (c.u1 - c.u0) * p, v = c.v0 + (c.v1 - c.v0) * p;
    const lift = Math.sin(Math.PI * p) * cell * 3;
    const x = u * PW, z = v * PD;
    centers[i] = proj(x, z, lift);
    const s = cell * 0.3 * (i === mark && markAt !== undefined && f >= markAt ? 1 + pop(f, markAt) : 1) * Math.min(1, p * 3 + 0.25);
    const pts = [0, 1, 2, 3, 4, 5, 6, 7].map((b) => proj(x + (b & 1 ? s : -s), z + (b & 2 ? s : -s), lift + (b & 4 ? 2 * s : 0)));
    const d = EDGES.map(([a, b]) => `M${pts[a][0].toFixed(1)} ${pts[a][1].toFixed(1)}L${pts[b][0].toFixed(1)} ${pts[b][1].toFixed(1)}`).join('');
    if (i === mark) markPts = pts;
    if (i === mark && markAt !== undefined && f >= markAt) markD = d;
    else edgeB[Math.min(2, Math.floor((Math.floor(i / cols) * 3) / rows))] += d;
  });

  // commit fans: nearest cube first. The order is taken on the resting grid, so it never changes mid-draw.
  const srcY = Math.max(box.fs(28) * 1.5 + 44, h * 0.145);
  const fans = commits.map((cm, k) => {
    const sx = cx + (cm.x - 0.5) * w * 0.8;
    const next = commits[k + 1];
    const dim = next ? ease(f, next.at, next.at + 10, 1, 0.3) : 1;
    const su = cm.x * 2 - 1;
    const order = cubes.map((c, i) => ({i, d: Math.hypot(c.u1 - su, 1 - c.v1)})).sort((a, b) => a.d - b.d);
    const ds = ['', '', ''];
    order.forEach((e, rank) => {
      const t0 = cm.at + 4 + (rank / order.length) * fanDur * 0.5;
      const p = ease(f, t0, t0 + fanDur * 0.5);
      if (p <= 0) return;
      const [tx, ty] = centers[e.i];
      const {j, band} = cubes[(e.i + k * 137) % count];
      ds[band] += `M${sx.toFixed(1)} ${srcY.toFixed(1)}L${(sx + (tx - sx) * p + j).toFixed(1)} ${(srcY + (ty - srcY) * p + j * 0.6).toFixed(1)}`;
    });
    const hl = cm.highlightIndex === 'mark' ? mark : cm.highlightIndex;
    // only after the fan has landed
    const hT = cm.at + 4 + fanDur + 2;
    const hp = hl !== undefined ? ease(f, hT, hT + 12) : 0;
    const hEnd = hl !== undefined ? centers[hl] : [0, 0];
    return {cm, sx, d: ds, dim, hp, hEnd, hl};
  });

  // the path's nodes sit evenly between the marked cube and its commit; the line grows from node to node, bottom up
  const climb = (() => {
    if (!path || f < path.at || !commits[path.to]) return null;
    const n = path.nodes ?? 2, gap = path.stagger ?? 20;
    const end = [cx + (commits[path.to].x - 0.5) * w * 0.8, srcY];
    const start = centers[mark];
    const at = (t: number) => [start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t];
    let reach = 0;
    for (let k = 0; k <= n; k++) reach += ease(f, path.at + k * gap, path.at + k * gap + 12) / (n + 1);
    const pulse = path.pulseAt === undefined ? 0 : ease(f, path.pulseAt, path.pulseAt + 8) * ease(f, path.pulseAt + 8, path.pulseAt + 22, 1, 0);
    return {end, ghost: f < commits[path.to].at ? ease(f, path.at, path.at + 12) : 0, tip: at(reach), start, pulse, nodes: Array.from({length: n}, (_, k) => ({p: at((k + 1) / (n + 1)), at: path.at + k * gap + 8}))};
  })();

  const nodeLabel = (k: number) => commits[k].label ?? `commit #${k + 1}`;
  const markOn = markAt !== undefined && f >= markAt;
  const ring = markOn ? ease(f, markAt!, markAt! + 10) : 0;
  const xs = markPts.map((p) => p[0]), ys = markPts.map((p) => p[1]);
  const air = 8 + cell * 1.2 * (1 - ring);
  const rb = {x: Math.min(...xs) - air, y: Math.min(...ys) - air, w: Math.max(...xs) - Math.min(...xs) + air * 2, h: Math.max(...ys) - Math.min(...ys) + air * 2};

  // the callout sits above the field (over the faint fan, never over cubes) with a leader down to the marked cube
  const labelFs = Math.round(box.fs(28)), blobFs = Math.round(box.fs(32));
  const blobOn = newBlobAt !== undefined && f >= newBlobAt;
  const callout = markOn && (Boolean(markLabel) || blobOn);
  const calloutW = Math.max(markLabel.length * labelFs * 0.62 + 30, newBlobLabel.length * blobFs * 0.62 + 40);
  const calloutX = Math.max(calloutW / 2 + 8, Math.min(w - calloutW / 2 - 8, rb.x + rb.w / 2));
  const calloutY = fieldTop - 6; // its bottom edge
  const leader = callout ? ease(f, markLabel ? markAt! : newBlobAt!, (markLabel ? markAt! : newBlobAt!) + 12) : 0;

  return (
    <div style={{position: 'relative', width: w, height: h, opacity: o, pointerEvents: 'none'}}>
      <svg width={w} height={h} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}} fill="none" strokeLinecap="round">
        <defs>
          <linearGradient id="cf-fan" gradientUnits="userSpaceOnUse" x1="0" y1={srcY} x2="0" y2={srcY + h * 0.4}>
            <stop offset="0" stopColor={C.text} stopOpacity={0.015} />
            <stop offset="1" stopColor={C.text} stopOpacity={0.11} />
          </linearGradient>
        </defs>
        {fans.map(({d, dim, hl}, k) => d.map((dd, b) => <path key={`f${k}_${b}`} d={dd} stroke="url(#cf-fan)" strokeWidth={1} opacity={(hl !== undefined ? 0.8 : 1) * dim * [0.7, 1, 1.3][b]} />))}
        {edgeB.map((dd, b) => <path key={`e${b}`} d={dd} stroke={C.textDim} strokeWidth={[1.4, 1.15, 0.9][b]} opacity={[0.9, 0.7, 0.5][b]} />)}
        {climb && climb.ghost > 0 && <circle cx={climb.end[0]} cy={climb.end[1]} r={22} fill="none" stroke={C.textDim} strokeWidth={3} strokeDasharray="8 8" opacity={climb.ghost} />}
        {climb && <line x1={climb.start[0]} y1={climb.start[1]} x2={climb.tip[0]} y2={climb.tip[1]} stroke={C.accent} strokeWidth={4 + climb.pulse * 8} />}
        {callout && <line x1={calloutX} y1={calloutY} x2={calloutX + (rb.x + rb.w / 2 - calloutX) * leader} y2={calloutY + (rb.y - calloutY) * leader} stroke={C.text} strokeWidth={2.5} />}
        {markD && <path d={markD} stroke={C.accent} strokeWidth={2.4} />}
        {markOn && <rect x={rb.x} y={rb.y} width={rb.w} height={rb.h} rx={R / 3} stroke={C.accent} strokeWidth={3} />}
        {fans.map(({cm, sx, hp, hEnd}, k) => (
          <g key={`n${k}`} opacity={ease(f, cm.at, cm.at + 8)}>
            {hp > 0 && <line x1={sx} y1={srcY} x2={sx + (hEnd[0] - sx) * hp} y2={srcY + (hEnd[1] - srcY) * hp} stroke={C.accent} strokeWidth={3.2} />}
            {hp >= 1 && <circle cx={hEnd[0]} cy={hEnd[1]} r={5} fill={C.accent} />}
            <circle cx={sx} cy={srcY} r={22} fill={C.surface} stroke={C.text} strokeWidth={3} />
          </g>
        ))}
      </svg>
      {fans.map(({cm, sx}, k) => (
        <div key={`l${k}`} style={{position: 'absolute', left: sx, top: srcY - 32, transform: 'translate(-50%, -100%)'}}>
          <div style={popIn(f, cm.at)}><div {...fillBox('key', `cube-commit-${k}`)} style={{fontFamily: mono, fontWeight: 700, fontSize: labelFs, color: C.text, background: C.surface, border: BORDER, borderRadius: R, boxShadow: SHADOW, padding: '4px 14px', whiteSpace: 'nowrap'}}>{nodeLabel(k)}</div></div>
        </div>
      ))}
      {climb?.nodes.map((node, k) => f >= node.at - 1 && (
        <div key={`p${k}`} style={{position: 'absolute', left: node.p[0], top: node.p[1], transform: 'translate(-50%, -50%)'}}>
          <div style={popIn(f, node.at)}><div {...fillBox('key', `cube-path-${k}`)} style={{fontFamily: mono, fontWeight: 700, fontSize: labelFs, color: C.onAccent, background: C.accentFill, border: BORDER, borderRadius: R, boxShadow: SHADOW, padding: '6px 16px', whiteSpace: 'nowrap', transform: `scale(${1 + climb.pulse * 0.12})`}}>{path!.label ?? 'new tree'}</div></div>
        </div>
      ))}
      {callout && (
        <div style={{position: 'absolute', left: calloutX, top: calloutY, transform: 'translate(-50%, -100%)', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8}}>
          {blobOn && (
            <div style={popIn(f, newBlobAt!)}><div {...fillBox('payoff', 'cube-new')} style={{fontFamily: inter, fontWeight: 800, fontSize: blobFs, color: C.onAccent, background: C.accent2, borderRadius: R, padding: '6px 18px', whiteSpace: 'nowrap', boxShadow: `0 0 0 4px ${accentA(0.25)}`}}>{newBlobLabel}</div></div>
          )}
          {markLabel && (
            <div style={popIn(f, markAt!)}><div {...fillBox('key', 'cube-mark')} style={{fontFamily: mono, fontWeight: 700, fontSize: labelFs, color: C.text, background: C.surface, border: BORDER, borderRadius: R, padding: '3px 12px', whiteSpace: 'nowrap', fontVariantLigatures: 'none'}}>{markLabel}</div></div>
          )}
        </div>
      )}
    </div>
  );
};
