// Spec: components/specs/MemoryLayers.md · Note cards with a record state, and stacked memory layers built bottom-up.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {BORDER, C, R, SHADOW, accentA, inter, mono} from '../theme';
import {ease, popIn, sp} from '../anim';
import {LucideIcon} from '../LucideIcon/LucideIcon';
import {WarnMark} from '../glyphs';

const card: React.CSSProperties = {background: C.surface, border: BORDER, borderRadius: R, boxShadow: SHADOW, boxSizing: 'border-box'};
const box = (x: number, y: number, w: number, h: number): React.CSSProperties => ({position: 'absolute', left: x, top: y, width: w, height: h, boxSizing: 'border-box'});

export type NoteState = 'plain' | 'wrong' | 'fixed';
/** one stored fact. wrong = struck through with the warning mark; fixed = the `good` fill with a check */
export const NoteCard: React.FC<{label: string; value?: string; state?: NoteState; /** a wrong value that must still read on a small preview */ bright?: boolean; w: number; h?: number; size?: number; style?: React.CSSProperties}> = ({label, value, state = 'plain', bright, w, h = 78, size = 34, style}) => {
  const fixed = state === 'fixed', wrong = state === 'wrong';
  return (
    <div style={{width: w, height: h, ...card, background: fixed ? C.good : C.surface, border: wrong ? `3px solid ${C.accent}` : BORDER, display: 'flex', alignItems: 'center', gap: size * 0.35, padding: `0 ${size * 0.5}px`, whiteSpace: 'nowrap', ...style}}>
      <span style={{fontFamily: mono, fontWeight: 700, fontSize: size * 0.82, color: fixed ? C.onGood : C.textDim}}>{label}{value ? ':' : ''}</span>
      {value ? <span style={{fontFamily: inter, fontWeight: 800, fontSize: size, color: fixed ? C.onGood : wrong && !bright ? C.textDim : C.text, textDecoration: wrong ? 'line-through' : undefined, textDecorationColor: bright ? C.accent : undefined, textDecorationThickness: bright ? 6 : undefined}}>{value}</span> : null}
      <span style={{marginLeft: 'auto', display: 'flex'}}>
        {wrong ? <WarnMark size={size * 1.1} /> : fixed ? <LucideIcon name="check" size={size * 1.15} color={C.onGood} stroke={3.4} /> : null}
      </span>
    </div>
  );
};

export type Layer = {name: string; x: number; y: number; w: number; h: number; /** what fills the plane: text lines, or two linked pages */ art?: 'lines' | 'pages'; pages?: [string, string]};

/** the default four-plane geometry inside a 900 x 850 box; index 0 = bottom. Give it your names. */
export const layerRects = (names: [string, string, string, string]): Layer[] => [
  {name: names[0], x: 0, y: 650, w: 900, h: 200},
  {name: names[1], x: 30, y: 420, w: 840, h: 210},
  {name: names[2], x: 70, y: 220, w: 760, h: 180},
  {name: names[3], x: 150, y: 92, w: 600, h: 108},
];

const label: React.CSSProperties = {fontFamily: mono, fontWeight: 700, fontSize: 30, letterSpacing: '0.08em', textTransform: 'uppercase'};

/** planes built bottom-up: `at[i]` brings layer i in. The last one is the top layer and is always outlined; `lit` outlines one more */
export const LayerStack: React.FC<{layers: Layer[]; at: number[]; /** when the linked pages draw */ pagesAt?: number; lit?: number; /** dashed placeholders from here until each layer lands */ ghostAt?: number; /** fades everything below the top two */ lowOpacity?: number}> = ({layers, at, pagesAt, lit, ghostAt, lowOpacity = 1}) => {
  const f = useCurrentFrame();
  return (
    <>
      {layers.map((l, i) => {
        if (f < at[i] - 1) return ghostAt !== undefined && f >= ghostAt + i * 3 ? <div key={l.name} style={{...box(l.x, l.y, l.w, l.h), borderRadius: R, border: `3px dashed ${C.textDim}`, ...popIn(f, ghostAt + i * 3)}} /> : null;
        const v = sp(f, at[i]);
        const top = i === layers.length - 1;
        const on = top || lit === i;
        return (
          <div key={l.name} style={{...box(l.x, l.y, l.w, l.h), ...card, border: on ? `3px solid ${C.accent}` : BORDER, boxShadow: on ? `0 0 28px ${accentA(0.35)}` : SHADOW, opacity: Math.min(1, v * 1.3) * (i < layers.length - 2 ? lowOpacity : 1), transform: `translateY(${(1 - v) * 40}px)`}}>
            <div style={{...label, position: 'absolute', left: 22, top: top ? l.h / 3 : 12, color: top ? C.accent : C.textDim}}>{l.name}</div>
            {l.art === 'lines' && <div style={{position: 'absolute', left: 22, right: 22, top: 62, display: 'flex', flexDirection: 'column', gap: 16}}>
              {[0.94, 0.78, 0.88, 0.7].map((w, k) => <div key={k} style={{height: 12, width: `${w * 100 * ease(f, at[i] + k * 4, at[i] + 18 + k * 4)}%`, background: C.track, borderRadius: 6}} />)}
            </div>}
            {l.art === 'pages' && l.pages && <Pages w={l.w} titles={l.pages} at={pagesAt ?? at[i] + 10} />}
          </div>
        );
      })}
    </>
  );
};

/** two linked pages */
const Pages: React.FC<{w: number; titles: [string, string]; at: number}> = ({w, titles, at}) => {
  const f = useCurrentFrame();
  const d = ease(f, at, at + 20);
  const left = w / 2 - 270, right = w / 2 + 60;
  const page = (x: number, title: string, a: number) => (
    <div style={{...box(x, 56, 250, 104), ...card, background: C.paper, padding: '10px 16px', ...popIn(f, a)}}>
      <div style={{fontFamily: inter, fontWeight: 800, fontSize: 28, color: C.text}}>{title}</div>
      <div style={{height: 9, width: '90%', background: C.track, borderRadius: 5, marginTop: 12}} />
      <div style={{height: 9, width: '66%', background: C.track, borderRadius: 5, marginTop: 10}} />
    </div>
  );
  return (
    <>
      <svg width={w} height={180} style={{position: 'absolute', left: 0, top: 0}}>
        <path d={`M ${left + 250} 108 L ${right} 108`} stroke={C.accent} strokeWidth={5} strokeDasharray="80" strokeDashoffset={80 * (1 - d)} fill="none" />
        <circle cx={left + 250} cy={108} r={8 * d} fill={C.accent} /><circle cx={right} cy={108} r={8 * ease(f, at + 14, at + 22)} fill={C.accent} />
      </svg>
      {page(left, titles[0], at - 6)}
      {page(right, titles[1], at)}
    </>
  );
};
