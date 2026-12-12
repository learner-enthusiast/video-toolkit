// Spec: components/specs/TurnLanes.md. A two-speaker conversation panel, 960x560. All frames and text come in as data.
import React from 'react';
import {useCurrentFrame, staticFile} from 'remotion';
import {C, R, BORDER, SHADOW, inter, accentA} from '../theme';
import {sp, pop, ease, shake} from '../anim';
import {Icon, Bracket, Warn, fadeKeys} from './bits';

export type Block = {lane: 'caller' | 'agent'; from: number; to: number; grow: [number, number]; tone?: 'orange' | 'dim' | 'ink'; label?: string; clash?: number; cutAt?: number; until?: number};
export type Readout = {at: number; text: string; bad?: boolean; neutral?: boolean; count?: {to: number; dur: number}};
export type Row = {from: number; to: number; grow: [number, number]; on: boolean; label?: string; labelAt?: number};
export type Pill = {at: number; text: string; x: number; y: number};
export type Scene = {
  at: number;
  /** seconds across the time axis */
  T: number;
  caller: {label: string; icon: string};
  agent: {label: string; icon: string; swap?: {at: number; label: string; icon: string}};
  blocks: Block[];
  bracket?: {from: number; keys: {at: number; to: number; dur?: number}[]; readouts: Readout[]};
  /** up to two annotation rows between the speakers (e.g. voice activity, then meaning) */
  vad?: {at: number; rows: Row[]; label: string};
  meaning?: {at: number; rows: Row[]; label: string};
  pills?: Pill[];
};

const X0 = 190, X1 = 930;
const Y = {caller: 30, vad: 150, meaning: 225, agent: 310, bracket: 424};

const Wave: React.FC<{w: number; h: number; f: number; live: boolean; color: string}> = ({w, h, f, live, color}) => {
  const n = Math.max(1, Math.floor((w - 12) / 15));
  return (
    <div style={{position: 'absolute', left: 8, top: 0, height: h, display: 'flex', alignItems: 'center', gap: 7}}>
      {Array.from({length: n}).map((_, i) => {
        const base = 0.28 + 0.55 * Math.abs(Math.sin(i * 1.7 + 0.4) * Math.cos(i * 0.53));
        const wob = live ? 0.22 * Math.sin(f / 2.6 + i * 1.3) : 0;
        return <div key={i} style={{width: 8, borderRadius: 8, height: Math.max(8, (h - 18) * (base + wob)), background: color, flexShrink: 0}} />;
      })}
    </div>
  );
};

export type WaveOpts = {seed?: number; /** frames the wiggle keeps going after a span has finished growing, then it holds */ settle?: number};

const hash01 = (a: number, b: number, c: number, d: number) => {
  let h = (a * 374761393 + b * 668265263 + c * 2147483647 + d * 1274126177) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
};

/** wave mode: one waveform per speaking span, a flat dashed line for silence, in the speaker's colour */
const WaveLane: React.FC<{blocks: {b: Block; i: number}[]; lane: 'caller' | 'agent'; y: number; X: (sec: number) => number; f: number; opts: WaveOpts; at: number}> = ({blocks, lane, y, X, f, opts, at}) => {
  const seed = opts.seed ?? 1, settle = opts.settle ?? 24;
  const mid = y + 50;
  const spans = [...blocks].sort((p, q) => p.b.from - q.b.from);
  const dashOn = ease(f, at, at + 10);
  const speaker = lane === 'caller' ? C.accent : C.text; // accent2 equals accent in brand 1, so the second speaker is ink
  return (
    <>
      <div style={{position: 'absolute', left: X0, top: mid - 1.5, width: X1 - X0, height: 0, borderTop: `3px dashed ${C.textDim}`, opacity: dashOn}} />
      {spans.map(({b, i}) => {
        if (f < b.grow[0] || (b.until !== undefined && f >= b.until)) return null;
        const full = X(b.to) - X(b.from);
        const cut = b.cutAt !== undefined && f >= b.cutAt;
        const p = ease(cut ? (b.cutAt as number) : f, b.grow[0], b.grow[1]);
        const col = cut || b.tone === 'dim' ? C.textDim : b.tone === 'ink' ? C.text : speaker;
        const n = Math.max(1, Math.floor(full / 8));
        const endF = cut ? (b.cutAt as number) : b.grow[1];
        const live = Math.max(0, 1 - Math.max(0, f - endF) / settle);
        return (
          <div key={i} style={{position: 'absolute', left: X(b.from), top: y, width: full * p, height: 100, overflow: 'hidden', background: C.surface}}>
            <div style={{position: 'absolute', left: 0, top: 0, width: full, height: 100, display: 'flex', alignItems: 'center', gap: 3}}>
              {Array.from({length: n}).map((_, k) => {
                const base = 0.15 + 0.75 * hash01(seed, lane === 'caller' ? 1 : 2, i, k) * (0.55 + 0.45 * Math.abs(Math.sin(k * 0.21 + i)));
                const wob = live * 0.3 * Math.sin(f / 2.2 + k * 1.1 + hash01(seed, 3, i, k) * 6);
                return <div key={k} style={{width: 5, flexShrink: 0, borderRadius: 5, height: 92 * Math.min(1, Math.max(0.22, base + wob)), background: col}} />;
              })}
            </div>
          </div>
        );
      })}
    </>
  );
};

