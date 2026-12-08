// Spec: components/specs/SeriesTag.md · the `<Series> · #N` badge shown while the series tag is spoken.
// It is a TagPop (one pill for the whole library), with the series' number in the accent and a caption-safe place.
import React from 'react';
import {C} from '../theme';
import {TagPop} from '../Tag/Tag';

export type SeriesTagProps = {
  series: string;
  episode: number;
  /** the first spoken word of the series tag */
  at: number;
  /** shortly after its last word */
  out: number;
  /** top-left corner, screen px. Default: inside the platform safe zone (pipeline/hook.md) */
  x?: number;
  y?: number;
  size?: number;
};

export const SeriesTag: React.FC<SeriesTagProps> = ({series, episode, at, out, x = 72, y = 300, size = 34}) => (
  // src: the house opener asks for this badge, so it is never an uncued extra
  <TagPop src="house:series-tag" qaId="series-tag" x={x} y={y} at={at} out={out} size={size} label={<span>{series} · <span style={{color: C.accent}}>#{episode}</span></span>} />
);
