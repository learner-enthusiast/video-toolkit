// The talking-head picture of the cut, at the cut's speed (pipeline/composition.md). Scaffolded into src/lib/.
// timeline.json (tools/captions/build_timeline.py) carries the speed `k` and the segments in source frames, so a
// 1.05x cut plays at 1.05x here: never re-write this per video (a 1x head drifts out of lip sync, autopilot #14).
// Framing (punch-ins, face crops, SPLIT boxes) stays in the scene: wrap <HeadVideo /> in it.
import React from 'react';
import {Freeze, OffthreadVideo, Sequence, staticFile} from 'remotion';
import timeline from '../../public/data/timeline.json';

export type HeadSegment = {srcIn: number; srcOut: number; from: number; to: number; hold?: boolean};
export type HeadTimeline = {k: number; total: number; segments: HeadSegment[]};

const TL = timeline as unknown as HeadTimeline;
/** OffthreadVideo shows the picture about a frame late (pipeline/qa.md) */
export const PICTURE_LEAD = 1;

/** The source frame (of the graded main.mp4) shown at output frame `f`: the same map the cut's audio uses. */
export const sourceFrameAt = (f: number, tl: HeadTimeline = TL): number => {
  const segs = tl.segments;
  if (!segs.length) throw new Error('HeadVideo: timeline.json has no segments');
  const last = segs[segs.length - 1];
  if (f >= last.to) return last.srcOut - 1;                 // the end card holds the out-point frame
  const s = segs.find((x) => f >= x.from && f < x.to) ?? segs[0];
  return s.hold ? s.srcIn : s.srcIn + Math.max(0, f - s.from) * tl.k;
};

const full: React.CSSProperties = {width: '100%', height: '100%'};

/**
 * The cut's picture, full size (1080x1920 for a 9:16 source): one Sequence per segment at playbackRate `k`,
 * holds frozen, and the out-point frame held to the end. Muted: the voice comes from the offline mix.
 */
export const HeadVideo: React.FC<{src?: string; tl?: HeadTimeline; style?: React.CSSProperties}> = ({src = 'main.mp4', tl = TL, style}) => {
  const last = tl.segments[tl.segments.length - 1];
  const clip = (at: number) => (
    <OffthreadVideo src={staticFile(src)} trimBefore={Math.max(0, Math.round(at) + PICTURE_LEAD)} playbackRate={tl.k} muted style={{...full, ...style}} />
  );
  return (
    <>
      {tl.segments.map((s, i) => (
        <Sequence key={i} from={s.from} durationInFrames={s.to - s.from} layout="none">
          {s.hold ? <Freeze frame={0}>{clip(s.srcIn)}</Freeze> : clip(s.srcIn)}
        </Sequence>
      ))}
      <Sequence from={last.to} durationInFrames={Math.max(1, tl.total - last.to)} layout="none">
        <Freeze frame={0}>{clip(last.srcOut - 1)}</Freeze>
      </Sequence>
    </>
  );
};
