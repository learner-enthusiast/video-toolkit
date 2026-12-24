// Spec: components/specs/ProgressMascot.md
// Progress-bar mascot: a rocket snail crawling along the bottom edge, above every layer.
import React, {useEffect, useState} from 'react';
import {
  AbsoluteFill, Easing, continueRender, delayRender, interpolate, random, staticFile, useCurrentFrame, useVideoConfig,
} from 'remotion';
import {T} from '../theme';

const ICON = 'icons/ui/snail-rocket.svg';
const VIEW = '-36 -22 74 46'; // the icon file's viewBox
const ICON_ACCENT = /#E4572E/gi; // shell and rocket trim in the file, swapped for the brand accent
const NOZZLE = '-15 -13'; // where the flame leaves the rocket, in viewBox units

/** REMOTION_MASCOT=off in work/remotion/.env switches it off for a whole video */
const enabled = () => {
  try {
    return String(process.env.REMOTION_MASCOT ?? '').trim().toLowerCase() !== 'off';
  } catch {
    return true;
  }
};

/** the drawing inside <svg>, without the file's metadata */
const artwork = (svg: string) => {
  const body = /<svg[^>]*>([\s\S]*)<\/svg>/.exec(svg)?.[1].replace(/<metadata>[\s\S]*<\/metadata>/, '');
  if (!body || !body.includes('id="flame"')) throw new Error(`${ICON}: no element with id="flame"`);
  return body;
};

export const ProgressMascot: React.FC<{
  width?: number;
  /** gap under the snail, px */
  bottom?: number;
  /** the flame grows over the last N seconds */
  finaleSec?: number;
}> = ({width = 130, bottom = 10, finaleSec = 2}) => {
  const frame = useCurrentFrame();
  const {fps, width: W, durationInFrames} = useVideoConfig();
  const [art, setArt] = useState<string | null>(null);
  const [handle] = useState(() => delayRender('ProgressMascot icon'));

  useEffect(() => {
    fetch(staticFile(ICON))
      .then((r) => {
        if (!r.ok) throw new Error(`${ICON}: HTTP ${r.status}`);
        return r.text();
      })
      .then((svg) => {
        setArt(artwork(svg));
        continueRender(handle);
      });
  }, [handle]);

  if (!art) return null;

  // Linear on purpose: the position is the progress bar.
  const x = (frame / durationInFrames) * (W - width);
  // one crawl stroke every 0.8 s: hop up and lean, never below the baseline
  const step = (frame / (0.8 * fps)) * Math.PI * 2;
  const hop = ((1 - Math.cos(step)) / 2) * 6;
  const lean = Math.sin(step) * 2.5;

  const finale = durationInFrames - finaleSec * fps;
  const grow = interpolate(frame, [finale, finale + 0.6 * fps], [0, 1], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic),
  });
  // flicker: a new length and height every 2 frames, seeded so every render matches
  const beat = Math.floor(frame / 2);
  const sx = (0.75 + random(`flame-x-${beat}`) * 0.5) * (1 + grow * 1.4);
  const sy = (0.8 + random(`flame-y-${beat}`) * 0.4) * (1 + grow * 0.9);
  const [nx, ny] = NOZZLE.split(' ').map(Number);
  const html = art
    .replace(ICON_ACCENT, T.accent)
    .replace('id="flame"', `id="flame" transform="translate(${nx} ${ny}) scale(${sx} ${sy}) translate(${-nx} ${-ny})"`);
  const height = (width * 46) / 74;

  return (
    <AbsoluteFill style={{pointerEvents: 'none', zIndex: 2147483647}}>
      <svg viewBox={VIEW} width={width} height={height} dangerouslySetInnerHTML={{__html: html}}
        style={{position: 'absolute', left: x, bottom: bottom + hop, overflow: 'visible',
          transform: `rotate(${lean}deg)`}} />
    </AbsoluteFill>
  );
};

/**
 * A composition with the mascot on top. Call it once at module level (`const Video = withMascot(Main)`), never inside a
 * component: a new type on every render remounts the whole video.
 */
export function withMascot<P extends object>(Video: React.ComponentType<P>): React.FC<P> {
  return (props) => (
    <AbsoluteFill>
      <Video {...props} />
      {enabled() ? <ProgressMascot /> : null}
    </AbsoluteFill>
  );
}
