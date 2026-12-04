// Spec: components/specs/SequenceWorld.md. A protocol as a world: actors are columns, each message flies between the
// lifelines as a packet carrying its payload label, the camera follows the current message, and a payload close-up
// grows out of the message and hands off to CodeCard (or any component).
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, inter, mono, bgA} from '../../theme';
import {ease, popIn, enter, sp, bump} from '../../anim';
import {WorldStage, type WorldProps, type WorldView} from '../_base/WorldStage';
import {FRAMES_9x16_TEXT, union, type Box, type Shot} from '../_base/framing';
import {packetFrames} from '../_base/paths';
import {stateAt, stateLook, type StateKey, type Tone} from '../_base/states';
import {Badge, NodeIcon, Packet, type GlyphName, type LogoRef} from '../_base/bits';
import {CodeCard, type CodeHl} from '../../CodeCard/CodeCard';

export type SeqActor = {id: string; label: string; logo?: LogoRef; glyph?: GlyphName; at?: number};

export type SeqMessage = {
  id: string;
  from: string;
  /** the same actor = work it does itself */
  to: string;
  at: number;
  /** what the message is, e.g. "GET /authorize" */
  label: string;
  /** what it carries, e.g. "code=…" (rides with the packet, then stays on the line) */
  payload?: string;
  /** a response */
  dashed?: boolean;
  tone?: Tone;
  latencyMs?: number;
  dur?: number;
  /** the spoken step number */
  n?: number;
};

export type PayloadZoom = {
  at: number;
  out: number;
  /** the message the close-up grows out of */
  from: string;
  title: string;
  /** a token shown whole, then split into labelled parts at `splitAt` */
  token?: {parts: {label: string; text: string; litAt?: number}[]; splitAt: number};
  /** the decoded content, typed into a CodeCard */
  code?: {lines: string[]; at: number; hl?: CodeHl[]; tags?: string[]};
  /** or host any component */
  render?: React.ReactNode;
};

export type SequenceData = {actors: SeqActor[]; messages: SeqMessage[]; states?: StateKey[]; zooms?: PayloadZoom[]};

const COL = 360;
const HEAD_W = 280;
const HEAD_H = 150;
const FIRST_ROW = HEAD_H + 130;
const ROW = 178;

const colX = (data: SequenceData, id: string) => {
  const i = data.actors.findIndex((a) => a.id === id);
  if (i < 0) throw new Error(`SequenceWorld: no actor "${id}"`);
  return i * COL;
};
const rowY = (i: number) => FIRST_ROW + i * ROW;
const travel = (m: SeqMessage) => m.dur ?? packetFrames(m.latencyMs ?? 60) + 6;

export const sequenceBoxes = (data: SequenceData): Record<string, Box> => {
  const boxes: Record<string, Box> = {};
  for (const a of data.actors) boxes[a.id] = {x: colX(data, a.id) - HEAD_W / 2, y: 0, w: HEAD_W, h: HEAD_H};
  data.messages.forEach((m, i) => {
    const a = colX(data, m.from);
    const b = colX(data, m.to);
    const lo = Math.min(a, b);
    const hi = a === b ? a + COL * 0.7 : Math.max(a, b);
    // the room above a row is for the sticky actor headers
    boxes[m.id] = {x: lo - HEAD_W / 2, y: rowY(i) - HEAD_H - 140, w: hi - lo + HEAD_W, h: HEAD_H + 250};
  });
  return boxes;
};

/** the default camera: follow each message as it leaves, then `overviewAt` pulls back */
export const followShots = (data: SequenceData, overviewAt?: number): Shot[] => {
  const shots: Shot[] = data.messages.map((m, i) => ({at: i === 0 ? 0 : m.at - 14, focus: m.id, dur: 22}));
  if (overviewAt !== undefined) shots.push({at: overviewAt, focus: 'overview', dur: 30});
  return shots;
};

/** 1 while [centre ± half] (world px) is wholly inside the visible window, fading to 0 over the last 40 screen px */
const inFrame = (view: WorldView, centre: number, half: number) => {
  const left = view.toScreen(centre - half, 0).x - view.view.x;
  const right = view.view.x + view.view.w - view.toScreen(centre + half, 0).x;
  return Math.max(0, Math.min(1, Math.min(left, right) / 40));
};

/** monospace width in world px */
const monoW = (text: string, size: number) => text.length * size * 0.6;

