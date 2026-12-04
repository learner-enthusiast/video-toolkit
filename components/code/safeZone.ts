// 9:16 platform safe zones for the hook headline and every burned-in caption. Rule and sources: pipeline/hook.md.
// Chrome is always centred on x 540. The right rails limit readable content by zone, not the whole frame.
export const SAFE = {x0: 65, y0: 288, x1: 1015, y1: 1248, railY: 1100, railX1: 888, notchY: 1152, notchX1: 853} as const;
/** the right-most readable x of content whose bottom edge is at y1 */
export const rightLimit = (y1: number) => (y1 > SAFE.notchY ? SAFE.notchX1 : y1 > SAFE.railY ? SAFE.railX1 : SAFE.x1);
/** the widest box centred on 540 that stays readable down to y1: it shrinks on both sides, never shifts left */
export const centredBox = (y1: number) => {
  const half = Math.min(540 - SAFE.x0, rightLimit(y1) - 540);
  return {x: 540 - half, w: 2 * half};
};
/** captions: centred on the frame, narrow enough to clear both right-hand limits */
export const CAPTION_BOX = {cx: 540, maxW: 620, headAboveY: 440, fullY: 1185} as const;
