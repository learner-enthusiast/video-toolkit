// 9:16 platform safe zone for the hook headline and every burned-in caption. Rule and sources: pipeline/hook.md.
export const SAFE = {x0: 65, y0: 288, x1: 888, y1: 1248, notchY: 1152, notchX1: 853} as const;
/** captions: centred on the frame, narrow enough to clear both right-hand limits */
export const CAPTION_BOX = {cx: 540, maxW: 620, headAboveY: 440, fullY: 1185} as const;
