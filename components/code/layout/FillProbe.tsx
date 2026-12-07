// Spec: pipeline/fill-check.md (box checks). Components mark what must be read with fillBox(); during a fill-check
// probe the real on-screen rects (camera and scale transforms included) are logged. Silent in every other render.
import {useLayoutEffect} from 'react';
import {useCurrentFrame} from 'remotion';

declare const process: {env: Record<string, string | undefined>};

/** roles a box can carry. Extras (badge, stamp, pill, sticker) must name their own `src`; the rest inherit the beat. */
export type FillRole = 'key' | 'payoff' | 'chrome' | 'card' | 'capture' | 'pill' | 'badge' | 'stamp' | 'sticker' | 'text' | 'logo' | 'facecam';
export const EXTRAS: FillRole[] = ['badge', 'stamp', 'pill', 'sticker'];

/**
 * spread onto an element: `key` = must not sit in the caption band; `payoff` = must also be in view at its cue;
 * `chrome` = a card, headline or panel whose geometry is linted (tools/qa/geometry.py). `parent` = the chrome id
 * it sits in, when that isn't a DOM ancestor; `hug` = shrink-wrapped, so centred but not edge-aligned; `slot` = an
 * undrawn layout rect: what is in it may fill it, without the bottom gap a card owes. Other roles (pipeline/fill-check.md):
 * bounds, overlap and text size. `src` = the cue id (B07) or Creative-take id (CT3) an extra comes from; `file` = a
 * capture's image (work/captures.json); `pan` = a capture being panned, which may run past the frame edge.
 */
export const fillBox = (kind: FillRole, id: string, {parent, hug, slot, src, file, pan}: {parent?: string; hug?: boolean; slot?: boolean; src?: string; file?: string; pan?: boolean} = {}) => ({
  'data-fill': kind,
  'data-fill-id': id,
  'data-fill-in': parent,
  'data-fill-hug': hug ? '1' : undefined,
  'data-fill-slot': slot ? '1' : undefined,
  'data-fill-src': src,
  'data-fill-file': file,
  'data-fill-pan': pan ? '1' : undefined,
});

/** smallest rendered text inside an element, in composition px (font size x on-screen scale); null = no text */
const minFontPx = (el: Element): number | null => {
  let min: number | null = null;
  const seen = new Set<Element>();
  const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n && seen.size < 200; n = walker.nextNode()) {
    const host = n.parentElement;
    if (!host || seen.has(host) || !(n.textContent ?? '').trim()) continue;
    seen.add(host);
    const s = getComputedStyle(host);
    if (s.visibility === 'hidden' || s.display === 'none') continue;
    const h = (host as HTMLElement).offsetHeight;
    const k = h > 0 ? host.getBoundingClientRect().height / h : 1;
    const px = Math.round(parseFloat(s.fontSize) * k);
    if (px > 0 && (min === null || px < min)) min = px;
  }
  return min;
};

const shownOpacity = (el: Element | null): number => {
  let o = 1;
  for (let e = el; e; e = e.parentElement) {
    const s = getComputedStyle(e);
    if (s.visibility === 'hidden' || s.display === 'none') return 0;
    o *= Number(s.opacity);
  }
  return o;
};

/** the composition's top left in the viewport: the render page parks it in a fixed container far off the origin */
const originOf = (el: Element) => {
  for (let e: Element | null = el; e; e = e.parentElement) {
    if (getComputedStyle(e).position === 'fixed') return e.getBoundingClientRect();
  }
  return {x: 0, y: 0};
};

const probing = () => {
  try {
    return process.env.REMOTION_FILL_PROBE === '1';
  } catch {
    return false;
  }
};

export const FillProbe: React.FC = () => {
  const frame = useCurrentFrame();
  useLayoutEffect(() => {
    if (!probing()) return;
    // client rects minus the composition's origin = composition px
    const boxes = Array.from(document.querySelectorAll('[data-fill]')).map((el) => {
      const r = el.getBoundingClientRect();
      const o = originOf(el);
      const parent = el.getAttribute('data-fill-in') ?? el.parentElement?.closest('[data-fill="chrome"]')?.getAttribute('data-fill-id') ?? null;
      const anc: string[] = [];
      for (let e = el.parentElement?.closest('[data-fill]'); e; e = e.parentElement?.closest('[data-fill]')) anc.push(e.getAttribute('data-fill-id') ?? '');
      return {kind: el.getAttribute('data-fill'), id: el.getAttribute('data-fill-id'), parent, hug: el.hasAttribute('data-fill-hug'), slot: el.hasAttribute('data-fill-slot'), src: el.getAttribute('data-fill-src'), file: el.getAttribute('data-fill-file'), pan: el.hasAttribute('data-fill-pan'), anc, font: minFontPx(el), x: Math.round(r.x - o.x), y: Math.round(r.y - o.y), w: Math.round(r.width), h: Math.round(r.height), opacity: Math.round(shownOpacity(el) * 100) / 100};
    });
    console.log(`FILLBOX ${JSON.stringify({frame, boxes})}`);
  });
  return null;
};
