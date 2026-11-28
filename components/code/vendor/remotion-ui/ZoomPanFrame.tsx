// Adapted from riaz37/remotion-ui @ 5d70320 (MIT), scenes/zoom-pan-frame. Local changes: ./README.md. Spec: components/specs/ZoomPanFrame.md.
import React from 'react';
import {Img, useCurrentFrame} from 'remotion';
import {camera} from '../../anim';
import {BORDER, C, R, SHADOW} from '../../theme';

export type FocalStop = {
  /** cue frame where the move towards this stop starts; ignored on the first */
  at: number;
  /** focus point as a share of the image, 0..1 */
  x?: number;
  y?: number;
  /** zoom; 1 = the whole image width fills the frame */
  scale?: number;
  /** move length in frames */
  dur?: number;
};

export type ZoomPanFrameProps = {
  src: string;
  /** the still's own pixel size */
  imgW: number;
  imgH: number;
  /** the frame on screen */
  w: number;
  h: number;
  stops: FocalStop[];
  /** drawn in image pixels on top of the still (highlights), moving with the camera */
  children?: React.ReactNode;
  style?: React.CSSProperties;
};

/** A camera move across a still (an article screenshot), from one point of interest to the next. */
export const ZoomPanFrame: React.FC<ZoomPanFrameProps> = ({src, imgW, imgH, w, h, stops, children, style}) => {
  const f = useCurrentFrame();
  const base = w / imgW;
  // fill the opening stop's gaps (centre, whole width), so camera() starts from a real framing
  const keys = stops.map((s, i) => {
    const x = s.x ?? (i === 0 ? 0.5 : undefined);
    const y = s.y ?? (i === 0 ? 0.5 : undefined);
    const scale = s.scale ?? (i === 0 ? 1 : undefined);
    return {
      at: s.at,
      dur: s.dur,
      x: x === undefined ? undefined : x * imgW,
      y: y === undefined ? undefined : y * imgH,
      zoom: scale === undefined ? undefined : scale * base,
    };
  });
  const cam = camera(f, keys);
  const zoom = cam.zoom;
  // keep the still covering the frame: never show past its edges (centre it on an axis it can't cover)
  const clampAxis = (c: number, size: number, view: number) => {
    const half = view / zoom / 2;
    return size <= half * 2 ? size / 2 : Math.max(half, Math.min(size - half, c));
  };
  const cx = clampAxis(cam.x, imgW, w);
  const cy = clampAxis(cam.y, imgH, h);
  return (
    <div style={{width: w, height: h, overflow: 'hidden', position: 'relative', background: C.surface, border: BORDER, borderRadius: R, boxShadow: SHADOW, ...style}}>
      <div style={{position: 'absolute', left: 0, top: 0, width: imgW, height: imgH, transformOrigin: '0 0', transform: `translate(${w / 2 - cx * zoom}px, ${h / 2 - cy * zoom}px) scale(${zoom})`}}>
        <Img src={src} style={{width: imgW, height: imgH, display: 'block'}} />
        {children}
      </div>
    </div>
  );
};
