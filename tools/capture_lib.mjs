// The pure half of tools/capture_sources.mjs (pipeline/web-capture.md): the ## Sources parser, quote matching and
// the page-status checks. No browser and no packages, so tests/test_capture_sources.py runs it in CI.

export const USES = ['proof', 'visual', 'context'];
export const PRIORITIES = ['must', 'nice'];
export const VIEWS = ['mobile', 'desktop', 'split'];
export const FIND_SOURCE = /^find (the |a )?source\b/i;

// ---- script.md ----

/** the lines under `## <heading>` up to the next `#`/`##` heading; code-fence lines are dropped */
export function section(markdown, heading) {
  const lines = markdown.split(/\r?\n/);
  const start = lines.findIndex((l) => new RegExp(`^##\\s+${heading}\\b`, 'i').test(l));
  if (start < 0) return null;
  const rest = lines.slice(start + 1);
  const end = rest.findIndex((l) => /^##?\s/.test(l));
  return (end < 0 ? rest : rest.slice(0, end)).filter((l) => !/^\s*(```|~~~)/.test(l));
}

const stripNote = (s) => s.replace(/\s*(←|<!--).*$/, '').trim();
const placeholder = (s) => !s || /^<.*>$/.test(s) || /<[^>]*…[^>]*>|<https/.test(s);
const beatId = (s) => (/^\d+$/.test(s) ? `B${s.padStart(2, '0')}` : s);

/** `quote: "…"`: the text between the first and the last double quote, so a quote may hold its own quotes and `←` */
function quoted(value) {
  const m = value.match(/^["“](.*)["”]/s);
  return m ? m[1] : stripNote(value);
}

function parseBlocks(lines) {
  const sources = [];
  const errors = [];
  let cur = null;
  for (const raw of lines) {
    const head = raw.match(/^(?:[-*]\s+)?(S\d+)\b\s*[:·]?\s+(.*)$/);
    if (head) {
      const target = stripNote(head[2]);
      cur = {id: head[1], url: null, find: null, quote: null, also: [], backup: null, backup_quote: null, beat: null, use: null, priority: 'must', view: null};
      if (FIND_SOURCE.test(target)) cur.find = target;
      else if (/^<?https?:\/\/\S+$/.test(target)) cur.url = target.replace(/^<|>$/g, '');
      else if (!placeholder(target)) errors.push(`${cur.id}: expected a URL or "find the source", got "${target}"`);
      if (cur.url && placeholder(target)) cur.url = null;
      if (cur.url || cur.find || !placeholder(target)) sources.push(cur);
      else cur = null; // a template row left unfilled
      continue;
    }
    if (!cur || !/^\s+\S/.test(raw)) continue;
    const line = raw.trim();
    const text = line.match(/^(quote|also[-_]quote|backup[-_]quote):\s*(.*)$/i);
    if (text) {
      const value = quoted(text[2]);
      const k = text[1].toLowerCase();
      if (!placeholder(value)) {
        if (k.startsWith('also')) cur.also.push(value); // extra focus boxes on the same shot (boxes.json `extra`)
        else cur[k === 'quote' ? 'quote' : 'backup_quote'] = value;
      }
      continue;
    }
    for (const part of stripNote(line).split(/\s+·\s+/)) {
      const kv = part.match(/^([a-z_-]+):\s*(.+)$/i);
      if (!kv) continue;
      const key = kv[1].toLowerCase();
      const value = kv[2].trim();
      if (placeholder(value)) continue;
      if (key === 'beat') cur.beat = beatId(value);
      else if (key === 'backup') cur.backup = value;
      else if (key === 'use' || key === 'priority' || key === 'view') {
        const allowed = {use: USES, priority: PRIORITIES, view: VIEWS}[key];
        if (allowed.includes(value.toLowerCase())) cur[key] = value.toLowerCase();
        else errors.push(`${cur.id}: ${key} must be ${allowed.join(' | ')}, got "${value}"`);
      } else errors.push(`${cur.id}: unknown key "${key}"`);
    }
  }
  for (const s of sources) s.use ??= s.quote ? 'proof' : 'visual';
  const repeated = [...new Set(sources.map((s) => s.id).filter((id, i, all) => all.indexOf(id) !== i))];
  if (repeated.length) errors.push(`repeated source IDs: ${repeated.join(', ')}`);
  return {sources, errors};
}

/** the old `## Web captures` table: | # | URL | Capture | For beat | Focus on | */
function parseOldTable(lines) {
  const sources = [];
  const errors = [];
  for (const raw of lines) {
    if (!raw.trim().startsWith('|')) continue;
    const cells = raw.trim().replace(/^\||\|$/g, '').split('|').map((c) => c.trim());
    const [n, target = '', capture = '', beat = '', focus = ''] = cells;
    if (!/^\d+$/.test(n)) continue; // header and rule rows
    if (/^<.*>$/.test(target)) continue; // a template row left unfilled
    const url = target.match(/https?:\/\/[^\s)>`]+/)?.[0] ?? null;
    const find = !url && FIND_SOURCE.test(target.replace(/["“”]/g, '')) ? target : null;
    if (!url && !find) continue;
    // only text in quotes is something to find on the page; the rest of "Focus on" describes it
    const quote = focus.match(/["“]([^"“”<>]+)["”]/)?.[1] ?? null;
    const b = beat.match(/\d+/)?.[0];
    sources.push({id: `S${Number(n)}`, url, find, quote, backup: null, backup_quote: null, beat: b ? beatId(b) : null, use: 'visual', priority: 'must', view: null, capture: /<.*>/.test(capture) ? null : capture || null});
  }
  return {sources, errors};
}

/** {format: 'sources' | 'web-captures' | null, sources, errors, warnings} */
export function parseSources(source) {
  const markdown = source.replace(/<!--[\s\S]*?-->/g, '');
  const fresh = section(markdown, 'Sources');
  const old = section(markdown, 'Web captures');
  let out = {format: null, sources: [], errors: []};
  if (fresh) out = {format: 'sources', ...parseBlocks(fresh)};
  if (!out.sources.length && old) out = {format: 'web-captures', ...parseOldTable(old)};
  const known = new Set(out.sources.map((s) => s.id));
  const refs = [...new Set([...markdown.matchAll(/\[(S\d+)\]/g)].map((m) => m[1]))];
  out.warnings = refs.filter((r) => !known.has(r)).map((r) => `a cue cites [${r}], which is not in ## Sources`);
  return out;
}

// ---- quote matching ----

const CHARS = {'‘': "'", '’': "'", '‚': "'", '‛': "'", '′': "'", '“': '"', '”': '"', '„': '"', '‟': '"', '″': '"', '«': '"', '»': '"', '‐': '-', '‑': '-', '‒': '-', '–': '-', '—': '-', '−': '-', '…': '...'};
const ZERO_WIDTH = /[\u00AD\u200B-\u200D\u2060\uFEFF]/;

/**
 * Segments (the page's text nodes, `br` = a new block starts here) as one normalised string:
 * map[i] = [segment, offset] of text[i], or null for a space added between blocks.
 */
export function buildIndex(segments) {
  let text = '';
  const map = [];
  const push = (c, at) => {
    if (c === ' ' && (!text || text.endsWith(' '))) return;
    text += c;
    map.push(at);
  };
  segments.forEach((seg, s) => {
    if (seg.br) push(' ', null);
    for (let i = 0; i < seg.t.length; i++) {
      const c = seg.t[i];
      if (ZERO_WIDTH.test(c)) continue;
      if (/\s/.test(c)) push(' ', [s, i]);
      else for (const out of CHARS[c] ?? c) push(out, [s, i]);
    }
  });
  return {text, map};
}

export const normalise = (s) => buildIndex([{t: s}]).text.trim();

const WORD = /[\p{L}\p{N}]/u;
/** a hit must not start or end inside a word or a number: "50" is not in "500", "1,50" or "50.5" */
function boundaryOk(text, start, end) {
  const inside = (edge, next, after) => WORD.test(edge) && (WORD.test(next) || (/\d/.test(edge) && /[.,]/.test(next) && /\d/.test(after)));
  return !inside(text[start], text[start - 1] ?? ' ', text[start - 2] ?? ' ') && !inside(text[end - 1], text[end] ?? ' ', text[end + 1] ?? ' ');
}

function locate(hay, want) {
  for (const [h, w] of [[hay, want], [hay.toLowerCase(), want.toLowerCase()]]) {
    if (h.length !== hay.length) continue; // a rare character changed length when lowercased: keep indices true
    for (let at = h.indexOf(w); at >= 0; at = h.indexOf(w, at + 1)) {
      if (boundaryOk(hay, at, at + w.length)) return at;
    }
  }
  return -1;
}

export const PREFIX_WORDS = 6;
const numbers = (s) => s.match(/\d+(?:[.,]\d+)*/g) ?? [];

/**
 * {kind: 'exact' | 'prefix', start, end, text} in `hay` (already normalised), or null. The prefix fallback is the
 * first ~6 words, and never one that drops a number from the quote: the number is the fact.
 */
export function findQuote(hay, quote) {
  const want = normalise(quote);
  if (!want) return null;
  const hit = (kind, w) => {
    const start = locate(hay, w);
    return start < 0 ? null : {kind, start, end: start + w.length, text: hay.slice(start, start + w.length)};
  };
  const exact = hit('exact', want);
  if (exact) return exact;
  const words = want.split(' ');
  if (words.length <= PREFIX_WORDS) return null;
  const prefix = words.slice(0, PREFIX_WORDS).join(' ').replace(/[.,;:!?]+$/, '');
  if (numbers(prefix).join('|') !== numbers(want).join('|')) return null;
  return hit('prefix', prefix);
}

/** the DOM range of a hit: [startSegment, startOffset, endSegment, endOffset (exclusive)] */
export function rangeOf(map, {start, end}) {
  let a = start;
  while (a < end && !map[a]) a++;
  let b = end - 1;
  while (b > a && !map[b]) b--;
  return [map[a][0], map[a][1], map[b][0], map[b][1] + 1];
}

/** client rects → one [x, y, w, h] per printed line */
export function lineRects(rects) {
  const lines = [];
  for (const r of rects) {
    if (r.width < 2 || r.height < 2) continue;
    const line = lines.find((l) => Math.abs(l.y - r.y) < r.height * 0.6);
    if (!line) {
      lines.push({x: r.x, y: r.y, w: r.width, h: r.height});
      continue;
    }
    const right = Math.max(line.x + line.w, r.x + r.width);
    const bottom = Math.max(line.y + line.h, r.y + r.height);
    line.x = Math.min(line.x, r.x);
    line.y = Math.min(line.y, r.y);
    line.w = right - line.x;
    line.h = bottom - line.y;
  }
  return lines.map((l) => [l.x, l.y, l.w, l.h]);
}

export function unionRect(rects) {
  const x = Math.min(...rects.map((r) => r[0]));
  const y = Math.min(...rects.map((r) => r[1]));
  return [x, y, Math.max(...rects.map((r) => r[0] + r[2])) - x, Math.max(...rects.map((r) => r[1] + r[3])) - y];
}

// ---- page status ----

const BLOCK_HTTP = [403, 429, 503];
const CHALLENGE_TITLE = /^(just a moment|attention required|access denied|are you a robot|robot check|security check|verify (that )?you are( a)? human|403 forbidden|you have been blocked)/i;
const CHALLENGE_TEXT = /captcha|access denied|verify (that )?you(['’]re| are)( a)? human|are you a robot|unusual traffic from your|enable javascript and cookies to continue|checking (if the site connection is secure|your browser)|you have been blocked|performing security verification/i;
const GATE_TEXT = /subscribe (now )?to (continue|keep|read|unlock)|to (continue|keep) reading[,:]? (please )?(subscribe|sign|log|create|register)|(this|the rest of this) (article|story|post) is (only )?(for|available to|reserved for) (our )?(paid |paying )?(subscribers|members)|(sign in|log in|register|create (a|an) (free )?account) to (continue|keep) reading|unlock this (article|story)|member-only story|you(['’]ve| have) (reached|used) your (free )?(article|story) limit/i;
/** a real article that mentions a captcha is longer than a challenge page */
const CHALLENGE_MAX_CHARS = 2500;
const EMPTY_CHARS = 80;

/**
 * Status from page checks only, never from the image.
 * {navError?, http?, title, bodyText, quote?, match?, paywallMarker?} → {status: 'ok' | 'blocked' | 'paywall' |
 * 'text-not-found' | 'error', reason}
 */
export function classify({navError = null, http = null, title = '', bodyText = '', quote = null, match = null, paywallMarker = false}) {
  const out = (status, reason) => ({status, reason});
  if (navError) return out('error', navError);
  const body = bodyText.trim();
  if (BLOCK_HTTP.includes(http)) return out('blocked', `HTTP ${http}`);
  if (CHALLENGE_TITLE.test(title.trim())) return out('blocked', `challenge page: "${title.trim()}"`);
  if (http === 402) return out('paywall', 'HTTP 402');
  if (http >= 400) return out('error', `HTTP ${http}`);
  if (body.length < EMPTY_CHARS) return out('blocked', 'empty body');
  if (!match && body.length < CHALLENGE_MAX_CHARS && CHALLENGE_TEXT.test(body)) return out('blocked', `"${body.match(CHALLENGE_TEXT)[0]}" on a short page`);
  // a quote that is visible on the page is evidence, whatever else the page asks for
  if (match?.kind === 'exact' || (!quote && !paywallMarker)) return out('ok', null);
  const gate = paywallMarker || GATE_TEXT.test(body);
  if (gate) return out('paywall', match ? 'the text is cut off before the end of the quote' : paywallMarker ? 'paywall marker on the page' : `"${body.match(GATE_TEXT)[0]}"`);
  if (!quote) return out('ok', null);
  if (match) return out('ok', 'only the first words of the quote matched: check the wording');
  return out('text-not-found', 'the quote is not on the page');
}

// ---- the date as printed ----

const MONTH = '(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\\.?';
const PRINTED_DATE = new RegExp(`\\b(?:\\d{1,2} ${MONTH},? \\d{4}|${MONTH} \\d{1,2},? \\d{4}|\\d{4}-\\d{2}-\\d{2})\\b`);
const DATE_WINDOW = 400;

/** for a page with no date metadata: the date printed just under (or over) its headline, as printed, else null */
export function printedDate(bodyText, headline) {
  const text = bodyText.replace(/\s+/g, ' ');
  const at = headline ? text.indexOf(headline.replace(/\s+/g, ' ').trim()) : -1;
  if (at < 0) return null;
  const after = text.slice(at, at + headline.length + DATE_WINDOW);
  return after.match(PRINTED_DATE)?.[0] ?? text.slice(Math.max(0, at - 80), at).match(PRINTED_DATE)?.[0] ?? null;
}

// ---- outputs ----

export const slug = (url) => {
  try {
    const u = new URL(url);
    const tail = u.pathname.split('/').filter(Boolean).pop() ?? '';
    return `${u.hostname.replace(/^www\./, '')}-${tail}`.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 48);
  } catch {
    return 'page';
  }
};

/** the contact-sheet tile label, e.g. `S2 · ok`, `S5 · blocked`, `S5 · ok · backup` */
/** The Wayback Machine's newest snapshot of a page, without its toolbar (`if_`): the last try for a blocked or gone page. */
export const archiveUrl = (url) => `https://web.archive.org/web/2if_/${url}`;
export const isArchive = (url) => /^https?:\/\/web\.archive\.org\/web\//.test(url ?? '');
/** Statuses an archived copy can fix: the site refused us or the page is gone; a paywall or a missing quote it cannot. */
export const ARCHIVE_FIXES = ['blocked', 'error'];

export const tileLabel = (e) => [e.id, e.status, e.quote_found === 'prefix' ? 'prefix' : null,
  e.status === 'ok' && isArchive(e.used_url) ? 'archive' : e.status === 'ok' && e.used_url !== e.url ? 'backup' : null].filter(Boolean).join(' · ');

const START = '<!-- capture_sources:start (rewritten on every run; add hand-taken captures below the end marker) -->';
const END = '<!-- capture_sources:end -->';
const cell = (v) => String(v ?? '—').replace(/\|/g, '\\|').replace(/\s+/g, ' ');

/** captures.md: replace the script's block, keep every hand-written row around it */
export function capturesMd(previous, entries) {
  const rows = entries.map((e) => `| ${[e.id, e.file ?? '—', e.used_url ?? e.url ?? '—', e.captured_at, e.viewport, `${e.status}${e.reason ? `: ${e.reason}` : ''}${e.attempts?.length > 1 ? ` (tried ${e.attempts.map((a) => `${a.url} → ${a.status}`).join('; ')})` : ''}`, e.title, e.beat, e.use, e.boxes, 'no'].map(cell).join(' | ')} |`);
  const block = [START, '| ID | File | URL | Captured at | Viewport, scale | Status | What it shows | Beat | Use | Focus boxes | Private data blurred |', '|---|---|---|---|---|---|---|---|---|---|---|', ...rows, END].join('\n');
  if (!previous) return `# Captures\n\n${block}\n`;
  const a = previous.indexOf(START);
  const b = previous.indexOf(END);
  if (a >= 0 && b > a) return previous.slice(0, a) + block + previous.slice(b + END.length);
  return `${previous.trimEnd()}\n\n${block}\n`;
}
