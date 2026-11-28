// Pure layout for CodeMorph: Code Hike tokens -> a monospace grid, and the token-level plan between two versions
// (matched with Code Hike's diffList). No DOM measuring, so every frame renders the same in any order.
import {diffList} from 'codehike/utils/token-transitions';

/** what tools/worlds/highlight_code.mjs writes, one per code version */
export type HighlightedVersion = {
  id: string;
  lang: string;
  /** lines of [text, role] */
  lines: [string, SyntaxRole][][];
  /** Code Hike annotations (`// !ref(1:3) name`): name -> 0-based inclusive line range */
  refs: Record<string, [number, number]>;
};

export type SyntaxRole = 'plain' | 'keyword' | 'string' | 'comment' | 'fn' | 'number' | 'type' | 'punct';

export type Tok = {text: string; role: SyntaxRole; line: number; col: number};

export const layoutTokens = (v: HighlightedVersion): Tok[] => {
  const out: Tok[] = [];
  v.lines.forEach((parts, line) => {
    let col = 0;
    for (const [text, role] of parts) {
      // finer than the highlighter's tokens, so a renamed word doesn't drag its brackets along
      for (const piece of text.match(/\s+|[A-Za-z0-9_$]+|[^\sA-Za-z0-9_$]/g) ?? []) {
        if (!/^\s+$/.test(piece)) out.push({text: piece, role, line, col});
        col += piece.length;
      }
    }
  });
  return out;
};

export const lineLength = (v: HighlightedVersion, line: number) => v.lines[line]?.reduce((n, [t]) => n + t.length, 0) ?? 0;

export type MorphPlan = {moved: {from: Tok; to: Tok}[]; added: Tok[]; removed: Tok[]};

export const morphPlan = (a: HighlightedVersion, b: HighlightedVersion): MorphPlan => {
  const from = layoutTokens(a);
  const to = layoutTokens(b);
  const pairs = diffList(from.map((t) => t.text), to.map((t) => t.text));
  const usedFrom = new Set(pairs.map(([i]) => i));
  const usedTo = new Set(pairs.map(([, j]) => j));
  return {
    moved: pairs.map(([i, j]) => ({from: from[i], to: to[j]})),
    added: to.filter((_, j) => !usedTo.has(j)),
    removed: from.filter((_, i) => !usedFrom.has(i)),
  };
};

/** a line target: a named annotation, or explicit 0-based lines */
export type LineTarget = {ref?: string; lines?: [number, number]};

export const lineRange = (v: HighlightedVersion, t: LineTarget): [number, number] => {
  if (t.lines) return t.lines;
  const r = t.ref ? v.refs[t.ref] : undefined;
  if (!r) throw new Error(`CodeMorph: version "${v.id}" has no ref "${t.ref}" (it has: ${Object.keys(v.refs).join(', ') || 'none'})`);
  return r;
};
