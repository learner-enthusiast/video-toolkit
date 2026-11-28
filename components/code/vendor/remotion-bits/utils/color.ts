// Vendored from av/remotion-bits @ de35fda (MIT), src/utils/color.ts. Local changes: ./README.md.
import { interpolateColors } from "remotion";
import type { EasingFunction } from "./interpolate";

export function interpolateColorKeyframes(
  colors: string[],
  progress: number,
  easingFn?: EasingFunction
): string {
  if (colors.length === 0) return "transparent";
  if (colors.length === 1) return colors[0];

  const clampedProgress = Math.min(Math.max(progress, 0), 1);

  const segments = colors.length - 1;
  const segmentProgress = clampedProgress * segments;
  const segmentIndex = Math.min(Math.floor(segmentProgress), segments - 1);
  const localProgress = segmentProgress - segmentIndex;

  const easedProgress = easingFn ? easingFn(localProgress) : localProgress;

  const fromColor = colors[segmentIndex];
  const toColor = colors[segmentIndex + 1];

  // toolkit: Remotion's RGB blend instead of culori's oklch
  return interpolateColors(easedProgress, [0, 1], [fromColor, toColor]);
}
