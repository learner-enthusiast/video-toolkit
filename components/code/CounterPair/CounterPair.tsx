// Spec: components/specs/CounterPair.md · dark punch: one number counts up beside one that stays stark (e.g. 1,500 vs 0).
// Box-aware: side by side in the card, stacked with bigger type in a tall (FULL) box.
import React from 'react';
import {useCurrentFrame, interpolate, Easing} from 'remotion';
import {C, R, inter, whiteA} from '../theme';
import {pop, enter} from '../anim';
import {stackRects, type LayoutBox} from '../layout/box';
import {useBox} from '../layout/BoxProvider';
import {fillBox} from '../layout/FillProbe';

const CARD_TILE_H = 269;

export const CounterPair: React.FC<{left: {label: string; to: number; from?: number; at: number; dur?: number; countAt?: number}; right: {label: string; value: React.ReactNode; at: number; showAt?: number; pending?: React.ReactNode}; w?: number; y?: number}> = ({left, right, w, y = 120}) => {
  const f = useCurrentFrame();
  const box = useBox();
  const tile = (b: LayoutBox, i: number) => {
    if (b.aspect === 'tall') return stackRects(b, 2, {gap: 32})[i];
    const colW = ((w ?? b.w) - 100) / 2;
    return {x: 40 + i * (colW + 20), y, w: colW, h: CARD_TILE_H};
  };
  const base = box.px((b) => (b.aspect === 'tall' ? 260 : 150));
  // Inter 900 digits are ~0.66 em (measured 1,200 = 2.89 em), commas ~0.3 em: fit the longest value into the tile's inner width
  const ems = (s: string) => [...s].reduce((a, ch) => a + (/[0-9A-Za-z?₹$%]/.test(ch) ? 0.66 : 0.3), 0);
  const longest = Math.max(ems(left.to.toLocaleString('en-US')), ems((left.from ?? 0).toLocaleString('en-US')), typeof right.value === 'string' || typeof right.value === 'number' ? ems(String(right.value)) : 0);
  const innerW = Math.min(...[0, 1].map((i) => box.rect((b) => tile(b, i)).w)) - 40 - 8;
  const numberSize = Math.min(base, Math.floor(innerW / Math.max(1, longest)));
  const lv = interpolate(f, [left.countAt ?? left.at, (left.countAt ?? left.at) + (left.dur ?? 30)], [left.from ?? 0, left.to], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
  return (
    <>
      {[0, 1].map((i) => {
        // right tile can enter early (showAt) with a pending value, then its value pops on `at`
        const a = i === 0 ? left.at : right.showAt ?? right.at;
        const landed = i === 0 || f >= right.at;
        if (f < a - 1) return null;
        const r = box.rect((b) => tile(b, i));
        return (
          <div key={i} {...fillBox('key', `tile-${i}`)} style={{position: 'absolute', left: r.x, top: r.y, width: r.w, height: r.h}}>
            <div style={{width: '100%', height: '100%', ...enter(f, a)}}>
              <div style={{width: '100%', ...(box.aspect === 'tall' ? {height: '100%', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', justifyContent: 'center'} : {}), borderRadius: R, border: `2px solid ${i === 1 ? C.accent2 : whiteA(0.35)}`, padding: '34px 20px', textAlign: 'center', background: C.darkPanel}}>
                <div style={{fontFamily: inter, fontWeight: 800, fontSize: box.fs(32), color: whiteA(0.7), letterSpacing: '0.06em', textTransform: 'uppercase'}}>{i === 0 ? left.label : right.label}</div>
                <div style={{fontFamily: inter, fontWeight: 900, fontSize: numberSize, lineHeight: 1.05, color: i === 1 ? C.accent2OnPunch : C.onPunch, transform: i === 1 && landed ? `scale(${0.8 + 0.2 * pop(f, right.at)})` : undefined, opacity: landed ? 1 : 0.35}}>
                  {i === 0 ? Math.round(lv).toLocaleString('en-US') : landed ? right.value : right.pending ?? '?'}
                </div>
              </div>
            </div>
          </div>
        );
      })}
    </>
  );
};
