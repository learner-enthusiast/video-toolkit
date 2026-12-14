// Spec: components/specs/SystemCanvas.md. One architecture as a world: official-logo nodes that join act by act,
// edges that draw on, packets whose speed shows latency, and a camera that visits whatever is being talked about.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, inter, mono} from '../../theme';
import {draw, ease, popIn, enter, shake, bump, tween} from '../../anim';
import {WarnMark} from '../../glyphs';
import {WorldStage, type WorldProps, type WorldView} from '../_base/WorldStage';
import {fillBox} from '../../layout/FillProbe';
import type {Box} from '../_base/framing';
import {edgePath, packetFrames, packetState, pathLength, pointAt} from '../_base/paths';
import {stateAt, stateLook, type StateKey} from '../_base/states';
import {Badge, NodeIcon, Packet} from '../_base/bits';
import type {NodeCounter, SystemData, SystemEdge, SystemNode, ValueKey} from './types';

export type {SystemData, SystemNode, SystemEdge, SystemPacket, NodeCounter} from './types';

const NODE_W = 340;
const NODE_H = 170;
const LABEL_FRAMES = 24;

export const nodeBox = (n: SystemNode): Box => ({x: n.x, y: n.y, w: n.w ?? NODE_W, h: n.h ?? NODE_H});

/** the value at frame f: each key eases from the one before */
const valueAt = (f: number, keys: ValueKey[]) =>
  keys.reduce((v, k, i) => (f < k.at ? v : i === 0 ? k.value : tween(f, k.at, k.at + (k.dur ?? 18), v, k.value)), keys[0]?.value ?? 0);

const Counter: React.FC<{c: NodeCounter; f: number}> = ({c, f}) => {
  if (!c.keys.length || f < c.keys[0].at) return null;
  const text = valueAt(f, c.keys).toLocaleString(c.locale ?? 'en-IN', {minimumFractionDigits: c.decimals ?? 0, maximumFractionDigits: c.decimals ?? 0});
  const landed = [...c.keys].reverse().find((k) => f >= k.at + (k.dur ?? 18));
  return (
    <div style={{...enter(f, c.keys[0].at, 1e9, 10), display: 'flex', alignItems: 'baseline', gap: 8, whiteSpace: 'nowrap'}}>
      <span style={{fontFamily: mono, fontWeight: 700, fontSize: 34, color: C.accent, transform: `scale(${landed ? bump(f, landed.at + (landed.dur ?? 18)) : 1})`}}>{c.prefix}{text}{c.suffix}</span>
      {c.label && <span style={{fontFamily: inter, fontWeight: 700, fontSize: 22, color: C.textDim}}>{c.label}</span>}
    </div>
  );
};

const Queue: React.FC<{q: NonNullable<SystemNode['queue']>; f: number; full: boolean}> = ({q, f, full}) => {
  const filled = valueAt(f, q.keys);
  return (
    <div style={{display: 'flex', gap: 6}}>
      {Array.from({length: q.cap}, (_, i) => {
        const p = Math.max(0, Math.min(1, filled - i));
        return (
          <div key={i} style={{width: 26, height: 30, borderRadius: 6, border: `2px solid ${C.line}`, overflow: 'hidden', position: 'relative'}}>
            <div style={{position: 'absolute', inset: 0, background: full ? C.accent2 : C.accent, transform: `translateY(${(1 - p) * 100}%)`}} />
          </div>
        );
      })}
    </div>
  );
};

/** the value a node holds right now; it flashes when it changes, so a stale copy visibly doesn't */
const Record: React.FC<{r: NonNullable<SystemNode['record']>; f: number}> = ({r, f}) => {
  const key = [...r.keys].reverse().find((k) => f >= k.at);
  if (!key || !key.text) return <div style={{height: 52}} />;
  const flash = Math.max(0, 1 - (f - key.at) / 20);
  const bad = key.tone === 'bad';
  return (
    <div style={{height: 52, display: 'flex', alignItems: 'center', ...(key === r.keys[0] ? enter(f, key.at, 1e9, 10) : {})}}>
      <span style={{overflow: 'hidden', fontFamily: mono, fontWeight: 700, fontSize: 32, color: bad ? C.textDim : C.text, background: C.tint, border: `3px solid ${bad ? C.textDim : flash > 0 ? C.accent : C.tint}`, borderRadius: R / 2, padding: '5px 14px', whiteSpace: 'nowrap', transform: `scale(${bump(f, key.at)})`}}><span key={key.at} style={{display: 'inline-block', ...(key === r.keys[0] ? {} : {transform: `translateY(${(1 - ease(f, key.at, key.at + 7)) * 100}%)`})}}>{key.text}</span></span>
    </div>
  );
};

