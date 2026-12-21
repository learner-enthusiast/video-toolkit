// The shape every brand theme has. Values: brand1.ts … brand4.ts (docs: /brand.md, /brands/).
export type Theme = {
  /** page + grid card background */
  bg: string;
  /** card fill */
  surface: string;
  /** main text */
  text: string;
  /** dim text, "bad", disabled */
  textDim: string;
  /** 2 px card/pill border */
  border: string;
  /** grid lines / dots */
  grid: string;
  /** the main accent */
  accent: string;
  /** focus / key-word accent */
  accent2: string;
  /** failure punch stamp only */
  alert: string;
  /** text on an accent fill */
  onAccent: string;
  /** dark fills: phone bodies, dark badges */
  inkFill: string;
  /** text on inkFill */
  onInk: string;
  /** punch-moment background */
  punchBg: string;
  /** text on punchBg */
  onPunch: string;
  /** card header strips */
  paper: string;
  /** greyed-out card fill */
  mute: string;
  /** bar tracks, removed diff lines */
  fill: string;
  /** dim pill background */
  tint: string;
  /** placeholder lines, window dots */
  track: string;
  /** pale accent (hatch stripes) */
  accentSoft: string;
  /** panels on a punch scene */
  darkPanel: string;
  /** idle bar / breaker body */
  barBg: string;
  /** dead-time hatch, dark stripe */
  hatch: string;
  /** dead-time hatch, light stripe */
  hatchLight: string;
  /** washer drum glass */
  drum: string;
  /** every second item beside accent */
  accentMid: string;
  /** cut-off chip stripes */
  stripe: string;
  /** colour a live shape fades to */
  fade: string;
  /** dim mono text on punchBg */
  dimOnPunch: string;
  /** a shape that has gone or left, on punchBg (dim, still visible) */
  fadeOnPunch: string;
  /** phone edge on a dark scene */
  phoneEdge: string;
  /** chat bubble on a dark scene */
  bubblePunch: string;
  /** tile behind a logo that would vanish on a dark card */
  logoTile: string;
  /** second stop of the big-number gradient (the first is accent) */
  gradientEnd: string;
  /** diagram edges, axes, rails and outlines that must stay visible */
  line: string;
  /** text that was left at the browser default */
  plain: string;
  /** the one shadow */
  shadow: string;
  /** page pattern drawn by gridBg() */
  gridStyle: 'lines' | 'lines-scanlines' | 'dots';
  /** headline family: serif = Instrument Serif Italic, inter = Inter 800 */
  headlineFont: 'serif' | 'inter';
  /** how an accent-highlight word is drawn (brands/, Captions): an accent2 block, or accent-coloured text */
  captionHl: 'block' | 'text';
  /** Caption overrides. Colour applies to the block or glyphs according to captionHl. */
  captionPop?: {scale?: number; color?: string; style?: 'spring' | 'ease'};
  /** the hook frame (pipeline/hook.md): a theme card on the page, or the red room (punchBg page, hookSurface box) */
  hookStyle: 'card' | 'redroom';
  /** "good" marks (ticks, success text): never the accent where the accent is red */
  good: string;
  /** text or tick on a `good` fill */
  onGood: string;
  /** an accent chip or bar that carries small text */
  accentFill: string;
  /** accent text and marks on punchBg / darkPanel */
  accentOnPunch: string;
  /** accent2 (focus) text on punchBg / darkPanel */
  accent2OnPunch: string;
  /** terminal card body */
  termBg: string;
  /** hook headline box fill */
  hookSurface: string;
  /** hook headline text */
  hookText: string;
  /** block behind the hook's accent phrase (captionHl 'block' or the red room) */
  hookHlBg: string;
  /** text on hookHlBg (or the accent phrase's colour with captionHl 'text') */
  hookHlText: string;
};
