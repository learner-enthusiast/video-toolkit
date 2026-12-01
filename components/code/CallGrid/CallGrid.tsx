// Spec: components/specs/CallGrid.md. A video call's gallery: generic avatar tiles, one highlighted, optional staggered join.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C} from '../theme';
import {popIn} from '../anim';
import {LucideIcon} from '../LucideIcon/LucideIcon';

export type CallGridProps = {cols: number; rows: number; w: number; h: number; /** index of the highlighted tile */ me?: number; gap?: number; /** cue frame the first tile joins (omit = all there) */ at?: number; stagger?: number};

export const CallGrid: React.FC<CallGridProps> = ({cols, rows, w, h, me, gap = 6, at, stagger = 0}) => {
  const f = useCurrentFrame();
  const tw = (w - gap * (cols - 1)) / cols, th = (h - gap * (rows - 1)) / rows;
  return (
    <div style={{display: 'grid', gridTemplateColumns: `repeat(${cols}, ${tw}px)`, gap, width: w, height: h}}>
      {Array.from({length: cols * rows}, (_, i) => (
        <div key={i} style={at === undefined ? undefined : popIn(f, at + i * stagger)}>
          <div style={{width: tw, height: th, borderRadius: Math.min(10, th * 0.16), background: i === me ? C.accent : C.tint, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
            <LucideIcon name="user-round" size={Math.min(tw, th) * 0.82} color={i === me ? C.onAccent : C.textDim} />
          </div>
        </div>
      ))}
    </div>
  );
};
