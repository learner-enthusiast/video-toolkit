// Spec: components/specs/StickFigure.md · a stick figure acting out an idea. Needs the stick engine in
// src/stickman/ (scaffold --stickman; downloaded, MIT: skills-remote.json). Nothing here ever holds still.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, inter} from '../theme';
import {life} from '../anim';
import {LucideIcon} from '../LucideIcon/LucideIcon';
import {Figure, STAND, addPose, idle, solve, type Joints, type Pose} from '../../stickman/stick';

const TAU = Math.PI * 2;
/** on a punch scene (`dark`) the drawing is onPunch with darkPanel fills; on the page it is the text colour */
const inks = (dark?: boolean) => ({
  ink: dark ? C.onPunch : C.text,
  panel: dark ? C.darkPanel : C.surface,
  face: dark ? C.inkFill : C.bg,
  cloud: dark ? C.onPunch : C.track,
});

const Eyes: React.FC<{j: Joints; closed?: boolean; color: string}> = ({j, closed, color}) => {
  const [x, y] = j.headC;
  const k = j.headR / 51.6; // 1 at the sleeper's scale
  return closed ? (
    <g stroke={color} strokeWidth={5 * k} strokeLinecap="round" fill="none">
      <path d={`M ${x - 22 * k} ${y - 12 * k} q ${9 * k} ${10 * k} ${18 * k} 0`} />
      <path d={`M ${x + 8 * k} ${y - 14 * k} q ${9 * k} ${10 * k} ${18 * k} 0`} />
    </g>
  ) : (
    <g fill={color}>
      <ellipse cx={x - 14 * k} cy={y - 8 * k} rx={6 * k} ry={9 * k} />
      <ellipse cx={x + 16 * k} cy={y - 8 * k} rx={6 * k} ry={9 * k} />
    </g>
  );
};

/** One posed, breathing figure, inside the caller's <svg>. (x, y) is the hip; feet sit about 92 * scale below. */
export const StickFigure: React.FC<{
  x: number;
  y: number;
  pose?: Partial<Pose>;
  scale?: number;
  facing?: 1 | -1;
  face?: 'none' | 'eyes' | 'closed';
  dark?: boolean;
  seed?: number;
  /** held objects and marks, placed from the joints */
  children?: (j: Joints) => React.ReactNode;
}> = ({x, y, pose, scale = 2, facing = 1, face = 'eyes', dark, seed = 0, children}) => {
  const f = useCurrentFrame();
  const t = inks(dark);
  const live = addPose({...STAND, ...pose, x, y: pose?.y === undefined ? y : y + pose.y - STAND.y}, idle(f, seed));
  return (
    <Figure pose={live} color={t.ink} scale={scale} facing={facing} face="none">
      {(j) => (
        <>
          {face !== 'none' && <Eyes j={j} closed={face === 'closed'} color={t.face} />}
          {children?.(j)}
        </>
      )}
    </Figure>
  );
};

const SCALE = 2.15;
export type DreamRect = {x: number; y: number; w: number; h: number};
/** the default content rect of the thought bubble inside a w-wide sleeper */
export const dreamBubble = (w: number): DreamRect => ({x: w - 500, y: 118, w: 440, h: 96});

/** A figure asleep in bed, dreaming: breathing, rising Z's, a thought cloud whose content is `children`.
 * Laid out for w 900-960, h 520 or more; the cloud overhangs w by about 22 px. */