const Node: React.FC<{n: SystemNode; f: number; states: StateKey[]}> = ({n, f, states}) => {
  const box = nodeBox(n);
  const key = stateAt(f, states, n.id);
  const state = key?.state ?? 'idle';
  const since = key ? f - key.at : 99;
  const pulse = state === 'overload' ? (key?.still ? Math.max(0, 1 - since / 18) : 0.5 + 0.5 * Math.sin(since / 3)) : state === 'hit' ? Math.max(0, 1 - since / 18) : 0;
  const look = stateLook(state, pulse);
  const appear = popIn(f, n.at ?? -100);
  if ((n.at !== undefined && f < n.at) || (n.out !== undefined && f >= n.out) || (n.opacity ?? 1) <= 0.01) return null;
  const jolt = key && state === 'failure' ? shake(f, key.at, 12) : 0;
  const scale = key ? bump(f, key.at) : 1;
  return (
    <div {...(n.backdrop ? {} : fillBox('key', n.id))} style={{position: 'absolute', left: box.x, top: box.y, width: box.w, height: box.h, opacity: n.opacity, transform: `translateX(${jolt}px) scale(${scale})`}}>
      <div style={{...appear, width: '100%', height: '100%'}}>
        {n.content ?? (
          <div style={{width: '100%', height: '100%', boxSizing: 'border-box', borderRadius: R, border: `3px solid ${look.border}`, background: look.fill, boxShadow: look.shadow, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 8, padding: 12}}>
            <div style={{opacity: look.opacity, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8}}>
              <div style={{display: 'flex', alignItems: 'center', gap: 14}}>
                <div style={{filter: look.warn && state !== 'overload' ? 'grayscale(1) opacity(0.55)' : undefined}}><NodeIcon logo={n.logo} glyph={n.glyph} size={62} /></div>
                {n.label && <span style={{fontFamily: inter, fontWeight: 800, fontSize: 36, color: look.text, whiteSpace: 'nowrap'}}>{n.label}</span>}
              </div>
              {n.sub && <span style={{fontFamily: mono, fontWeight: 500, fontSize: 32, color: C.textDim, whiteSpace: 'nowrap'}}>{n.sub}</span>}
              {n.record && <Record r={n.record} f={f} />}
              {n.queue && <Queue q={n.queue} f={f} full={state === 'overload'} />}
              {n.counters?.map((c, i) => <Counter key={i} c={c} f={f} />)}
            </div>
          </div>
        )}
      </div>
      {key && look.warn && <div style={{position: 'absolute', right: -22, top: -26}}><WarnMark size={58} at={key.at} /></div>}
      {key?.label && (
        <div style={{position: 'absolute', left: '50%', bottom: -24, transform: 'translateX(-50%)'}}>
          <div {...fillBox('key', `${n.id}-badge`)} style={popIn(f, key.at, key.until ?? 1e9)}><Badge {...look.badge} size={31}>{key.label}</Badge></div>
        </div>
      )}
    </div>
  );
};

const resolveEdges = (data: SystemData) => {
  const byId = new Map(data.nodes.map((n) => [n.id, n]));
  return data.edges.map((e) => {
    const a = byId.get(e.from);
    const b = byId.get(e.to);
    if (!a || !b) throw new Error(`SystemCanvas: edge "${e.id}" joins an unknown node (${e.from} -> ${e.to})`);
    const d = edgePath(nodeBox(a), nodeBox(b), e.sides, e.bend);
    return {...e, d, length: pathLength(d), opacity: Math.min(a.opacity ?? 1, b.opacity ?? 1)};
  });
};

const Wire: React.FC<{e: SystemEdge & {d: string; length: number; opacity: number}; f: number; states: StateKey[]}> = ({e, f, states}) => {
  const at = e.at ?? -100;
  if (f < at || (e.out !== undefined && f >= e.out)) return null;
  const line = draw(f, at, at + (e.drawFrames ?? 16), e.length);
  const state = stateAt(f, states, e.id)?.state;
  const stroke = state === 'hit' || state === 'active' ? (state === 'hit' ? C.accent : C.accent2) : state ? C.textDim : C.line;
  const tip = pointAt(e.d, line.progress, e.length);
  const dashed = e.dashed || state === 'miss' || state === 'failure';
  return (
    <g opacity={(state === 'dim' ? 0.35 : 1) * e.opacity}>
      {/* a dashed line can't also use the dash pattern to draw on, so it is revealed through a mask */}
      {dashed && (
        <mask id={`reveal-${e.id}`} maskUnits="userSpaceOnUse" x={-4000} y={-4000} width={12000} height={12000}>
          <path d={e.d} fill="none" stroke="white" strokeWidth={24} strokeDasharray={line.strokeDasharray} strokeDashoffset={line.strokeDashoffset} />
        </mask>
      )}
      <path d={e.d} fill="none" stroke={stroke} strokeWidth={state === 'hit' || state === 'active' ? 7 : 4} strokeLinecap="round"
        {...(dashed ? {strokeDasharray: '12 14', mask: `url(#reveal-${e.id})`} : {strokeDasharray: line.strokeDasharray, strokeDashoffset: line.strokeDashoffset})} />
      {line.progress > 0.04 && <path d="M -16 -11 L 2 0 L -16 11 Z" fill={stroke} transform={`translate(${tip.x} ${tip.y}) rotate(${tip.angle})`} />}
    </g>
  );
};

