// Spec: components/specs/CubeField.md
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, mono, inter, accentA} from '../theme';
import {ease, pop, popIn} from '../anim';

export type CubeCommit = {
  at: number;
  /** horizontal position of the commit node, 0 to 1 of w */
  x: number;
  label?: string;
  /** draw one accent line to this cube after the fan */
  highlightIndex?: number;
};

export type CubeFieldProps = {
  w: number;
  h: number;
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
const EL0 = 14, EL1 = 50; // camera elevation: flat (ellipse) to tilted plane, degrees
const rad = (d: number) => (d * Math.PI) / 180;

export const CubeField: React.FC<CubeFieldProps> = ({
  w, h, count = 1000, seed = 7, at, riseDur = 30, commits = [], fanDur = 14,
  markIndex, markAt, markLabel = '', newBlobAt, newBlobLabel = 'new blob', out = 1e9,
}) => {
  const f = useCurrentFrame();
  if (f < at) return null;
  const o = ease(f, out - 8, out, 1, 0);
  if (o <= 0) return null;

  const cols = Math.max(2, Math.round(Math.sqrt(count * 1.6)));
  const rows = Math.ceil(count / cols);
  const PW = w * 0.36, PD = PW * 0.72, F = PW * 2;
  const cx = w / 2, cy = h * 0.64;
  const cell = Math.min((2 * PW) / cols, (2 * PD) / rows);
  const mark = markIndex ?? Math.min(count - 1, Math.floor(rows * 0.58) * cols + Math.floor(cols * 0.62));

  // seeded per-cube data: start point on a disc, rise delay
  const r = rng(seed);
  const cubes = Array.from({length: count}, (_, i) => {
    const a = r() * Math.PI * 2, rr = Math.sqrt(r()) * 0.85;
    return {
      u0: Math.cos(a) * rr, v0: Math.sin(a) * rr,
      u1: ((i % cols) + 0.5) / cols * 2 - 1, v1: (Math.floor(i / cols) + 0.5) / rows * 2 - 1,
      delay: r() * 0.55,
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
  cubes.forEach((c, i) => {
    const p = ease(f, at + c.delay * riseDur * 0.6, at + riseDur * (0.45 + c.delay * 0.55));
    const u = c.u0 + (c.u1 - c.u0) * p, v = c.v0 + (c.v1 - c.v0) * p;
    const lift = Math.sin(Math.PI * p) * cell * 3;
    const x = u * PW, z = v * PD;
    centers[i] = proj(x, z, lift);
    const s = cell * 0.3 * (i === mark && markAt !== undefined && f >= markAt ? 1 + pop(f, markAt) : 1) * Math.min(1, p * 3 + 0.25);
    const pts = [0, 1, 2, 3, 4, 5, 6, 7].map((b) => proj(x + (b & 1 ? s : -s), z + (b & 2 ? s : -s), lift + (b & 4 ? 2 * s : 0)));
    const d = EDGES.map(([a, b]) => `M${pts[a][0].toFixed(1)} ${pts[a][1].toFixed(1)}L${pts[b][0].toFixed(1)} ${pts[b][1].toFixed(1)}`).join('');
    if (i === mark && markAt !== undefined && f >= markAt) markD = d;
    else edgeB[Math.min(2, Math.floor((Math.floor(i / cols) * 3) / rows))] += d;
  });

  // commit fans: nearest cube first
  const srcY = h * 0.13;
  const fans = commits.map((cm, k) => {
    const sx = cx + (cm.x - 0.5) * w * 0.8;
    const next = commits[k + 1];
    const dim = next ? ease(f, next.at, next.at + 10, 1, 0.3) : 1;
    const order = centers.map((p, i) => ({i, d: Math.hypot(p[0] - sx, p[1] - srcY)})).sort((a, b) => a.d - b.d);
    const rj = rng(seed + 101 + k * 17);
    const ds = ['', '', ''];
    order.forEach((e, rank) => {
      const t0 = cm.at + 1 + (rank / order.length) * fanDur * 0.6;
      const p = ease(f, t0, t0 + fanDur * 0.4);
      if (p <= 0) return;
      const [tx, ty] = centers[e.i];
      const j = (rj() - 0.5) * 1.6, b = Math.floor(rj() * 3);
      ds[b] += `M${sx.toFixed(1)} ${srcY.toFixed(1)}L${(sx + (tx - sx) * p + j).toFixed(1)} ${(srcY + (ty - srcY) * p + j * 0.6).toFixed(1)}`;
    });
    const d = ds;
    const hl = cm.highlightIndex;
    const hT = cm.at + 2;
    const hp = hl !== undefined ? ease(f, hT, hT + 7) : 0;
    const hEnd = hl !== undefined ? centers[hl] : [0, 0];
    return {cm, sx, d, dim, hp, hEnd, hl};
  });

  const nodeLabel = (k: number) => commits[k].label ?? `commit #${k + 1}`;
  const mp = centers[mark];
  const markOn = markAt !== undefined && f >= markAt;
  const ring = markOn ? ease(f, markAt!, markAt! + 10) : 0;
  const rs = cell * (1.1 + 1.4 * (1 - ring));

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
        {markD && <path d={markD} stroke={C.accent} strokeWidth={2.4} />}
        {markOn && <rect x={mp[0] - rs} y={mp[1] - rs - cell * 0.4} width={rs * 2} height={rs * 2} rx={R / 3} stroke={C.accent} strokeWidth={3} />}
        {fans.map(({cm, sx, hp, hEnd, hl}, k) => {
          const dimmed = hl === undefined;
          return (
            <g key={`n${k}`} opacity={Math.min(1, ease(f, cm.at, cm.at + 8))}>
              {!dimmed && hp > 0 && <line x1={sx} y1={srcY} x2={sx + (hEnd[0] - sx) * hp} y2={srcY + (hEnd[1] - srcY) * hp} stroke={C.accent} strokeWidth={3.2} />}
              {!dimmed && hp >= 1 && <circle cx={hEnd[0]} cy={hEnd[1]} r={5} fill={C.accent} />}
              <circle cx={sx} cy={srcY} r={22} fill={C.surface} stroke={C.text} strokeWidth={3} />
            </g>
          );
        })}
      </svg>
      {fans.map(({cm, sx}, k) => (
        <div key={`l${k}`} style={{position: 'absolute', left: sx, top: srcY - 70, transform: 'translateX(-50%)'}}>
          <div style={popIn(f, cm.at)}><div style={{fontFamily: mono, fontWeight: 700, fontSize: 24, color: C.text, background: C.surface, border: BORDER, borderRadius: R, boxShadow: SHADOW, padding: '4px 14px', whiteSpace: 'nowrap'}}>{nodeLabel(k)}</div></div>
        </div>
      ))}
      {markOn && markLabel && (
        <div style={{position: 'absolute', left: mp[0] - cell * 2, top: mp[1] - rs - cell * 0.4 - 8, transform: 'translate(-100%, -50%)'}}>
          <div style={popIn(f, markAt!)}><div style={{fontFamily: mono, fontWeight: 700, fontSize: 22, color: C.text, whiteSpace: 'nowrap'}}>{markLabel}</div></div>
        </div>
      )}
      {newBlobAt !== undefined && f >= newBlobAt && (
        <div style={{position: 'absolute', left: mp[0] + rs + 10, top: mp[1] - cell * 0.4, transform: 'translateY(-50%)'}}>
          <div style={popIn(f, newBlobAt)}><div style={{fontFamily: inter, fontWeight: 800, fontSize: 28, color: C.onAccent, background: C.accent2, borderRadius: R, padding: '6px 18px', whiteSpace: 'nowrap', boxShadow: `0 0 0 4px ${accentA(0.25)}`}}>{newBlobLabel}</div></div>
        </div>
      )}
    </div>
  );
};