const SceneView: React.FC<{s: Scene; f: number; gone: number; wave?: WaveOpts}> = ({s, f, gone, wave}) => {
  const X = (sec: number) => X0 + (sec / s.T) * (X1 - X0);
  const swap = s.agent.swap && f >= s.agent.swap.at ? s.agent.swap : null;
  const lab = (y: number, icon: string, text: string, key: string, at?: number) => (
    <div key={key} style={{position: 'absolute', left: 16, top: y + 4, width: 160, height: 92, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 2, transform: at !== undefined ? `scale(${0.8 + 0.2 * Math.min(1.2, pop(f, at))})` : undefined}}>
      {wave ? <div style={{width: 46, height: 46, background: C.text, WebkitMaskImage: `url(${staticFile(`icons/ui/${icon}.svg`)})`, WebkitMaskSize: 'contain', WebkitMaskRepeat: 'no-repeat', WebkitMaskPosition: 'center'}} /> : <Icon name={icon} size={46} />}
      <span style={{fontFamily: inter, fontWeight: 900, fontSize: 38, color: C.text}}>{text}</span>
    </div>
  );
  const row = (y: number, d?: {at: number; rows: Row[]; label: string}) => {
    if (!d || f < d.at) return null;
    return (
      <div style={{opacity: Math.min(1, sp(f, d.at))}}>
        <div style={{position: 'absolute', left: 16, top: y + 14, width: 160, textAlign: 'center', fontFamily: inter, fontWeight: 900, fontSize: 30, color: C.textDim}}>{d.label}</div>
        <div style={{position: 'absolute', left: X0, top: y, width: X1 - X0, height: 64, borderRadius: R, background: C.tint}} />
        {d.rows.map((r, i) => {
          if (f < r.grow[0]) return null;
          const p = ease(f, r.grow[0], r.grow[1]);
          const w = (X(r.to) - X(r.from)) * p;
          const labelOn = r.label && f >= (r.labelAt ?? r.grow[0]);
          return (
            <React.Fragment key={i}>
              <div style={{position: 'absolute', left: X(r.from), top: y + 6, width: w, height: 52, borderRadius: 10, background: r.on ? C.accent : C.textDim}} />
              {labelOn && <div style={{position: 'absolute', left: X(r.from), width: X(r.to) - X(r.from), top: y + 10, textAlign: 'center', fontFamily: inter, fontWeight: 900, fontSize: 34, color: C.onAccent, whiteSpace: 'nowrap', transform: `scale(${Math.min(1.05, pop(f, r.labelAt ?? r.grow[0]))})`}}>{r.label}</div>}
            </React.Fragment>
          );
        })}
      </div>
    );
  };
  const br = s.bracket;
  const read = br ? [...br.readouts].reverse().find((r) => f >= r.at) : undefined;
  const brTo = br ? br.keys.reduce((v, k) => (f < k.at ? v : v + (k.to - v) * ease(f, k.at, k.at + (k.dur ?? 10))), br.from) : 0;
  return (
    <div style={{position: 'absolute', inset: 0}}>
      {lab(Y.caller, s.caller.icon, s.caller.label, 'c')}
      {lab(Y.agent, swap ? swap.icon : s.agent.icon, swap ? swap.label : s.agent.label, swap ? 'a2' : 'a', swap?.at)}
      {!wave && [Y.caller, Y.agent].map((y) => <div key={y} style={{position: 'absolute', left: X0, top: y + 49, width: X1 - X0, height: 3, background: C.grid}} />)}
      <div style={{position: 'absolute', inset: 0, clipPath: gone > 0 ? `inset(-20px ${gone * 79}% -20px 0)` : undefined, opacity: gone > 0.98 ? 0 : 1}}>
      {row(Y.vad, s.vad)}
      {row(Y.meaning, s.meaning)}
      {wave && (['caller', 'agent'] as const).map((lane) => <WaveLane key={lane} lane={lane} y={Y[lane]} X={X} f={f} opts={wave} at={s.at} blocks={s.blocks.map((b, i) => ({b, i})).filter((e) => e.b.lane === lane)} />)}
      {!wave && s.blocks.map((b, i) => {
        if (f < b.grow[0] || (b.until !== undefined && f >= b.until)) return null;
        const p = ease(f, b.grow[0], b.grow[1]);
        const left = X(b.from);
        const w = Math.max(14, (X(b.to) - X(b.from)) * (b.cutAt !== undefined && f >= b.cutAt ? ease(b.cutAt, b.grow[0], b.grow[1]) : p));
        const full = X(b.to) - X(b.from);
        const ls = b.label ? Math.min(34, Math.floor((full - 30) / (b.label.length * 0.6))) : 34;
        const dim = b.tone === 'dim' || (b.cutAt !== undefined && f >= b.cutAt);
        const col = dim ? C.textDim : b.tone === 'ink' ? C.text : C.accent;
        const clash = b.clash !== undefined && f >= b.clash;
        const live = f < b.grow[1] && !(b.cutAt !== undefined && f >= b.cutAt);
        const y = b.lane === 'caller' ? Y.caller : Y.agent;
        return (
          <div key={i} style={{position: 'absolute', left, top: y, width: w, height: 100, borderRadius: R, border: `3px solid ${col}`, background: clash ? `repeating-linear-gradient(45deg, ${C.tint} 0 10px, ${C.grid} 10px 20px)` : C.surface, boxSizing: 'border-box', overflow: 'hidden', transform: clash ? `translateX(${shake(f, b.clash as number, 10)}px)` : undefined}}>
            <div style={{opacity: b.label ? 0.28 : 1}}><Wave w={w} h={94} f={f} live={live} color={col} /></div>
            {b.label && w > full * 0.9 && <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center'}}><span style={{fontFamily: inter, fontWeight: 800, fontSize: ls, color: dim ? C.textDim : C.text, background: C.surface, borderRadius: 8, padding: '2px 6px', whiteSpace: 'nowrap', opacity: ease(f, b.grow[0] + 2, b.grow[0] + 8)}}>{b.label}</span></div>}
            {b.cutAt !== undefined && f >= b.cutAt && <div style={{position: 'absolute', right: 0, top: 0, bottom: 0, width: 9, background: C.border}} />}
          </div>
        );
      })}
      {br && read && <Bracket f={f} x0={X(br.from)} x1={X(brTo)} y={Y.bracket} text={read.count ? `${(read.count.to * ease(f, read.at, read.at + read.count.dur)).toFixed(1)} s` : read.text} bad={read.bad} neutral={read.neutral} at={br.keys[0].at} landAt={read.at} labelAt={wave ? read.at : undefined} labelSize={wave ? 26 : undefined} />}
      {(s.pills ?? []).map((p, i) => f >= p.at && (
        <div key={i} style={{position: 'absolute', left: p.x, top: p.y, transform: `translate(-50%,-50%) scale(${Math.min(1.15, pop(f, p.at))})`, display: 'flex', alignItems: 'center', gap: 12, background: C.surface, border: `4px solid ${C.textDim}`, borderRadius: 999, padding: '8px 24px', boxShadow: SHADOW, whiteSpace: 'nowrap'}}>
          <Warn size={44} /><span style={{fontFamily: inter, fontWeight: 900, fontSize: 42, color: C.text}}>{p.text}</span>
        </div>
      ))}
      </div>
    </div>
  );
};

export const TurnLanes: React.FC<{
  scenes: Scene[];
  /** three pipeline chips over the panel: icons (icons/ui names), light-up frames, and when they leave */
  chips?: {icons: [string, string, string]; at: [number, number, number]; out: number; pulse?: [number, number, number]};
  snapAt?: [number, number];
  /** [frame, 1 = hidden | 0 = shown]: the panel steps out while the camera is elsewhere */
  hidden?: [number, number][];
  failAt?: [number, number];
  /** draft: draw each speaking span as a waveform (speaker colour, seeded, settles) and silence as a flat dashed line, instead of bars */
  wave?: boolean | WaveOpts;
}> = ({scenes, chips, snapAt, failAt, hidden, wave}) => {
  const away = hidden ? fadeKeys(useCurrentFrame(), hidden, 0, 18) : 0;
  const f = useCurrentFrame();
  let i = 0;
  while (i + 1 < scenes.length && f >= scenes[i + 1].at) i++;
  const s = scenes[i];
  const next = scenes[i + 1];
  const gone = next && f >= next.at - 10 ? ease(f, next.at - 10, next.at) : 0;
  const failed = failAt && f >= failAt[0] && f < failAt[1];
  const snapped = snapAt && f >= snapAt[0] && f < snapAt[1];
  const droop = snapped ? Math.min(1.1, sp(f, (snapAt as number[])[0], {damping: 9})) : 0;
  const chipOp = chips ? fadeKeys(f, [[chips.out, 0]]) : 0;
  return (
    <div style={{transform: `translateY(${-1500 * away}px)`, position: 'relative', width: 960, height: 560, borderRadius: R, border: failed ? `5px solid ${C.textDim}` : BORDER, background: failed ? C.tint : C.surface, boxShadow: SHADOW, boxSizing: 'border-box', overflow: 'visible'}}>
      <SceneView s={s} f={f} gone={gone} wave={wave ? (wave === true ? {} : wave) : undefined} />
      {/* the call line between the two lane labels */}
      <div style={{position: 'absolute', left: 93, top: 134, width: 6, height: 86, background: C.border, transformOrigin: '50% 0', transform: `translateX(${-14 * droop}px) rotate(${28 * droop}deg)`, opacity: s.vad || s.meaning || wave ? 0 : 1}} />
      <div style={{position: 'absolute', left: 93, top: 224, width: 6, height: 82, background: C.border, transformOrigin: '50% 100%', transform: `translateX(${14 * droop}px) rotate(${28 * droop}deg)`, opacity: s.vad || s.meaning || wave ? 0 : 1}} />
      {chips && chipOp > 0.01 && chips.icons.map((n, k) => {
        const lit = f >= chips.at[k];
        const pulse = chips.pulse && f >= chips.pulse[k] ? Math.sin(Math.PI * Math.min(1, (f - chips.pulse[k]) / 14)) : 0;
        return (
          <React.Fragment key={n}>
            {k > 0 && <div style={{position: 'absolute', left: 292 + (k - 1) * 220 + 112, top: 212, width: 108, height: 6, background: lit ? C.accent : C.grid, opacity: chipOp}} />}
            <div style={{position: 'absolute', left: 292 + k * 220, top: 158, width: 112, height: 112, borderRadius: 999, border: `4px solid ${lit ? C.accent : C.textDim}`, background: lit ? accentA(0.14) : C.surface, display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: chipOp, transform: `scale(${(lit ? 0.9 + 0.1 * pop(f, chips.at[k]) : 0.9) + 0.14 * pulse})`}}>
              <Icon name={n} size={62} dim={!lit} />
            </div>
          </React.Fragment>
        );
      })}
    </div>
  );
};
