// Vendored from Remocn/remocn @ f6aee74 (MIT), registry `whip-pan`. Local changes: ./README.md. Spec: components/specs/WhipPan.md.
import type {TransitionPresentation, TransitionPresentationComponentProps} from '@remotion/transitions';
import React from 'react';
import {AbsoluteFill, Easing, interpolate} from 'remotion';

const clampOpts = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};

export type WhipPanProps = {direction?: 'left' | 'right' | 'up' | 'down'; blur?: number};

const WhipPanPresentation: React.FC<TransitionPresentationComponentProps<WhipPanProps>> = ({
  children,
  presentationProgress: p,
  presentationDirection,
  passedProps,
}) => {
  const {direction = 'left', blur = 24} = passedProps;
  const entering = presentationDirection === 'entering';
  const travel = interpolate(p, [0, 1], [0, 1], {...clampOpts, easing: Easing.bezier(0.7, 0, 0.2, 1)});
  const velocity = Math.sin(Math.PI * travel);
  const axis: 'x' | 'y' = direction === 'left' || direction === 'right' ? 'x' : 'y';
  const sign = direction === 'left' || direction === 'up' ? -1 : 1;
  const offset = entering ? (travel - 1) * 110 * sign : travel * 110 * sign;
  const stretch = 1 + velocity * 0.12;
  const style: React.CSSProperties = {
    translate: axis === 'x' ? `${offset}%` : `0 ${offset}%`,
    scale: axis === 'x' ? `${stretch} 1` : `1 ${stretch}`,
    filter: velocity > 0.001 ? `blur(${velocity * blur}px)` : undefined,
  };
  return <AbsoluteFill style={style}>{children}</AbsoluteFill>;
};

export const whipPan = (props: WhipPanProps = {}): TransitionPresentation<WhipPanProps> => ({component: WhipPanPresentation, props});