const Message: React.FC<{data: SequenceData; m: SeqMessage; i: number; f: number; view: WorldView}> = ({data, m, i, f, view}) => {
  if (f < m.at) return null;
  const a = colX(data, m.from);
  const b = colX(data, m.to);
  const y = rowY(i);
  const dur = travel(m);
  const t = ease(f, m.at, m.at + dur);
  const self = a === b;
  const later = data.messages.some((o) => o.at > m.at && f >= o.at);
  const stroke = m.tone === 'bad' ? C.textDim : later ? C.line : C.accent;
  const headX = a + (b - a) * t;
  const dir = b >= a ? 1 : -1;
  const mid = self ? a + 150 : (a + b) / 2;
  const newest = Math.max(...data.messages.filter((o) => f >= o.at).map((o) => o.at));
  const newer = data.messages.filter((o) => o.at > m.at).map((o) => o.at);
  // once the next message leaves, this one sits back
  const rest = newest > m.at ? 1 - 0.45 * ease(f, Math.min(...newer), Math.min(...newer) + 14) : 1;
  const labelAt = m.at + Math.round(dur * 0.35);
  // the current message is framed by the camera; an older one would be cut at the edge, so it leaves instead
  const current = rest === 1;
  const labelHalf = (monoW(m.label, 34) + (m.n !== undefined ? 62 : 0) + 24) / 2;
  const chipHalf = (monoW(m.payload ?? '', 32) + 48) / 2;
  const seen = (half: number) => (current || self ? 1 : inFrame(view, mid, half));
  return (
    <div style={{opacity: rest}}>
      <svg style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}} width={1} height={1}>
        {self ? (
          <path d={`M ${a} ${y - 24} h 74 v 48 h -74`} fill="none" stroke={stroke} strokeWidth={5} strokeDasharray="196 196" strokeDashoffset={196 * (1 - t)} />
        ) : (
          <>
            <line x1={a} y1={y} x2={headX} y2={y} stroke={stroke} strokeWidth={5} strokeDasharray={m.dashed ? '16 12' : undefined} />
            <path d="M -20 -13 L 2 0 L -20 13 Z" fill={stroke} transform={`translate(${headX} ${y}) rotate(${dir > 0 ? 0 : 180})`} />
          </>
        )}
      </svg>
      {!self && f <= m.at + dur + 4 && <Packet x={headX} y={y} opacity={ease(f, m.at + dur, m.at + dur + 4, 1, 0)} tone={m.tone} r={18} />}
      <div style={{position: 'absolute', left: self ? a + 96 : mid, top: y - (self ? 34 : 70), transform: self ? undefined : 'translateX(-50%)'}}>
        <div style={{opacity: seen(labelHalf)}}><div style={{...enter(f, labelAt, 1e9, 14), display: 'flex', alignItems: 'center', gap: 12, fontFamily: mono, fontWeight: 700, fontSize: 34, color: m.tone === 'bad' ? C.textDim : C.text, whiteSpace: 'nowrap', background: C.bg, padding: '2px 12px', borderRadius: R / 2, fontVariantLigatures: 'none'}}>
          {m.n !== undefined && <Badge bg={C.accent} text={C.onAccent} border={C.accent} size={22}>{m.n}</Badge>}
          {m.label}
        </div></div>
      </div>
      {m.payload && (
        <div style={{position: 'absolute', left: self ? a + 96 : mid, top: y + (self ? 16 : 20), transform: self ? undefined : 'translateX(-50%)'}}>
          <div style={{opacity: seen(chipHalf)}}><div style={popIn(f, labelAt + 6)}><Badge bg={C.surface} text={C.text} border={m.tone === 'bad' ? C.textDim : C.accent} size={32} style={{fontFamily: mono}}>{m.payload}</Badge></div></div>
        </div>
      )}
    </div>
  );
};

const PART_ROW = 68;

