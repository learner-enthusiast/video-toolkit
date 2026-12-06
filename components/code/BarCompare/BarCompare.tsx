// Spec: components/specs/BarCompare.md · first built for system-design-of-ai/11-max-tokens-and-truncation. Every text, number and timing is a prop.
import React from 'react';
import {useCurrentFrame, staticFile} from 'remotion';
import {C, R, BORDER, SHADOW, inter, mono} from '../theme';
import {sp, ease, easeOut, enter, popIn} from '../anim';
import {WarnMark} from '../glyphs';
import {Tag} from '../Tag/Tag';

/* ---------------- BarCompare (shared scale) ---------------- */
export type BarRow = {label: string; value: number; tone: 'ink' | 'orange' | 'dim'; at: number;
  /** icons/ file, e.g. 'logos/openai.svg': shown left of the label */
  logo?: string;
  /** later values: at `at` the bar eases from its current value to `value` (and takes `tone` if given) */
  revalue?: {at: number; value: number; tone?: 'ink' | 'orange' | 'dim'}[];
  /** the row slides out and its space closes from this frame */
  out?: number};

const rowState = (r: BarRow, f: number) => {
  let from = 0, to = r.value, t0 = r.at, tone = r.tone;
  for (const k of r.revalue ?? []) if (f >= k.at) { from = to; to = k.value; t0 = k.at; tone = k.tone ?? tone; }
  return {value: from + (to - from) * easeOut(f, t0, t0 + 18), tone};
};

export const BarCompare: React.FC<{w: number; rows: BarRow[]; max: number; labelW?: number}> = ({w, rows, max, labelW = 200}) => {
  const f = useCurrentFrame();
  return (
    <div style={{display: 'flex', flexDirection: 'column', gap: 16, width: w}}>
      {rows.map((r, i) => {
        if (f < r.at - 1) return null;
        const leave = r.out === undefined ? 0 : ease(f, r.out, r.out + 12);
        if (leave >= 1) return null;
        const {value, tone} = rowState(r, f);
        const col = tone === 'orange' ? C.accent : tone === 'dim' ? C.textDim : C.text;
        return (
          <div key={i} style={{display: 'flex', alignItems: 'center', gap: 16, ...enter(f, r.at, 1e9, 10), opacity: 1 - leave, maxHeight: 52 * (1 - leave) + 0.01, marginBottom: -16 * leave, transform: `translateX(${leave * 80}px)`}}>
            {r.logo && <img src={staticFile(`icons/${r.logo}`)} style={{width: 40, height: 40, objectFit: 'contain'}} />}
            <div style={{width: labelW, fontFamily: inter, fontWeight: 800, fontSize: 28, color: tone === 'orange' ? C.accent : C.text, whiteSpace: 'nowrap'}}>{r.label}</div>
            <div style={{flex: 1, height: 52, borderRadius: 10, background: C.fill, border: `2px solid ${C.grid}`, position: 'relative', overflow: 'hidden'}}>
              <div style={{position: 'absolute', left: 0, top: 0, bottom: 0, width: `${(value * 100) / max}%`, background: col, borderRight: BORDER}} />
              <span style={{position: 'absolute', right: 14, top: 8, fontFamily: mono, fontWeight: 700, fontSize: 28, color: tone === 'ink' && value / max > 0.85 ? C.surface : C.text}}>{Math.round(value * 10) / 10 === Math.round(value) ? Math.round(value).toLocaleString('en-IN') : (Math.round(value * 10) / 10).toFixed(1)}</span>
            </div>
          </div>
        );
      })}
    </div>
  );
};
