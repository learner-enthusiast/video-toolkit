// Spec: components/specs/StageStack.md. Front stage / back stage: the user's phone on top, what happens behind it
// below, the payoff at the bottom. A SystemCanvas world whose first node is the phone, so packets, states and
// camera shots are SystemCanvas's own; the payoff strip is drawn in screen space. All rects come from the FULL box (layout/box.ts).
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, inter, mono} from '../theme';
import {tween, ease, bump, popIn} from '../anim';
import {WarnMark} from '../glyphs';
import {areas, boxFor, lerpRect, type Band} from '../layout/box';
import {fillBox} from '../layout/FillProbe';
import {FRAMES_9x16_TEXT, type Box, type Shot} from '../worlds/_base/framing';
import {SystemCanvas, type SystemData, type SystemNode} from '../worlds/SystemCanvas/SystemCanvas';
import type {WorldProps, WorldView} from '../worlds/_base/WorldStage';
import {PhoneMockup} from '../PhoneMockup/PhoneMockup';

/** share of the FULL safe height the front stage takes */
export const FRONT_SHARE = 0.4;

const PAYOFF_H = 192;
const PAYOFF_GAP = 16;
const SPLIT_PAYOFF_H = 150;

export type Stages = Record<'all' | 'front' | 'back' | 'payoff', Box>;

/** the three stages in world px (the world is the FULL safe area, 1:1 at overview zoom). With a caption band the
 *  payoff sits under it; without one (`keepOut: null`) the back stage grows into the band's rows. */
export const stagesFor = (keepOut?: Band | null): Stages => {
  const full = boxFor('FULL', {keepOut});
  const {main, foot} = areas(full);
  const frontH = Math.round(full.h * FRONT_SHARE);
  const payoff = foot ?? {x: 0, y: full.h - PAYOFF_H, w: full.w, h: PAYOFF_H};
  const backEnd = foot ? main.h : payoff.y - PAYOFF_GAP;
  return {all: {x: 0, y: 0, w: full.w, h: full.h}, front: {x: 0, y: 0, w: full.w, h: frontH}, back: {x: 0, y: frontH, w: full.w, h: backEnd - frontH}, payoff};
};
/** the stages under the house caption band */
export const STAGE = stagesFor();

export type StagePayoff = {
  label: string;
  note?: string;
  /** the running figure (a bill, a count), eased between keys */
  keys: {at: number; value: number; dur?: number}[];
  prefix?: string; suffix?: string; decimals?: number;
  /** the result, replacing label and note on its word */
  done?: {at: number; label: string; note?: string};
};

const Payoff: React.FC<{p: StagePayoff}> = ({p}) => {
  const f = useCurrentFrame();
  const value = p.keys.reduce((v, k, i) => (f < k.at ? v : i === 0 ? k.value : tween(f, k.at, k.at + (k.dur ?? 14), v, k.value)), p.keys[0]?.value ?? 0);
  const hit = [...p.keys].reverse().find((k) => f >= k.at + (k.dur ?? 14));
  const done = p.done && f >= p.done.at ? p.done : null;
  return (
    <div style={{width: '100%', height: '100%', boxSizing: 'border-box', padding: '0 36px', borderRadius: R, border: done ? `5px solid ${C.accent}` : BORDER, background: C.surface, boxShadow: SHADOW, display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 24}}>
      <div key={done ? 'done' : 'run'} style={done ? popIn(f, done.at) : undefined}>
        <div style={{fontFamily: inter, fontWeight: 900, fontSize: 46, lineHeight: 1.15, color: C.text}}>{done ? done.label : p.label}</div>
        <div style={{fontFamily: inter, fontWeight: 600, fontSize: 32, color: C.textDim}}>{done ? done.note : p.note}</div>
      </div>
      <div style={{fontFamily: mono, fontWeight: 700, fontSize: 86, color: C.accent, whiteSpace: 'nowrap', transform: `scale(${hit ? bump(f, hit.at + (hit.dur ?? 14)) : 1})`}}>{p.prefix}{value.toFixed(p.decimals ?? 0)}{p.suffix}</div>
    </div>
  );
};

/** the answer travelling back up: one pill leaves node `from` at `at` and becomes the phone's own message at `land`
 *  (make `screen` show it from that frame). `toY` = where it lands, world px */
export type StageReply = {at: number; land: number; from: string; label: string; toY?: number};
const REPLY = {w: 440, h: 70};