/** the whole token, then its parts as rows. Both are drawn in one box of the rows' height: no reflow at the split */
const Token: React.FC<{token: NonNullable<PayloadZoom['token']>; f: number}> = ({token, f}) => {
  const whole = ease(f, token.splitAt, token.splitAt + 8, 1, 0);
  return (
    <div style={{width: '100%', height: token.parts.length * PART_ROW + 44, boxSizing: 'border-box', border: BORDER, borderRadius: R, background: C.surface, boxShadow: SHADOW, position: 'relative'}}>
      {whole > 0 && (
        <div style={{position: 'absolute', inset: 22, display: 'flex', flexWrap: 'wrap', alignContent: 'center', justifyContent: 'center', opacity: whole}}>
          {token.parts.map((p, k) => <span key={k} style={{fontFamily: mono, fontWeight: 700, fontSize: 34, color: k % 2 === 0 ? C.accent : C.text}}>{p.text}{k < token.parts.length - 1 ? '.' : ''}</span>)}
        </div>
      )}
      {token.parts.map((p, k) => {
        const at = token.splitAt + 2 + k * 5;
        if (f < at) return null;
        const lit = p.litAt !== undefined && f >= p.litAt;
        return (
          <div key={k} style={{position: 'absolute', left: 22, right: 22, top: 22 + k * PART_ROW, height: PART_ROW - 8, ...enter(f, at, 1e9, 16)}}>
            <div style={{height: '100%', display: 'flex', alignItems: 'center', gap: 16, borderRadius: R / 2, padding: '0 14px', background: C.tint, position: 'relative', overflow: 'hidden', transform: `scale(${lit ? bump(f, p.litAt!) : 1})`}}>
              {lit && <div style={{position: 'absolute', inset: 0, background: C.accentFill, transformOrigin: 'left center', transform: `scaleX(${ease(f, p.litAt!, p.litAt! + 6)})`}} />}
              <span style={{position: 'relative', width: 220, flexShrink: 0, fontFamily: inter, fontWeight: 900, fontSize: 30, color: lit ? C.onAccent : C.textDim, textTransform: 'uppercase'}}>{p.label}</span>
              <span style={{position: 'relative', fontFamily: mono, fontWeight: 700, fontSize: 32, color: lit ? C.onAccent : k % 2 === 0 ? C.accent : C.text, whiteSpace: 'nowrap'}}>{p.text}</span>
            </div>
          </div>
        );
      })}
    </div>
  );
};

const Zoom: React.FC<{z: PayloadZoom; data: SequenceData; view: WorldView; f: number}> = ({z, data, view, f}) => {
  if (f < z.at || f > z.out) return null;
  const i = data.messages.findIndex((m) => m.id === z.from);
  if (i < 0) throw new Error(`SequenceWorld: close-up of unknown message "${z.from}"`);
  const m = data.messages[i];
  // grow out of the message on screen, and shrink back into it
  const start = view.toScreen((colX(data, m.from) + colX(data, m.to)) / 2, rowY(i));
  const grow = Math.min(sp(f, z.at, {damping: 19, stiffness: 120}), ease(f, z.out - 12, z.out, 1, 0));
  // a card like this uses the 5% margins, centred in the frame
  const end = {x: view.view.x + view.view.w / 2, y: view.safe.y + view.safe.h / 2};
  const x = start.x + (end.x - start.x) * grow;
  const y = start.y + (end.y - start.y) * grow;
  const w = Math.min(972, view.view.w - 108);
  return (
    <>
      <div style={{position: 'absolute', left: view.view.x, top: view.view.y, width: view.view.w, height: view.view.h, background: bgA(Math.min(1, grow))}} />
      <div style={{position: 'absolute', left: x, top: y, width: 0, height: 0}}>
        <div style={{position: 'absolute', width: w, left: -w / 2, top: 0, transform: `translateY(-50%) scale(${0.18 + 0.82 * grow})`, opacity: Math.min(1, grow * 2.2), display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 28}}>
          <Badge bg={C.accent} text={C.onAccent} border={C.accent} size={38}>{z.title}</Badge>
          {z.token && <Token token={z.token} f={f} />}
          {/* the panel's room is held from the start, so nothing above it moves when it arrives */}
          {z.code && (
            <div style={{opacity: f < z.code.at ? 0 : 1}}><div style={enter(f, z.code.at, 1e9)}><CodeCard lines={z.code.lines} at={z.code.at + 6} width={w} size={34} cps={6} hl={z.code.hl} tags={z.code.tags} /></div></div>
          )}
          {z.render}
        </div>
      </div>
    </>
  );
};

export type SequenceWorldProps = Omit<WorldProps, 'shots'> & {
  data: SequenceData;
  /** default: follow every message (followShots) */
  shots?: Shot[];
  overviewAt?: number;
};

