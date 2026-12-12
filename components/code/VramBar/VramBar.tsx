// Spec: components/specs/VramBar.md
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, accentA, dimA, mono} from '../theme';
import {ease, popIn, shake, sp} from '../anim';
import {fillBox} from '../layout/FillProbe';
import {User} from '../UserIcon/UserIcon';

const m = (size: number, color: string, weight = 700): React.CSSProperties => ({fontFamily: mono, fontWeight: weight, fontSize: size, color, lineHeight: 1.2, whiteSpace: 'nowrap', fontVariantLigatures: 'none'});
const jolt = (f: number, at: number) => `translateX(${shake(f, at, 12)}px)`;

export type VSeg = {id: string; gb: number; label: string; at: number; tone: 'weights' | 'kv'; user?: boolean};

/** vertical: the bar fills bottom-up; a bounce block hits the full top and falls back */
export const VramBar: React.FC<{w: number; h: number; cap?: number; segments: VSeg[]; bounce?: {at: number; label: string; w?: number}; font?: number}> = ({w, h, cap = 24, segments, bounce, font = 40}) => {
  const f = useCurrentFrame();
  const px = h / cap;
  let used = 0;
  const hit = bounce ? bounce.at + 12 : 0;
  const bp = bounce ? ease(f, bounce.at, hit) : 0;
  const back = bounce ? sp(f, hit, {damping: 9, stiffness: 120}) : 0;
  return (
    <div style={{position: 'relative', width: w, height: h, transform: bounce ? jolt(f, hit) : undefined}}>
      <div {...fillBox('key', 'vram')} style={{position: 'absolute', inset: 0, borderRadius: R, border: `4px solid ${bounce && f >= hit ? C.accent : C.line}`, background: C.bg}} />
      <div style={{position: 'absolute', inset: 0, overflow: 'hidden', borderRadius: R}}>
      {segments.map((s) => {
        const y = h - (used + s.gb) * px;
        used += s.gb;
        if (f < s.at) return null;
        const v = sp(f, s.at, {damping: 15, stiffness: 120});
        return (
          <div key={s.id} style={{position: 'absolute', left: 6, width: w - 12, top: y + 3, height: s.gb * px - 6, borderRadius: R / 2, background: s.tone === 'weights' ? C.accent2 : accentA(0.28), border: `3px solid ${C.accent}`, boxSizing: 'border-box', display: 'flex', alignItems: 'center', justifyContent: 'center', transform: s.tone === 'weights' ? `scaleY(${v})` : `translateY(${(1 - v) * -px * 3}px)`, transformOrigin: 'bottom', opacity: Math.min(1, v * 2)}}>
            {s.user && <div style={{marginRight: 14}}><User size={Math.min(46, s.gb * px - 14)} color={C.onAccent} /></div>}
            <span style={m(font, C.onAccent, 800)}>{s.label}</span>
          </div>
        );
      })}
      </div>
      {bounce && f >= bounce.at && (
        <div style={{position: 'absolute', left: w - 4 + (1 - bp) * 220 + back * 50, width: bounce.w ?? 200, height: 4 * px - 6, top: 3 + ease(f, hit + 8, hit + 30, 0, 90), borderRadius: R / 2, background: f >= hit ? C.mute : accentA(0.28), border: `3px dashed ${f >= hit ? C.textDim : C.accent}`, boxSizing: 'border-box', display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `rotate(${back * 9}deg)`, opacity: ease(f, hit + 6, hit + 18, 1, 0)}}>
          <div style={{marginRight: 10}}><User size={40} state="waiting" /></div>
          <span style={m(font, f >= hit ? C.textDim : C.text, 800)}>chat 3</span>
        </div>
      )}
      {bounce && f >= hit && <div style={{position: 'absolute', left: '50%', top: h * 0.4, transform: 'translateX(-50%)', zIndex: 2}}><div style={{...popIn(f, hit), ...m(font + 6, C.accent2, 800), background: C.onAccent, border: `4px solid ${C.accent2}`, borderRadius: R, padding: '8px 20px'}}>OUT OF MEMORY</div></div>}
    </div>
  );
};

export const HUES = (i: number) => [accentA(0.95), accentA(0.62), accentA(0.42), '#FF8A5C', '#F7EDEC', '#E0182D', '#C9A9A9'][i % 7];

/** horizontal: three reserved slabs (mostly hatched) morph into packed pages, then new chats fill the freed space */
export const PagedBar: React.FC<{w: number; h: number; slabsAt: number; wasteAt: number; pagesAt: number; moreAt: number; wasteLabel?: React.ReactNode}> = ({w, h, slabsAt, wasteAt, pagesAt, moreAt}) => {
  const f = useCurrentFrame();
  const used = [3, 2, 3]; // pages each chat really uses
  const SLOTS = 24, pw = (w - 8) / SLOTS;
  const p = ease(f, pagesAt, pagesAt + 22);
  const pages: React.ReactNode[] = [];
  let packed = 0;
  used.forEach((n, chat) => {
    for (let i = 0; i < n; i++) {
      const from = chat * 8 + i, to = packed++;
      const x = (from + (to - from) * p) * pw;
      pages.push(<div key={`${chat}-${i}`} style={{position: 'absolute', left: 4 + x + 2, top: 8, width: pw - 4, height: h - 16, borderRadius: 6, background: HUES(chat), opacity: f >= slabsAt + chat * 5 ? 1 : 0}} />);
    }
  });
  const extra: React.ReactNode[] = [];
  [0, 1, 2, 3, 4].forEach((u) => {
    const at = moreAt + u * 6;
    if (f < at) return;
    const v = sp(f, at, {damping: 13, stiffness: 160});
    for (let i = 0; i < 3; i++) {
      const slot = packed + u * 3 + i;
      if (slot >= SLOTS) return;
      extra.push(<div key={`e${u}-${i}`} style={{position: 'absolute', left: 4 + slot * pw + 2, top: 8, width: pw - 4, height: h - 16, borderRadius: 6, background: HUES(u + 3), transform: `scaleY(${v})`}} />);
    }
  });
  return (
    <div {...fillBox('key', 'pagedbar')} style={{position: 'relative', width: w, height: h, borderRadius: R, border: `4px solid ${C.line}`, background: C.bg, boxSizing: 'content-box'}}>
      {used.map((n, chat) => {
        const at = slabsAt + chat * 5;
        if (f < at || p >= 1) return null;
        return <div key={chat} style={{position: 'absolute', left: 4 + chat * 8 * pw + 1, top: 5, width: 8 * pw - 4, height: h - 10, borderRadius: 8, boxSizing: 'border-box', border: `3px solid ${C.textDim}`, backgroundImage: f >= wasteAt ? `repeating-linear-gradient(45deg, ${dimA(0.55)} 0 6px, transparent 6px 16px)` : undefined, opacity: (1 - p) * Math.min(1, sp(f, at))}} />;
      })}
      {pages}
      {extra}
    </div>
  );
};
