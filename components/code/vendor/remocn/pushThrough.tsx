// Vendored from Remocn/remocn @ f6aee74 (MIT), registry `push-through`. Local changes: ./README.md. Spec: components/specs/PushThrough.md.
import type {TransitionPresentation, TransitionPresentationComponentProps} from '@remotion/transitions';
import React from 'react';
import {AbsoluteFill, Easing, interpolate} from 'remotion';

const clampOpts = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};
const inOut = Easing.bezier(0.42, 0, 0.58, 1);

export type PushThroughProps = {zoom?: number; blur?: number; /** point the camera dives into, CSS transform-origin */ origin?: string};

const PushThroughPresentation: React.FC<TransitionPresentationComponentProps<PushThroughProps>> = ({
  children,
  presentationProgress: p,
  presentationDirection,
  passedProps,
}) => {
  const {zoom = 2.4, blur = 14, origin = '50% 50%'} = passedProps;
  if (presentationDirection === 'exiting') {
    const k = interpolate(p, [0, 0.65], [1, zoom], {...clampOpts, easing: Easing.in(Easing.cubic)});
    const b = interpolate(p, [0.15, 0.6], [0, blur], {...clampOpts, easing: inOut});
    return (
      <AbsoluteFill
        style={{
          opacity: interpolate(p, [0.4, 0.62], [1, 0], {...clampOpts, easing: inOut}),
          transform: `scale(${k})`,
          transformOrigin: origin,
          filter: b > 0.01 ? `blur(${b}px)` : undefined,
        }}
      >
        {children}
      </AbsoluteFill>
    );
  }
  const b = interpolate(p, [0.3, 0.75], [blur * 0.7, 0], {...clampOpts, easing: inOut});
  return (
    <AbsoluteFill
      style={{
        opacity: interpolate(p, [0.3, 0.5], [0, 1], {...clampOpts, easing: inOut}),
        transform: `scale(${interpolate(p, [0.3, 0.88, 1], [0.68, 1.02, 1], {...clampOpts, easing: Easing.out(Easing.cubic)})})`,
        filter: b > 0.01 ? `blur(${b}px)` : undefined,
      }}
    >
      {children}
    </AbsoluteFill>
  );
};

export const pushThrough = (props: PushThroughProps = {}): TransitionPresentation<PushThroughProps> => ({component: PushThroughPresentation, props});