/** `hud` draws in screen space; as a function it gets the world view (its `split` share, rects) */
export type SystemCanvasProps = WorldProps & {data: SystemData; hud?: React.ReactNode | ((view: WorldView) => React.ReactNode)};

export const SystemCanvas: React.FC<SystemCanvasProps> = ({data, hud, ...world}) => {
  const f = useCurrentFrame();
  const edges = resolveEdges(data);
  const states = data.states ?? [];
  const boxes: Record<string, Box> = {};
  for (const n of data.nodes) boxes[n.id] = nodeBox(n);
  return (
    <WorldStage {...world} boxes={boxes} fitDefaults={{pad: 50, maxZoom: 1.55}} hud={hud ? (view) => (typeof hud === 'function' ? hud(view) : hud) : undefined}>
      {() => (
        <>
          <svg style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}} width={1} height={1}>
            {edges.map((e) => <Wire key={e.id} e={e} f={f} states={states} />)}
          </svg>
          {edges.map((e) => {
            if (!e.label || f < (e.at ?? -100) + 8) return null;
            const m = pointAt(e.d, 0.5, e.length);
            return (
              <div key={e.id} style={{position: 'absolute', left: m.x + (e.labelDx ?? 0), top: m.y + (e.labelDy ?? 0), transform: 'translate(-50%, -50%)'}}>
                <div style={{opacity: ease(f, (e.at ?? -100) + 8, (e.at ?? -100) + 16), fontFamily: mono, fontWeight: 700, fontSize: 29, color: C.textDim, background: C.bg, padding: '3px 10px', borderRadius: R / 2, whiteSpace: 'nowrap'}}>{e.label}</div>
              </div>
            );
          })}
          {(data.timers ?? []).map((t, i) => {
            const e = edges.find((x) => x.id === t.edge);
            if (!e) throw new Error(`SystemCanvas: timer on unknown edge "${t.edge}"`);
            if (f < t.at || f >= (t.until ?? 1e9) + 4) return null;
            const m = pointAt(e.d, 0.5, e.length);
            const ms = Math.round(tween(f, t.at, t.land, 0, t.ms));
            const done = f >= t.land;
            return (
              <div key={`t${i}`} style={{position: 'absolute', left: m.x + (t.dx ?? 0), top: m.y + 14 + (t.dy ?? 0), transform: 'translateX(-50%)', zIndex: 1}}>
                <div style={popIn(f, t.at, (t.until ?? 1e9) + 4)}>
                  <div style={{transform: `scale(${done ? bump(f, t.land) : 1})`}}><Badge bg={done ? C.accent2 : C.surface} text={done ? C.onAccent : C.text} border={C.accent2} size={36} style={{fontFamily: mono, minWidth: 130, justifyContent: 'center'}}>{ms} ms</Badge></div>
                </div>
              </div>
            );
          })}
          {data.nodes.map((n) => <Node key={n.id} n={n} f={f} states={states} />)}
          {(data.packets ?? []).map((p, i) => {
            if (!p.label) return null;
            const e = edges.find((x) => x.id === p.edge)!;
            // the label parks at the middle of its wire: a 1 ms packet is gone too fast to be read, and a riding
            // label covers the nodes at both ends. It stays at least LABEL_FRAMES, until the wire's next packet.
            const next = Math.min(...(data.packets ?? []).filter((o) => o.edge === p.edge && o.at > p.at && o.label).map((o) => o.at), 1e9);
            const end = Math.min(next, p.at + Math.max(LABEL_FRAMES, (p.dur ?? packetFrames(p.latencyMs ?? 20)) + 8));
            if (f < p.at || f >= end) return null;
            const m = pointAt(e.d, 0.5, e.length);
            return (
              <div key={`l${i}`} style={{position: 'absolute', left: m.x + (p.labelDx ?? 0), top: m.y - 46 + (p.labelDy ?? 0), transform: 'translateX(-50%)'}}>
                <div {...fillBox('key', `packet-label-${i}`)} style={popIn(f, p.at, end + 4)}><Badge bg={C.surface} text={p.tone === 'bad' ? C.textDim : C.text} border={p.tone === 'bad' ? C.textDim : C.accent} size={data.packetLabelSize ?? 31} style={{fontFamily: mono}}>{p.label}</Badge></div>
              </div>
            );
          })}
          {(data.packets ?? []).map((p, i) => {
            const e = edges.find((x) => x.id === p.edge);
            if (!e) throw new Error(`SystemCanvas: packet on unknown edge "${p.edge}"`);
            const s = packetState(f, p.at, p.dur ?? packetFrames(p.latencyMs ?? 20));
            if (!s) return null;
            const q = pointAt(e.d, p.reverse ? 1 - s.t : s.t, e.length);
            return <Packet key={i} x={q.x} y={q.y} opacity={s.opacity} tone={p.tone} />;
          })}
        </>
      )}
    </WorldStage>
  );
};
