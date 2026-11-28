// The code card of CodeMorph (components/specs/CodeMorph.md): token-level morph between versions, line focus/dim,
// callouts that open their own gap under a line, and a sliding "current line" bar. Also the mini code in
// DataStructureCanvas. JetBrains Mono, never under 28 px on a 972 px card: wrap lines, don't shrink.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, inter, mono, accent2A} from '../../theme';
import {ease, popIn, sp} from '../../anim';
import {Logo} from '../../glyphs';
import {Badge, type LogoRef} from '../_base/bits';
import {layoutTokens, lineLength, lineRange, morphPlan, type HighlightedVersion, type LineTarget, type SyntaxRole, type Tok} from './codeLayout';

export type VersionKey = {id: string; at: number; dur?: number};
export type FocusKey = LineTarget & {at: number; until?: number};
export type CodeNote = LineTarget & {at: number; until?: number; text: string};
/** the line being executed now (DataStructureCanvas) */
export type LineKey = LineTarget & {at: number};

export type CodePaneProps = {
  /** highlighted versions, from tools/worlds/highlight_code.mjs */
  code: HighlightedVersion[];
  /** which version shows from which cue frame; the first is the opening one */
  versions: VersionKey[];
  focus?: FocusKey[];
  notes?: CodeNote[];
  current?: LineKey[];
  title?: string;
  logo?: LogoRef;
  tag?: string;
  width?: number;
  size?: number;
};

export const MIN_CODE_SIZE = 28;
export const CHAR_W = 0.6; // JetBrains Mono advance, in em
const PAD_X = 28;
const PAD_Y = 22;
const HEADER = 66;
const NOTE_GAP = 74;
export const MORPH_FRAMES = 26;

const lineHeight = (size: number) => Math.round(size * 1.55);

const roleStyle = (role: SyntaxRole): React.CSSProperties => {
  if (role === 'keyword') return {color: C.accent, fontWeight: 700};
  if (role === 'comment') return {color: C.textDim};
  if (role === 'string') return {color: C.text, opacity: 0.72};
  if (role === 'fn' || role === 'type') return {color: C.text, fontWeight: 700};
  if (role === 'number') return {color: C.accent2, fontWeight: 700};
  if (role === 'punct') return {color: C.text, opacity: 0.6};
  return {color: C.text};
};

/** the version showing at f, the one before it, and how far the morph is */
export const versionAt = (f: number, code: HighlightedVersion[], keys: VersionKey[]) => {
  let i = 0;
  while (i + 1 < keys.length && keys[i + 1].at <= f) i++;
  const find = (id: string) => {
    const v = code.find((c) => c.id === id);
    if (!v) throw new Error(`CodeMorph: no highlighted version "${id}"`);
    return v;
  };
  const now = find(keys[i].id);
  const prev = i > 0 ? find(keys[i - 1].id) : now;
  const dur = keys[i].dur ?? MORPH_FRAMES;
  return {now, prev, p: i > 0 ? Math.min(1, Math.max(0, (f - keys[i].at) / dur)) : 1, at: keys[i].at, dur};
};

const notesAt = (f: number, notes: CodeNote[], v: HighlightedVersion) =>
  notes.filter((n) => f >= n.at && (n.until === undefined || f < n.until + 10) && (n.lines || (n.ref && v.refs[n.ref])))
    .map((n) => ({n, after: lineRange(v, n)[1], open: Math.min(sp(f, n.at, {damping: 18, stiffness: 150}), n.until === undefined ? 1 : ease(f, n.until, n.until + 10, 1, 0))}));

/** y of a line inside the code area, with the gaps open notes have made above it */
const lineY = (line: number, lh: number, open: {after: number; open: number}[]) => line * lh + open.reduce((s, o) => s + (o.after < line ? o.open * NOTE_GAP : 0), 0);

/** the card's height with a version's every line (for camera boxes) */
export const codeHeight = (lines: number, size = 30, notes = 0) => HEADER + PAD_Y * 2 + lines * lineHeight(size) + notes * NOTE_GAP;

/** where a line range sits inside the card (for camera boxes), ignoring open notes */
export const linesBox = (range: [number, number], width: number, size = 30) => ({x: 0, y: HEADER + PAD_Y + range[0] * lineHeight(size), w: width, h: (range[1] - range[0] + 1) * lineHeight(size)});

