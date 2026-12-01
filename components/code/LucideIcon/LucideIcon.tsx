// Spec: components/specs/LucideIcon.md. The one generic icon set (Lucide, ISC; files and rows in icons/ui/).
// icons.json is the inner SVG of those files, so an icon takes brand colours. A new icon: add the file and row, then its entry.
import React from 'react';
import {C} from '../theme';
import ICONS from './icons.json';

export type LucideName = keyof typeof ICONS;
export const LucideIcon: React.FC<{name: LucideName; size: number; color?: string; stroke?: number; style?: React.CSSProperties}> = ({name, size, color = C.text, stroke = 2, style}) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth={stroke} strokeLinecap="round" strokeLinejoin="round" style={{display: 'block', ...style}} dangerouslySetInnerHTML={{__html: ICONS[name]}} />
);

/** Lucide `wifi`, one path per bar: `bars` 3 = full, 1 = dot + inner arc; a fraction fades a bar smoothly (a drain) */
export const WifiBars: React.FC<{bars: number; size?: number; color?: string}> = ({bars, size = 120, color = C.accent}) => {
  const arcs: [string, number][] = [['M2 8.82a15 15 0 0 1 20 0', 3], ['M5 12.859a10 10 0 0 1 14 0', 2], ['M8.5 16.429a5 5 0 0 1 7 0', 1]];
  return (
    <svg width={size} height={size * 0.8} viewBox="0 2.5 24 19.5" fill="none" strokeWidth={2.4} strokeLinecap="round">
      {arcs.map(([d, n]) => (
        <g key={n}><path d={d} stroke={C.line} opacity={0.25} /><path d={d} stroke={color} opacity={Math.max(0, Math.min(1, bars - n + 1))} /></g>
      ))}
      <path d="M12 20h.01" stroke={bars > 0 ? color : C.textDim} strokeWidth={3} />
    </svg>
  );
};