export const SequenceWorld: React.FC<SequenceWorldProps> = ({data, shots, overviewAt, ...world}) => {
  const f = useCurrentFrame();
  const boxes = sequenceBoxes(data);
  const height = rowY(data.messages.length - 1) + 90;
  const heads = data.actors.map((a) => boxes[a.id]);
  const bounds = union([...heads, ...data.messages.map((m) => ({...boxes[m.id], y: 0, h: height}))]);
  return (
    <WorldStage {...world} frames={world.frames ?? FRAMES_9x16_TEXT} shots={shots ?? followShots(data, overviewAt)} boxes={boxes} bounds={bounds} fitDefaults={{pad: 16, maxZoom: 1.2}}
      hud={(view) => <>{(data.zooms ?? []).map((z, i) => <Zoom key={i} z={z} data={data} view={view} f={f} />)}</>}>
      {(view) => {
        // actor headers stick to the top of the frame while the camera follows the messages down
        const top = view.cam.y - view.safe.h / 2 / view.cam.zoom;
        const headY = Math.max(0, top + 8 / view.cam.zoom);
        const drawn = data.messages.reduce((h, m, i) => (f >= m.at - 8 ? tween2(f, m.at - 8, h, rowY(i) + 90) : h), headY + HEAD_H + 40);
        return (
          <>
            <svg style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}} width={1} height={1}>
              {data.actors.map((a) => (a.at !== undefined && f < a.at ? null : (
                <line key={a.id} x1={colX(data, a.id)} y1={headY + HEAD_H} x2={colX(data, a.id)} y2={Math.max(headY + HEAD_H, drawn)} stroke={C.line} strokeOpacity={0.35} strokeWidth={4} strokeDasharray="4 14" strokeLinecap="round" />
              )))}
            </svg>
            {data.messages.map((m, i) => <Message key={m.id} data={data} m={m} i={i} f={f} view={view} />)}
            {/* rows that scroll up disappear under this band instead of showing between the headers */}
            <div style={{position: 'absolute', left: -2000, width: data.actors.length * COL + 4000, top: headY - 2000, height: 2000 + HEAD_H + 54, background: `linear-gradient(${C.bg} ${((2000 + HEAD_H + 10) / (2000 + HEAD_H + 54)) * 100}%, ${bgA(0)})`}} />
            <svg style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}} width={1} height={1}>
              {data.actors.map((a) => (a.at !== undefined && f < a.at ? null : <line key={a.id} x1={colX(data, a.id)} y1={headY + HEAD_H} x2={colX(data, a.id)} y2={headY + HEAD_H + 54} stroke={C.line} strokeOpacity={0.35} strokeWidth={4} strokeDasharray="4 14" strokeLinecap="round" />))}
            </svg>
            {data.actors.map((a) => {
              if (a.at !== undefined && f < a.at) return null;
              const key = stateAt(f, data.states ?? [], a.id);
              const look = stateLook(key?.state ?? 'idle', key ? Math.max(0, 1 - (f - key.at) / 18) : 0);
              return (
                <div key={a.id} style={{position: 'absolute', left: colX(data, a.id) - HEAD_W / 2, top: headY, width: HEAD_W, height: HEAD_H, opacity: inFrame(view, colX(data, a.id), HEAD_W / 2)}}>
                  <div style={{...popIn(f, a.at ?? -100), width: '100%', height: '100%', boxSizing: 'border-box', border: `3px solid ${look.border}`, borderRadius: R, background: look.fill, boxShadow: look.shadow, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 10}}>
                    <NodeIcon logo={a.logo} glyph={a.glyph} size={58} />
                    <span style={{fontFamily: inter, fontWeight: 800, fontSize: 30, color: look.text, whiteSpace: 'nowrap'}}>{a.label}</span>
                  </div>
                  {key?.label && <div style={{position: 'absolute', left: '50%', bottom: -22, transform: 'translateX(-50%)'}}><div style={popIn(f, key.at, key.until ?? 1e9)}><Badge {...look.badge} size={22}>{key.label}</Badge></div></div>}
                </div>
              );
            })}
          </>
        );
      }}
    </WorldStage>
  );
};

/** lifelines grow towards the next row over 18 frames, ease-in-out */
const tween2 = (f: number, at: number, from: number, to: number) => from + (Math.max(from, to) - from) * ease(f, at, at + 18);
