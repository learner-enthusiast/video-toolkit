// Spec: components/specs/BoxLayout.md. Real text widths for layout/column.ts. Call it only after the brand font
// has loaded: validateFontIsLoaded throws instead of measuring a fallback font.
import {fitText, measureText} from '@remotion/layout-utils';

export type FontSpec = {fontFamily: string; fontWeight?: number; fontStyle?: 'italic' | 'normal'};

const props = ({fontFamily, fontWeight, fontStyle}: FontSpec) => ({
  fontFamily,
  fontWeight: fontWeight ?? 400,
  additionalStyles: {fontStyle: fontStyle ?? 'normal'},
  validateFontIsLoaded: true,
});

/** width of one line at `fontSize` (default 100, what fitHeadline wants) */
export const lineWidth = (text: string, font: FontSpec, fontSize = 100) => measureText({text, fontSize, ...props(font)}).width;

/** one line fitted to `maxW`: its size and measured block */
export const measureBlock = (text: string, font: FontSpec, maxW: number) => {
  const {fontSize} = fitText({text, withinWidth: maxW, ...props(font)});
  const px = Math.floor(fontSize);
  const {width, height} = measureText({text, fontSize: px, ...props(font)});
  return {fontPx: px, w: width, h: height};
};
