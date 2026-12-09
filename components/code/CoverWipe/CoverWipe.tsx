// Spec: components/specs/CoverWipe.md
import React from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {C, R, BORDER, blackA} from '../theme';
import {ease, sp} from '../anim';

export type CoverWipeProps = {
  kind: 'iris' | 'dot' | 'static' | 'pills';
  /** the cut frame: the wipe is fully closed here */
  at: number;
  dur?: number;
  /** iris / dot origin, px (default: centre) */
  cx?: number;
  cy?: number;
  w?: number;
  h?: number;
  /** pills: how many in the column */
  pills?: number;
};

// softer ease-in-out (sine) so the iris does not snap shut near the corners
const soft = (f: number, a: number, b: number, from: number, to: number) =>
  interpolate(f, [a, b], [from, to], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.sin)});

const DUR = {iris: 18, dot: 18, static: 8, pills: 20} as const;

export const CoverWipe: React.FC<CoverWipeProps> = ({kind, at, dur, cx, cy, w, h, pills = 7}) => {
  const f = useCurrentFrame();
  const vc = useVideoConfig();
  const W = w ?? vc.width, H = h ?? vc.height;
  const d = dur ?? DUR[kind];
  const a = at - d / 2, b = at + d / 2;
  if (f < a || f > b) return null;
  const X = cx ?? W / 2, Y = cy ?? H / 2;
  // radius that covers the frame from (X, Y)
  const far = Math.hypot(Math.max(X, W - X), Math.max(Y, H - Y)) + 12;

  if (kind === 'iris' || kind === 'dot') {
    // closing (a..at): hole shrinks far -> 0 ; opening (at..b): hole grows 0 -> far
    const closing = f < at;
    let hole: number;
    if (kind === 'iris') hole = closing ? soft(f, a, at, far, 0) : soft(f, at, b, 0, far);
    else hole = closing ? 0 : ease(f, at + 1, b, 0, far);
    // darkPanel / inkFill are deep fills in every brand; the accent stays on the rim
    const fill = kind === 'iris' ? C.inkFill : C.darkPanel;
    const rim = C.accent;
    if (kind === 'dot' && closing) {
      // the dot grows from a point (spring pop for the first beat, then ease to cover)
      const r = Math.max(6 + sp(f, a, {damping: 12, stiffness: 180}) * 40, ease(f, a + 3, at, 0, far));
      return (
        <AbsoluteFill style={{pointerEvents: 'none'}}>
          <div style={{position: 'absolute', left: X - r, top: Y - r, width: r * 2, height: r * 2, borderRadius: '50%', background: fill, boxShadow: `0 0 0 6px ${rim}`}} />
        </AbsoluteFill>
      );
    }
    const ring = 8;
    return (
      <AbsoluteFill style={{pointerEvents: 'none'}}>
        <div style={{position: 'absolute', inset: 0, background: fill, WebkitMaskImage: `radial-gradient(circle at ${X}px ${Y}px, transparent ${hole}px, #000 ${hole + 1}px)`, maskImage: `radial-gradient(circle at ${X}px ${Y}px, transparent ${hole}px, #000 ${hole + 1}px)`}} />
        {hole > 2 && hole < far - 2 && (
          <div style={{position: 'absolute', left: X - hole - ring / 2, top: Y - hole - ring / 2, width: (hole + ring / 2) * 2, height: (hole + ring / 2) * 2, borderRadius: '50%', border: `${ring}px solid ${rim}`, boxSizing: 'border-box'}} />
        )}
      </AbsoluteFill>
    );
  }

  if (kind === 'static') {
    // ramps in to a full burst on `at`, then away; the noise seed changes every frame it plays
    const o = f <= at ? ease(f, a, at, 0, 1) : ease(f, at, b, 1, 0);
    const seed = Math.floor(f) % 97;
    const id = `cw-noise-${seed}`;
    const roll = ((f - a) * 37) % H;
    return (
      <AbsoluteFill style={{pointerEvents: 'none', opacity: o}}>
        <svg width={W} height={H} style={{position: 'absolute', inset: 0}}>
          <filter id={id}>
            <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves={2} seed={seed} stitchTiles="stitch" />
            <feColorMatrix type="saturate" values="0" />
            <feComponentTransfer>
              <feFuncR type="linear" slope="0.5" intercept="0.2" />
              <feFuncG type="linear" slope="0.5" intercept="0.2" />
              <feFuncB type="linear" slope="0.5" intercept="0.2" />
              <feFuncA type="discrete" tableValues="1" />
            </feComponentTransfer>
          </filter>
          <rect width={W} height={H} filter={`url(#${id})`} />
        </svg>
        <div style={{position: 'absolute', inset: 0, background: blackA(0.45)}} />
        <div style={{position: 'absolute', inset: 0, backgroundImage: `repeating-linear-gradient(0deg, ${blackA(0.35)} 0 2px, transparent 2px 5px)`}} />
        <div style={{position: 'absolute', left: 0, right: 0, top: roll, height: H * 0.08, background: blackA(0.4)}} />
      </AbsoluteFill>
    );
  }

  // pills: a column of rounded pills sweeps right -> left; covering at `at`
  const colors = [C.accent, C.accentMid, C.inkFill];
  const ph = H / pills;
  const pw = W * 1.15;
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {Array.from({length: pills}, (_, i) => {
        const lag = i; // 1-frame trail; the whole sweep stays inside at ± dur/2
        const tail = pills - 1;
        // x of the pill's left edge: W (off right) -> -W*0.075 (covering) -> -pw (off left)
        const x = f <= at ? ease(f, a + lag, at - tail + lag, W, -W * 0.075) : ease(f, at + lag, b - tail + lag, -W * 0.075, -pw - 20);
        return <div key={i} style={{position: 'absolute', left: x, top: i * ph - 2, width: pw, height: ph + 4, borderRadius: Math.min(ph / 2, R * 4), background: colors[i % colors.length], border: BORDER, boxSizing: 'border-box'}} />;
      })}
    </AbsoluteFill>
  );
};
