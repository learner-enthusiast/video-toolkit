// Ours: plays one transition presentation at a cue frame between two cue-driven scenes. Spec: components/specs/Transit.md.
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import type {TransitionPresentation} from '@remotion/transitions';
import {gridBg} from '../../theme';

export type TransitProps<P extends Record<string, unknown>> = {
  /** cue frame where the transition starts */
  at: number;
  /** length in frames */
  dur?: number;
  presentation: TransitionPresentation<P>;
  from: React.ReactNode;
  to: React.ReactNode;
  /** what shows through the gaps while the scenes move (default: the brand's page) */
  background?: React.CSSProperties;
};

const noop = () => undefined;

/**
 * `from` alone before `at`, both through the presentation until `at + dur`, then `to` alone. Both keep seeing the real
 * frame, so their own word cues still fire. The clock is the frame count; each presentation eases its own motion.
 * The wrappers come and go, so the scenes must be stateless (no OffthreadVideo, no MapWorld).
 */
export const Transit = <P extends Record<string, unknown>>({at, dur = 14, presentation, from, to, background = gridBg()}: TransitProps<P>) => {
  const f = useCurrentFrame();
  if (f < at) return <AbsoluteFill>{from}</AbsoluteFill>;
  if (f >= at + dur) return <AbsoluteFill>{to}</AbsoluteFill>;
  const p = (f - at + 1) / (dur + 1);
  const Presentation = presentation.component as React.FC<Record<string, unknown>>;
  const shared = {
    presentationProgress: p,
    passedProps: presentation.props,
    presentationDurationInFrames: dur,
    onElementImage: noop,
    onUnmount: noop,
    bothEnteringAndExiting: false,
  };
  return (
    <AbsoluteFill style={{...background, isolation: 'isolate'}}>
      <Presentation {...shared} presentationDirection="exiting">
        {from}
      </Presentation>
      <Presentation {...shared} presentationDirection="entering">
        {to}
      </Presentation>
    </AbsoluteFill>
  );
};
