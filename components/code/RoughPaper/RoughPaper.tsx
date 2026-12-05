// Spec: components/specs/RoughPaper.md · a ruled sheet where working gets inked line by line; Ink = hand-drawn strokes on it.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, inter, mono} from '../theme';
import {ease} from '../anim';
import {InkPath} from '../vendor/agent-shuriken/InkPrimitives';

const card: React.CSSProperties = {background: C.surface, border: BORDER, borderRadius: R, boxShadow: SHADOW, boxSizing: 'border-box'};
const abs = (x: number, y: number, w?: number, h?: number): React.CSSProperties => ({position: 'absolute', left: x, top: y, width: w, height: h, boxSizing: 'border-box'});
const code = (size: number, color: string = C.text, weight = 700): React.CSSProperties => ({fontFamily: mono, fontWeight: weight, fontSize: size, color, lineHeight: 1.2, whiteSpace: 'nowrap'});

export type PaperLine = {text: string; at: number; y: number; size?: number; strikeAt?: number; tone?: 'plain' | 'good' | 'dim'; x?: number};
export const RoughPaper: React.FC<{w: number; h: number; title?: string; lines: PaperLine[]; children?: React.ReactNode}> = ({w, h, title = 'rough paper', lines, children}) => {
  const f = useCurrentFrame();
  return (
    <div style={{...card, position: 'relative', width: w, height: h, background: C.paper, overflow: 'hidden'}}>
      {Array.from({length: Math.floor((h - 80) / 56)}, (_, i) => <div key={i} style={abs(0, 100 + i * 56, w, 2)}><div style={{height: 2, background: C.track, opacity: 0.55}} /></div>)}
      <div style={{...abs(22, 14), ...code(34, C.textDim, 500)}}>{title}</div>
      {lines.map((l, i) => {
        if (f < l.at) return null;
        const p = ease(f, l.at, l.at + 18);
        const strike = l.strikeAt === undefined ? 0 : ease(f, l.strikeAt, l.strikeAt + 10);
        const good = l.tone === 'good';
        return (
          <div key={i} style={{position: 'absolute', left: l.x ?? 0, width: l.x === undefined ? w : undefined, top: l.y, display: 'flex', justifyContent: 'center'}}>
            <div style={{position: 'relative', ...code(l.size ?? 40, l.tone === 'dim' || strike > 0.5 ? C.textDim : good ? C.good : C.text, good ? 800 : 700), clipPath: `inset(-10px ${(1 - p) * 100}% -10px -10px)`}}>
              {l.text}
              {strike > 0 && <div style={{position: 'absolute', left: 0, top: '52%', height: 5, width: `${strike * 100}%`, background: C.accent, borderRadius: 3}} />}
            </div>
          </div>
        );
      })}
      <svg width={w} height={h} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>{children}</svg>
    </div>
  );
};
export const Ink: React.FC<{d: string; at: number; dur?: number; accent?: boolean; width?: number}> = ({d, at, dur = 18, accent, width = 7}) => {
  const f = useCurrentFrame();
  return f < at ? null : <InkPath d={d} progress={ease(f, at, at + dur)} color={accent ? C.accent : C.text} width={width} />;
};
