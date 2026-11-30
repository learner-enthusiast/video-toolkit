// Spec: components/specs/FlowDiagram.md · first built for system-design-of-ai/11-max-tokens-and-truncation. Every text, number and timing is a prop.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, inter, mono} from '../theme';
import {sp, ease, easeOut, enter, popIn} from '../anim';
import {WarnMark} from '../glyphs';
import {Tag} from '../Tag/Tag';
import {useBoxState, useBox, useHasBox} from '../layout/BoxProvider';
import {fillBox} from '../layout/FillProbe';
import {CARD_W, CARD_H, lanesAt, type LaneRects} from './lanes';
import type {Box} from '../worlds/_base/framing';

/* ---------------- FlowDiagram · two lanes (5-day call vs five 1-day calls) ---------------- */
/** FlowLanes: one big call vs N small calls; a failure redoes everything in lane A but only one cell in lane B.
 *  Box-aware: lanes are rows in the card, and two top-to-bottom columns in a tall (FULL) box. */
const abs = (r: Box): React.CSSProperties => ({position: 'absolute', left: r.x, top: r.y, width: r.w, height: r.h});

export const FlowLanes: React.FC<{aAt: number; failAt: number; bAt: number; retryAt: number; /** when the failed cell refills (default: after the retry tag has been read) */ fixAt?: number; at: number; out?: number; n?: number; failIdx?: number; cell?: string;
  labels?: {a: string; b: string; redo: string; retry: string}}> = ({aAt, failAt, bAt, retryAt, fixAt = retryAt + 18, at, out = 1e9, n = 5, failIdx = 3, cell: cl = 'Day', labels = {a: 'A · one call, 5 days', b: 'B · five calls, 1 day each', redo: 'cut at Day 3 → redo all 5 days', retry: 'retry, bigger budget'}}) => {
  const f = useCurrentFrame();
  const box = useBox();
  const placed = useHasBox();
  if (f < at - 1 || f > out + 1) return null;
  const {from, box: to, p} = useBoxState();
  const rects = lanesAt(from, to, p, n, failIdx, placed);
  const r = (pick: (l: LaneRects) => Box) => pick(rects);
  const tall = box.aspect === 'tall';
  // the notes travel across the caption band: they fade out on the way and back in
  const settled = box.p >= 1 ? 1 : Math.min(1, (2 * box.p - 1) ** 2);
  const labelSize = box.fs(32);
  const cell = (label: string, state: 'ok' | 'bad' | 'grey' | 'idle', style?: React.CSSProperties) => (
    <div style={{width: '100%', height: '100%', borderRadius: R, boxSizing: 'border-box', border: state === 'ok' ? `3px solid ${C.accent}` : state === 'bad' ? `3px dashed ${C.textDim}` : BORDER, background: state === 'grey' || state === 'bad' ? C.mute : C.surface, display: 'flex', flexDirection: tall ? 'row' : 'column', alignItems: 'center', justifyContent: 'center', whiteSpace: 'nowrap', gap: tall ? 18 : 4, fontFamily: inter, fontWeight: 800, fontSize: box.fs(26) * (tall ? 1.3 : 1), color: state === 'grey' || state === 'bad' ? C.textDim : C.text, ...style}}>
      {label}
      {state === 'ok' && <svg width={tall ? 46 : 30} height={tall ? 46 : 30} viewBox="0 0 48 48" fill="none" stroke={C.accent} strokeWidth={6} strokeLinecap="round" strokeLinejoin="round"><path d="M10 25l9 9 19-20" /></svg>}
      {state === 'bad' && <WarnMark size={tall ? 46 : 30} />}
    </div>
  );
  const laneLabel = (text: string) => <div style={{fontFamily: inter, fontWeight: 900, fontSize: labelSize, color: C.text, ...(tall ? {display: 'flex', alignItems: 'flex-end', justifyContent: 'center', height: '100%', lineHeight: 1.15, textAlign: 'center' as const} : {})}}>{text}</div>;
  const aFail = f >= failAt;
  const redo = f >= failAt + 14;
  const bFail = f >= bAt + 30;
  const called = f >= retryAt; // the tag arrives on its word, and marks the cell it is about
  const retried = f >= fixAt;
  return (
    <div style={placed ? {position: 'absolute', inset: 0} : {position: 'relative', width: CARD_W, height: CARD_H}}>
      {/* lane A */}
      {f >= aAt - 1 && (
        <>
          <div {...fillBox('key', 'label-a')} style={abs(r((l) => l.labelA))}><div style={{height: '100%', ...enter(f, aAt)}}>{laneLabel(labels.a)}</div></div>
          <div style={{opacity: redo ? 0.75 : 1}}>
          <div style={abs(r((l) => l.panel))}><div style={{width: '100%', height: '100%', boxSizing: 'border-box', border: BORDER, borderRadius: R, background: C.surface, boxShadow: SHADOW, ...enter(f, aAt)}} /></div>
          {Array.from({length: n}, (_, i) => i + 1).map((d) => (
            <div key={`a${d}`} {...fillBox('key', `a${d}`)} style={abs(r((l) => l.cellsA[d - 1]))}><div style={{width: '100%', height: '100%', ...enter(f, aAt)}}>{cell(`${cl} ${d}`, !aFail ? 'ok' : d >= failIdx ? 'bad' : 'grey')}</div></div>
          ))}
          </div>
          {redo && <div {...fillBox('key', 'note')} style={{...abs(r((l) => l.note)), opacity: settled}}><div style={{display: 'flex', alignItems: 'center', justifyContent: tall ? 'center' : 'flex-start', gap: 10, height: tall ? '100%' : undefined, ...popIn(f, failAt + 14)}}><WarnMark size={tall ? 48 : 36} /><span style={{fontFamily: inter, fontWeight: 800, fontSize: box.fs(30), lineHeight: 1.2, color: C.textDim, textWrap: 'balance', textAlign: 'left', maxWidth: tall ? 340 : undefined}}>{labels.redo}</span></div></div>}
        </>
      )}
      {/* lane B */}
      {f >= bAt - 1 && (
        <div>
          <div {...fillBox('key', 'label-b')} style={abs(r((l) => l.labelB))}><div style={{height: '100%', ...enter(f, bAt)}}>{laneLabel(labels.b)}</div></div>
          {Array.from({length: n}, (_, i) => i + 1).map((d) => (
            <div key={`b${d}`} {...fillBox('key', `b${d}`)} style={abs(r((l) => l.cellsB[d - 1]))}>
              <div style={{width: '100%', height: '100%', ...enter(f, bAt + d * 5)}}>
                {cell(`${cl} ${d}`, d === failIdx ? (retried ? 'ok' : bFail ? 'bad' : 'idle') : f >= bAt + d * 5 + 10 ? 'ok' : 'idle', d !== failIdx ? undefined : retried ? {transform: `scale(${1 + 0.08 * Math.sin(Math.PI * Math.min(1, (f - fixAt) / 10))})`} : called ? {border: `6px solid ${C.accent2}`} : undefined)}
              </div>
            </div>
          ))}
          {called && <div {...fillBox('key', 'retry')} style={{...abs(r((l) => l.retry)), ...(tall ? {display: 'flex', alignItems: 'center', justifyContent: 'center'} : {})}}><div style={popIn(f, retryAt)}><Tag label={labels.retry} tone="orange" size={box.fs(26)} /></div></div>}
        </div>
      )}
    </div>
  );
};
