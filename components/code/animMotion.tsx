// The motion helpers that need @remotion packages (pipeline/motion.md): shape morph and motion blur. They sit beside
// anim.ts, not in it, because older projects share this folder and don't have these packages installed.
// Needs @remotion/paths and @remotion/motion-blur (tools/scaffold_remotion.py adds them).
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {CameraMotionBlur} from '@remotion/motion-blur';
import {interpolatePath} from '@remotion/paths';
import {ease} from './anim';

/** the SVG path `d` at frame f, morphing fromPath -> toPath over `dur` frames from cue frame `at`, ease-in-out */
export const morph = (f: number, at: number, fromPath: string, toPath: string, dur = 18) => {
  const p = ease(f, at, at + dur);
  if (p <= 0) return fromPath;
  if (p >= 1) return toPath;
  return interpolatePath(p, fromPath, toPath);
};

export type FastMoveProps = {
  /** frame windows [from, to] where something moves fast (a whip, a big camera move) */
  windows: [number, number][];
  samples?: number;
  shutterAngle?: number;
  children: React.ReactNode;
};

/**
 * Motion blur only while something moves fast; plain rendering otherwise (blur costs `samples` renders per frame).
 * Wrap stateless DOM/SVG layers only: never OffthreadVideo (it decodes every sample) and never MapWorld
 * (every sample would start its own WebGL map).
 */
export const FastMove: React.FC<FastMoveProps> = ({windows, samples = 8, shutterAngle = 180, children}) => {
  const f = useCurrentFrame();
  if (!windows.some(([a, b]) => f >= a && f <= b)) return <>{children}</>;
  return (
    <CameraMotionBlur samples={samples} shutterAngle={shutterAngle}>
      {children}
    </CameraMotionBlur>
  );
};