export const StickSleeper: React.FC<{
  w: number;
  h: number;
  bubble?: DreamRect;
  at?: number;
  out?: number;
  dark?: boolean;
  /** what the figure dreams about, drawn in the bubble rect (it bobs with the cloud) */
  children?: React.ReactNode;
}> = ({w, h, bubble, at = -30, out, dark, children}) => {
  const f = useCurrentFrame();
  const t = inks(dark);
  const breath = Math.sin((f / 66) * TAU); // -1 out .. 1 in, one breath every 2.2 s
  const bed = h - 40;
  // lying on the back: rot -90 puts the head to the left and the legs to the right
  const pose: Pose = {...STAND, x: 350, y: bed - 28 - 5 * breath, rot: -90, lean: -3 - 2 * breath, head: -4 - 2 * breath,
    la1: 8, la2: 6, ra1: 30, ra2: -46 + 3 * breath, ll1: 0, ll2: 0, rl1: 9 + breath, rl2: -18 - 2 * breath};
  const j = solve(pose, SCALE);
  const [hx, hy] = j.headC;
  const R = j.headR;
  const b = bubble ?? dreamBubble(w);
  const bob = 7 * Math.sin((f / 90) * TAU);
  const sx = b.x - 40, sy = b.y - 36, sw = b.w + 80, sh = b.h + 72;
  const puff = (cx: number, cy: number, r: number, k: number) => <circle cx={cx} cy={cy + 3 * Math.sin((f / 54) * TAU + k)} r={r * (1 + 0.08 * Math.sin((f / 45) * TAU + k * 2))} fill={t.cloud} />;
  const blanketTop = bed - 92 - 13 * breath;
  return (
    <div style={{position: 'relative', width: w, height: h, opacity: life(f, at, out)}}>
      <svg width={w} height={h} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
        {/* bed and pillow */}
        <rect x={18} y={bed} width={w - 36} height={30} rx={15} fill={t.panel} stroke={t.ink} strokeWidth={5} />
        <path d={`M 52 ${bed + 30} v 24 M ${w - 52} ${bed + 30} v 24`} stroke={t.ink} strokeWidth={8} strokeLinecap="round" />
        <ellipse cx={hx - 4} cy={bed - 12 + 2 * breath} rx={92} ry={26 - 3 * breath} fill={t.panel} stroke={t.ink} strokeWidth={5} />
        <Figure pose={pose} color={t.ink} scale={SCALE} face="none">
          {() => (
            <>
              <Eyes j={j} closed color={t.face} />
              <ellipse cx={hx + 6} cy={hy + 14} rx={6} ry={4 + 3 * Math.max(0, breath)} fill={t.face} />
            </>
          )}
        </Figure>
        {/* blanket: rises and falls with the breath */}
        <path d={`M ${j.neck[0] + 34} ${bed + 2} C ${j.neck[0] + 40} ${blanketTop - 6}, ${j.hip[0] - 40} ${blanketTop - 4}, ${j.hip[0] + 40} ${blanketTop + 24} C ${j.hip[0] + 100} ${blanketTop + 2}, ${j.rFoot[0] - 80} ${blanketTop + 20}, ${j.rFoot[0] - 24} ${bed + 2} Z`}
          fill={t.panel} stroke={t.ink} strokeWidth={7} strokeLinejoin="round" />
        {/* one arm rests on top of the blanket and rides the breath */}
        <polyline points={[j.neck, j.rElbow, j.rHand].map((p) => p.join(',')).join(' ')} fill="none" stroke={t.ink} strokeWidth={12 * SCALE} strokeLinecap="round" strokeLinejoin="round" />
        {/* thought trail from the head to the bubble */}
        {puff(hx + R + 24, hy - R - 22, 11, 0)}
        {puff(hx + R + 78, hy - R - 66, 19, 1)}
        {puff(sx - 8, sy + sh - 2, 27, 2)}
        {/* the bubble: a cloud around the content */}
        <g transform={`translate(0 ${bob})`}>
          {[[0.1, 0.12, 52], [0.34, -0.02, 66], [0.62, -0.01, 70], [0.88, 0.14, 56], [0.99, 0.6, 52], [0.84, 0.95, 54], [0.55, 1.02, 64], [0.27, 0.98, 58], [0.03, 0.68, 54]].map(([px, py, r], i) => (
            <circle key={i} cx={sx + sw * px} cy={sy + sh * py} r={r * 0.8 * (1 + 0.05 * Math.sin((f / 60) * TAU + i * 1.7))} fill={t.cloud} />
          ))}
          <rect x={sx} y={sy} width={sw} height={sh} rx={60} fill={t.cloud} />
        </g>
        {/* stars twinkling under the bubble */}
        {[[w - 250, h - 76, 14], [w - 170, h - 62, 9], [w - 30, h - 84, 13]].map(([x, y, r], i) => {
          const k = 0.55 + 0.45 * Math.sin((f / 36) * TAU + i * 1.9);
          return <path key={i} transform={`translate(${x} ${y - ((f * 0.12 + i * 5) % 18)}) scale(${0.65 + 0.45 * k}) rotate(${f * 0.5 + i * 30})`} d={`M0 ${-r} Q0 0 ${r} 0 Q0 0 0 ${r} Q0 0 ${-r} 0 Q0 0 0 ${-r}Z`} fill={t.ink} opacity={0.35 + 0.65 * k} />;
        })}
      </svg>
      <div style={{position: 'absolute', left: w - 128, top: h - 112 + 5 * Math.sin((f / 80) * TAU), transform: `rotate(${8 * Math.sin((f / 100) * TAU)}deg)`}}>
        <LucideIcon name="moon" size={66} color={t.ink} stroke={2.4} />
      </div>
      {/* Z z z: three letters on one rising loop, already mid-flight at frame 0 */}
      {[0, 1, 2].map((k) => {
        const p = ((f + 14 + k * 20) % 60) / 60;
        const rise = 0.5 - 0.5 * Math.cos(Math.PI * p);
        const o = Math.min(1, p * 5, (1 - p) * 3.5);
        return <div key={k} style={{position: 'absolute', left: hx - 40 - 54 * rise + 20 * Math.sin(p * TAU), top: hy - R - 52 - 190 * rise, fontFamily: inter, fontWeight: 900, fontSize: 38 + 40 * rise, lineHeight: 1, color: t.ink, opacity: o, transform: `rotate(${-14 + 22 * Math.sin(p * TAU)}deg)`}}>{k === 0 ? 'Z' : 'z'}</div>;
      })}
      {children && <div style={{position: 'absolute', left: b.x, top: b.y + bob, width: b.w, height: b.h}}>{children}</div>}
    </div>
  );
};