const ReplyPill: React.FC<{label: string; at: number}> = ({label, at}) => (
  <div style={{width: '100%', height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 14, borderRadius: 999, background: C.inkFill, color: C.onInk, fontFamily: inter, fontWeight: 800, fontSize: 36, whiteSpace: 'nowrap'}}><WarnMark size={48} at={at} />{label}</div>
);

export type StageStackProps = Omit<WorldProps, 'shots'> & {
  /** the front stage: the app the viewer knows. `screen` is its current state (e.g. OtpScreen) */
  phone: {app: string; tagline?: string; screen: React.ReactNode; w?: number};
  /** the back stage as SystemCanvas data, in world px inside STAGE.back. The phone's node id is `phone` */
  data: SystemData;
  payoff: StagePayoff;
  reply?: StageReply;
  /** camera: focus `all`, `front`, `back`, `payoff`, or node ids. Default: hold `all` */
  shots?: Shot[];
  hud?: React.ReactNode;
  /** the FULL caption band (default: the house band); `null` when captions sit below the visual */
  keepOut?: Band | null;
};

const resolve = (stages: Stages, focus: Shot['focus']): Shot['focus'] => (typeof focus === 'string' && focus in stages ? stages[focus as keyof Stages] : focus);

export const StageStack: React.FC<StageStackProps> = ({phone, data, payoff, shots = [{at: 0, focus: 'all'}], frames = FRAMES_9x16_TEXT, keepOut, reply, hud, ...world}) => {
  const f = useCurrentFrame();
  const stages = stagesFor(keepOut);
  const w = phone.w ?? 600;
  const phoneNode: SystemNode = {id: 'phone', x: (stages.front.w - w) / 2, y: 0, w, h: stages.front.h, content: <PhoneMockup w={w} h={stages.front.h} app={phone.app} tagline={phone.tagline} at={0} screen={phone.screen} />};
  // in the card the payoff takes a strip at the bottom, and the world is framed in what is left above it
  const card = frames.SPLIT.safe;
  const cardStrip = {x: card.x, y: card.y + card.h - SPLIT_PAYOFF_H, w: card.w, h: SPLIT_PAYOFF_H};
  const worldFrames = {...frames, SPLIT: {...frames.SPLIT, safe: {...card, h: card.h - SPLIT_PAYOFF_H - PAYOFF_GAP}}};
  const full = frames.FULL.safe;
  const fullStrip = {x: full.x + stages.payoff.x, y: full.y + stages.payoff.y + 8, w: stages.payoff.w, h: stages.payoff.h - 8};
  const stageShots = shots.map((s) => {
    const whole = typeof s.focus === 'string' && s.focus in stages;
    // in the card, "all" is the two stages the world still holds
    const split = s.split?.focus ? {...s.split, focus: resolve(stages, s.split.focus)} : s.focus === 'all' ? {...s.split, focus: {...stages.all, h: stages.back.y + stages.back.h}} : s.split;
    return {...s, focus: resolve(stages, s.focus), ...(whole ? {pad: s.pad ?? 0, maxZoom: s.maxZoom ?? 1} : {}), split};
  });
  // screen space: a camera push or pull never moves, hides or cuts the payoff
  const strip = (view: WorldView) => (
    <>
      <div {...fillBox('payoff', 'payoff')} style={(({x, y, w, h}) => ({position: 'absolute' as const, left: x, top: y, width: w, height: h}))(lerpRect(fullStrip, cardStrip, view.split))}><Payoff p={payoff} /></div>
      {hud}
    </>
  );
  const replyNodes: SystemNode[] = [];
  if (reply && f >= reply.at && f < reply.land + 6) {
    const from = data.nodes.find((n) => n.id === reply.from);
    if (!from) throw new Error(`StageStack: reply from unknown node "${reply.from}"`);
    const t = ease(f, reply.at + 4, reply.land);
    // the pill hands over to the phone's message once that has landed under it
    const a = {x: from.x + (from.w ?? REPLY.w) / 2, y: from.y};
    const b = {x: stages.front.w / 2, y: reply.toY ?? stages.front.h - 56};
    replyNodes.push({id: 'reply', x: a.x + (b.x - a.x) * t - REPLY.w / 2, y: a.y + (b.y - a.y) * t - REPLY.h / 2, ...REPLY, at: reply.at, content: <ReplyPill label={reply.label} at={reply.at} />});
  }
  return <SystemCanvas {...world} frames={worldFrames} shots={stageShots} hud={strip} data={{...data, nodes: [phoneNode, ...data.nodes, ...replyNodes]}} />;
};