export const CodePane: React.FC<CodePaneProps> = ({code, versions, focus = [], notes = [], current = [], title, logo, tag, width = 972, size = 30}) => {
  const f = useCurrentFrame();
  if (size < MIN_CODE_SIZE) throw new Error(`CodeMorph: ${size}px code is under ${MIN_CODE_SIZE}px; wrap lines instead`);
  const {now, prev, p, at, dur} = versionAt(f, code, versions);
  const lh = lineHeight(size);
  const cw = size * CHAR_W;
  const maxChars = Math.floor((width - PAD_X * 2) / cw);
  for (let i = 0; i < now.lines.length; i++) {
    if (lineLength(now, i) > maxChars) throw new Error(`CodeMorph: "${now.id}" line ${i + 1} is ${lineLength(now, i)} chars; the card fits ${maxChars}. Wrap it.`);
  }
  const open = notesAt(f, notes, now);
  const morphing = p < 1;
  const plan = morphing ? morphPlan(prev, now) : null;
  const move = morphing ? ease(f, at + dur * 0.15, at + dur * 0.75) : 1;
  const gaps = open.reduce((s, o) => s + o.open * NOTE_GAP, 0);
  const lines = morphing ? prev.lines.length + (now.lines.length - prev.lines.length) * ease(f, at, at + dur * 0.7) : now.lines.length;

  // focus: the latest live key; lines outside it dim (eased in and out, and between two focuses)
  const live = focus.filter((k) => f >= k.at && (k.until === undefined || f < k.until + 8));
  const dimOf = (k: FocusKey | undefined, line: number) => {
    if (!k || !(k.lines || (k.ref && now.refs[k.ref]))) return 0;
    const [a, b] = lineRange(now, k);
    const strength = k.until === undefined ? 1 : ease(f, k.until, k.until + 8, 1, 0);
    return line >= a && line <= b ? 0 : strength;
  };
  const top = live[live.length - 1];
  const before = live[live.length - 2];
  const lineDim = (line: number) => {
    if (!top) return 0;
    const t = ease(f, top.at, top.at + 8);
    return dimOf(before, line) * (1 - t) + dimOf(top, line) * t;
  };
  const alpha = (line: number) => 1 - 0.55 * lineDim(line);

  // the current-line bar cross-fades from line to line: sliding through lines that don't run reads as running them
  const bars: {y: number; h: number; o: number}[] = [];
  const on = current.filter((k) => f >= k.at);
  if (on.length) {
    const rect = (k: LineKey) => {
      const [a, b] = lineRange(now, k);
      return {y: lineY(a, lh, open), h: (b - a + 1) * lh};
    };
    const t = ease(f, on[on.length - 1].at, on[on.length - 1].at + 5);
    if (on.length > 1 && t < 1) bars.push({...rect(on[on.length - 2]), o: 1 - t});
    bars.push({...rect(on[on.length - 1]), o: t});
  }

  const token = (t: Tok, key: string, line: number, col: number, opacity: number) => {
    // an out-of-focus line drops its syntax colours: pale accent would still read as a highlight
    const style = lineDim(t.line) > 0.5 ? {color: C.textDim} : roleStyle(t.role);
    return (
      <span key={key} style={{position: 'absolute', left: col * cw, top: line, height: lh, lineHeight: `${lh}px`, fontFamily: mono, fontWeight: 500, fontSize: size, whiteSpace: 'pre', fontVariantLigatures: 'none', ...style, opacity: opacity * Number((style as React.CSSProperties).opacity ?? 1)}}>{t.text}</span>
    );
  };

  return (
    <div style={{width, boxSizing: 'border-box', background: C.surface, border: BORDER, borderRadius: R, boxShadow: SHADOW, overflow: 'hidden'}}>
      <div style={{height: HEADER - 2, display: 'flex', alignItems: 'center', gap: 10, padding: '0 20px', borderBottom: `2px solid ${C.grid}`, background: C.paper}}>
        {[0, 1, 2].map((i) => <div key={i} style={{width: 13, height: 13, borderRadius: 99, background: i === 0 ? C.accent : C.track}} />)}
        {title && <span style={{marginLeft: 12, fontFamily: mono, fontWeight: 700, fontSize: 28, color: C.textDim}}>{title}</span>}
        <div style={{flex: 1}} />
        {logo && <Logo file={logo.file} w={logo.w} h={logo.h} />}
        {tag && <Badge bg={C.surface} text={C.text} border={C.border} size={20}>{tag}</Badge>}
      </div>
      <div style={{position: 'relative', margin: `${PAD_Y}px ${PAD_X}px`, height: lines * lh + gaps}}>
        {bars.map((b, i) => <div key={i} style={{position: 'absolute', left: -PAD_X, right: -PAD_X, top: b.y, height: b.h, opacity: b.o, background: accent2A(0.18), borderLeft: `7px solid ${C.accent2}`, boxSizing: 'border-box'}} />)}
        {!plan && layoutTokens(now).map((t, i) => token(t, `s${i}`, lineY(t.line, lh, open), t.col, alpha(t.line)))}
        {plan && (
          <>
            {plan.removed.map((t, i) => token(t, `r${i}`, lineY(t.line, lh, open), t.col, ease(f, at, at + dur * 0.3, 1, 0)))}
            {plan.moved.map(({from, to}, i) => token(to, `m${i}`, lineY(from.line + (to.line - from.line) * move, lh, open), from.col + (to.col - from.col) * move, alpha(to.line)))}
            {plan.added.map((t, i) => {
              const start = at + dur * 0.38 + (dur * 0.47 * i) / Math.max(1, plan.added.length);
              return token(t, `a${i}`, lineY(t.line, lh, open), t.col, ease(f, start, start + dur * 0.15) * alpha(t.line));
            })}
          </>
        )}
        {open.map(({n, after, open: o}, i) => {
          const indent = (now.lines[lineRange(now, n)[0]]?.map(([t]) => t).join('').match(/^\s*/)?.[0].length ?? 0) * cw;
          return (
            <div key={i} style={{position: 'absolute', left: indent, top: lineY(after, lh, open) + lh, height: o * NOTE_GAP, opacity: Math.min(1, o * 1.3)}}>
              <div style={{...popIn(f, n.at + 4, n.until ?? 1e9), transformOrigin: 'left center', marginTop: 8, display: 'inline-flex', alignItems: 'center', gap: 12, padding: '8px 18px', borderRadius: R, background: C.accent2, color: C.onAccent, fontFamily: inter, fontWeight: 800, fontSize: 28, whiteSpace: 'nowrap'}}>
                <span style={{fontFamily: mono}}>↑</span>{n.text}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
