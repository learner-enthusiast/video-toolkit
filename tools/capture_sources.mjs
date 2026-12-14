#!/usr/bin/env node
// Capture every proof and visual source in a project's script.md `## Sources` (or the old `## Web captures`
// table) in one browser session. pipeline/web-capture.md. The page's content is never changed; only banners,
// pop-ups, ads and sticky bars are hidden. A paywall or a bot wall is recorded, never worked around.
//
// usage: node tools/capture_sources.mjs <project dir> [--only S2,S5] [--force] [--viewport mobile|desktop|split]
//        [--color-scheme light|dark] [--parse-only]
// A PDF source (a .pdf URL, a download, or application/pdf) is fetched into captures/ and cut by tools/capture_pdf.py:
// the quoted paragraph from the page it is on, and page 1's title as the head file. Its quote is checked like a page's.
// writes <project>/work/captures/: manifest.json, captures.md, contact.png, <id>-<slug>.png + .boxes.json;
// and <project>/work/captures.json (type, pixel size, device scale, text height: pipeline/fill-check.md)
// exit 0 = manifest written (a failed page is data, not an error) · 2 = bad arguments or a bad Sources section
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync, execSync} from 'node:child_process';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {ARCHIVE_FIXES, archiveUrl, isArchive, buildIndex, capturesMd, classify, findQuote, lineRects, parseSources, printedDate, rangeOf, slug, tileLabel, unionRect} from './capture_lib.mjs';

const args = process.argv.slice(2);
const flag = (name) => args.includes(name);
const option = (name, fallback) => (args.includes(name) ? args[args.indexOf(name) + 1] : fallback);
const die = (msg) => {
  console.error(msg);
  process.exit(2);
};
const project = args.find((a, i) => !a.startsWith('--') && !['--only', '--viewport', '--color-scheme'].includes(args[i - 1]));
if (!project) die('usage: capture_sources.mjs <project dir> [--only S2,S5] [--force] [--viewport mobile|desktop|split] [--color-scheme light|dark] [--parse-only]');

const scriptPath = path.join(project, 'script.md');
if (!fs.existsSync(scriptPath)) die(`no ${scriptPath}`);
const parsed = parseSources(fs.readFileSync(scriptPath, 'utf8'));
if (flag('--parse-only')) {
  console.log(JSON.stringify(parsed, null, 2));
  process.exit(parsed.errors.length ? 2 : 0);
}
if (parsed.errors.length) die(parsed.errors.join('\n'));
if (!parsed.sources.length) die(`${scriptPath} has no sources under "## Sources" (or "## Web captures")`);
for (const w of parsed.warnings) console.log(`WARN ${w}`);

// a Hindi twin shows the English video's captures: it never takes its own
const statePath = path.join(project, 'project-state.json');
if (fs.existsSync(statePath) && JSON.parse(fs.readFileSync(statePath, 'utf8')).twin_of) {
  die(`${project} is a twin: reuse the source project's work/captures/, never re-capture`);
}

const outDir = path.join(project, 'work', 'captures');
const manifestPath = path.join(outDir, 'manifest.json');
const previous = fs.existsSync(manifestPath) ? JSON.parse(fs.readFileSync(manifestPath, 'utf8')) : null;
const only = option('--only', null)?.split(',');
if (previous && !only && !flag('--force')) {
  // a re-run batch: a completed capture of this unchanged script is done, not a failure
  const index = path.join(project, 'work', 'captures.json'); // written only when a run completes
  const complete = fs.existsSync(index) && fs.statSync(index).mtimeMs >= fs.statSync(scriptPath).mtimeMs &&
    parsed.sources.every((s) => previous.sources.some((e) => e.id === s.id && e.url === s.url));
  if (!complete) die(`${manifestPath} exists. Recapture some with --only S2,S5, or all with --force.`);
  console.log(`already captured · ${manifestPath}`);
  process.exit(0);
}
if (only && only.some((id) => !parsed.sources.some((s) => s.id === id))) die(`--only names an unknown source: ${only.join(', ')}`);
fs.mkdirSync(outDir, {recursive: true});

// Playwright is the global install (/setup)
const globalRoot = execSync('npm root -g').toString().trim();
const {chromium} = createRequire(path.join(globalRoot, 'noop.js'))('playwright');

const VIEWPORTS = {mobile: {width: 430, height: 932}, desktop: {width: 1440, height: 900}, split: {width: 1200, height: 900}};
const SCALE = 2;
const defaultView = option('--viewport', 'mobile');
if (!VIEWPORTS[defaultView]) die(`unknown --viewport ${defaultView}`);
const colorScheme = option('--color-scheme', 'light');
/** CSS px: one continuous shot from the headline to the quote up to this height; further apart, the headline gets its own file */
const MAX_ONE_SHOT = 2200;
// paywall overlays are deliberately not here: hiding one would be working around it
const HIDE = [
  '[id*="cookie" i]', '[class*="cookie" i]', '[id*="consent" i]', '[class*="consent" i]', '[id^="onetrust"]', '[id^="sp_message"]',
  '[class*="newsletter-popup" i]', '[id*="intercom" i]', '[class*="intercom-" i]', '[class*="chat-widget" i]', 'iframe',
  '[class*="ad-unit" i]', '[class*="adthrive" i]', '[id^="google_ads"]', '[class*="advert" i]',
];
const PAYWALL = '[class*="paywall" i], [id*="paywall" i], [data-testid*="paywall" i], [class*="piano-offer" i], .tp-modal';

/** runs in the page: clean it, then hand back its text and what is needed to classify and cite it */
async function readPage(page) {
  for (const name of [/^reject( all)?( cookies)?$/i, /^decline( all)?$/i, /^close$/i, /^no,? thanks$/i]) {
    await page.getByRole('button', {name}).first().click({timeout: 800}).catch(() => {});
  }
  await page.evaluate(async () => {
    for (let y = 0; y < Math.min(document.body?.scrollHeight ?? 0, 15000); y += 600) {
      window.scrollTo(0, y);
      await new Promise((r) => setTimeout(r, 100));
    }
    window.scrollTo(0, 0);
    await document.fonts.ready;
  });
  await page.waitForTimeout(1200);
  // read the paywall markers before anything is hidden
  const paywallMarker = await page.evaluate((selector) => {
    const shown = [...document.querySelectorAll(selector)].some((el) => {
      const r = el.getBoundingClientRect();
      const s = getComputedStyle(el);
      return r.width > 100 && r.height > 60 && s.display !== 'none' && s.visibility !== 'hidden' && el.innerText.trim().length > 10 && !['HTML', 'BODY'].includes(el.tagName);
    });
    const declared = [...document.querySelectorAll('script[type="application/ld+json"]')].some((s) => /"isAccessibleForFree"\s*:\s*("?)false\1/i.test(s.textContent));
    return shown || declared;
  }, PAYWALL);
  await page.evaluate(({selectors, paywall}) => {
    const total = document.body.innerText.length || 1;
    // an "overlay" that holds much of the page's text, or the article itself, is the page
    const isContent = (el) => ['HTML', 'BODY', 'MAIN', 'ARTICLE'].includes(el.tagName) || el.querySelector('main, article, h1') || (el.innerText?.length ?? 0) > total * 0.4;
    const hide = (el, prop, value) => {
      if (!isContent(el) && !el.matches(paywall) && !el.querySelector(paywall)) el.style.setProperty(prop, value, 'important');
    };
    for (const el of document.querySelectorAll(selectors)) hide(el, 'display', 'none');
    for (const el of document.querySelectorAll('body *')) {
      if (['fixed', 'sticky'].includes(getComputedStyle(el).position)) hide(el, 'visibility', 'hidden');
    }
    for (const v of document.querySelectorAll('video')) hide(v.closest('[class*="player" i], [id*="player" i]') ?? v, 'display', 'none');
  }, {selectors: HIDE.join(','), paywall: PAYWALL});
  await page.addStyleTag({content: 'html,body{overflow:visible !important}'});
  await page.waitForTimeout(500);
  const read = await page.evaluate(() => {
    const nodes = [];
    const segments = [];
    const hidden = new Map();
    const invisible = (el) => {
      if (!el || el === document.documentElement) return false;
      if (!hidden.has(el)) {
        const s = getComputedStyle(el);
        // blurred or see-through text is not on the page as far as a viewer is concerned
        hidden.set(el, s.visibility === 'hidden' || Number(s.opacity) < 0.1 || /blur\(/.test(s.filter) || invisible(el.parentElement));
      }
      return hidden.get(el);
    };
    const blockOf = (el) => {
      while (el.parentElement && getComputedStyle(el).display.startsWith('inline')) el = el.parentElement;
      return el;
    };
    let block = null;
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const el = node.parentElement;
      if (!el || ['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE'].includes(el.tagName) || !el.getClientRects().length || invisible(el)) continue;
      const own = blockOf(el);
      segments.push({t: node.data, br: own !== block});
      block = own;
      nodes.push(node);
    }
    window.__nodes = nodes;
    const meta = (q) => document.querySelector(q)?.getAttribute('content')?.trim() || null;
    const ld = [...document.querySelectorAll('script[type="application/ld+json"]')].map((s) => s.textContent.match(/"datePublished"\s*:\s*"([^"]+)"/)?.[1]).find(Boolean);
    const date = meta('meta[property="article:published_time"]') ?? ld ?? meta('meta[name="date"]') ?? meta('meta[itemprop="datePublished"]') ?? document.querySelector('article time[datetime], main time[datetime], header time[datetime]')?.getAttribute('datetime') ?? null;
    const h1El = [...document.querySelectorAll('h1')].find((h) => h.getBoundingClientRect().width > 20 && h.getBoundingClientRect().height > 10);
    const h1 = h1El?.getBoundingClientRect();
    return {
      segments,
      bodyText: document.body.innerText,
      title: document.title,
      canonical: document.querySelector('link[rel="canonical"]')?.href || location.href,
      outlet: meta('meta[property="og:site_name"]') ?? location.hostname.replace(/^www\./, ''),
      date: date && /^\d{4}-\d{2}-\d{2}/.test(date) ? date.slice(0, 10) : date,
      headline: h1 ? [h1.x, h1.y + window.scrollY, h1.width, h1.height] : null,
      headlineText: h1El?.innerText ?? null,
      docH: document.documentElement.scrollHeight,
    };
  });
  return {...read, paywallMarker};
}

/**
 * The quote's rects in document px. The quote is scrolled into view once (lazy content, a sideways scroller), then
 * measured back at the top: the state the full-page shot is taken in. Some pages reflow while scrolled.
 */
const quoteRects = (page, range) =>
  page.evaluate(async ([a, ao, b, bo]) => {
    const pause = (ms) => new Promise((done) => setTimeout(done, ms));
    window.__nodes[a].parentElement.scrollIntoView({block: 'center', inline: 'nearest'});
    await pause(400);
    window.scrollTo(0, 0);
    await pause(600);
    const r = document.createRange();
    r.setStart(window.__nodes[a], ao);
    r.setEnd(window.__nodes[b], bo);
    return [...r.getClientRects()].map((c) => ({x: c.x + window.scrollX, y: c.y + window.scrollY, width: c.width, height: c.height}));
  }, range);

const TOOLS = path.dirname(fileURLToPath(import.meta.url));
const PDF_URL = /\.pdf($|[?#])/i;

/** a PDF: the browser's own download (as a reader's click gets it), else a request from the same context; then capture_pdf.py (poppler) */
async function pdfAttempt(context, source, url, quote, result) {
  const name = `${source.id}-${slug(url)}`;
  let body = null;
  const page = await context.newPage();
  try {
    const download = page.waitForEvent('download', {timeout: 60000});
    page.goto(url, {timeout: 60000}).catch(() => {});   // a download aborts the navigation: expected
    const d = await download;
    const at = await d.path();
    if (at) body = fs.readFileSync(at);
  } catch { /* no download: the request below */ } finally {
    await page.close().catch(() => {});
  }
  if (!body) {
    let res;
    try {
      res = await context.request.get(url, {timeout: 90000});
    } catch (e) {
      return {...result, ...classify({navError: e.message.split('\n')[0]})};
    }
    result.http = res.status();
    if (result.http >= 400) return {...result, ...classify({http: result.http})};   // an HTTP error is classified before the body is read
    body = await res.body();
  }
  if (body.subarray(0, 5).toString('latin1') !== '%PDF-') return {...result, status: 'error', reason: 'the download is not a PDF'};
  const file = path.join(outDir, `${name}.pdf`);
  fs.writeFileSync(file, body);
  const argv = ['-I', path.join(TOOLS, 'capture_pdf.py'), file, '--out-dir', outDir, '--stem', name, '--url', url];
  if (quote) argv.push('--quote', quote);
  for (const q of source.also ?? []) argv.push('--also', q);
  let pdf;
  try {
    pdf = JSON.parse(execFileSync('python3', argv, {encoding: 'utf8'}));
  } catch (e) {
    return {...result, status: 'error', reason: `capture_pdf.py failed: ${e.message.split('\n')[0]}`};
  }
  return {...result, ...pdf, pdf: `${name}.pdf`, viewport: pdf.page ? `pdf page ${pdf.page}, element crop` : 'pdf', scale: 1};
}

async function attempt(browser, source, url, quote) {
  const view = source.view ?? defaultView;
  const viewport = VIEWPORTS[view];
  const context = await browser.newContext({viewport, deviceScaleFactor: SCALE, colorScheme, locale: 'en-US'});
  const page = await context.newPage();
  const result = {url, viewport: `${viewport.width}x${viewport.height} @${SCALE}x`, captured_at: new Date().toISOString(), http: null, title: null, outlet: null, date: null, quote_found: quote ? false : null, file: null, boxes: null, head_file: null};
  try {
    if (PDF_URL.test(url)) return await pdfAttempt(context, source, url, quote, result);
    let response;
    try {
      // the Wayback Machine serves a page's scripts slowly: an archived Medium post took 46 s to DOMContentLoaded
      response = await page.goto(url, {waitUntil: 'domcontentloaded', timeout: isArchive(url) ? 150000 : 45000});
    } catch (e) {
      // Chromium downloads a PDF it is sent instead of showing it
      if (/Download is starting/i.test(e.message)) return await pdfAttempt(context, source, url, quote, result);
      return {...result, ...classify({navError: e.message.split('\n')[0]})};
    }
    if (/application\/pdf/i.test(response?.headers()['content-type'] ?? '')) return await pdfAttempt(context, source, url, quote, result);
    result.http = response?.status() ?? null;
    await page.waitForLoadState('networkidle', {timeout: 15000}).catch(() => {});
    // a refused page is read as it came: nothing is clicked or waited out
    if (result.http >= 400) {
      result.title = await page.title();
      return {...result, ...classify({http: result.http, title: result.title, bodyText: await page.evaluate(() => document.body?.innerText ?? '')})};
    }
    const read = await readPage(page);
    Object.assign(result, {title: read.title, outlet: read.outlet, date: read.date ?? printedDate(read.bodyText, read.headlineText)});
    const {text, map} = buildIndex(read.segments);
    const match = quote ? findQuote(text, quote) : null;
    const verdict = classify({http: result.http, title: read.title, bodyText: read.bodyText, quote, match, paywallMarker: read.paywallMarker});
    Object.assign(result, verdict);
    if (match) result.quote_found = match.kind;
    if (verdict.status !== 'ok') return result;

    let lines = [];
    if (match) {
      lines = lineRects(await quoteRects(page, rangeOf(map, match)));
      if (!lines.length) return {...result, status: 'text-not-found', reason: 'the quote is in the page source but not drawn', quote_found: false};
      await page.waitForTimeout(300);
    }
    const quoteBox = lines.length ? unionRect(lines) : null;
    // `also-quote:` lines: more focus boxes on the same shot; found like the main quote, the shot grows to hold them
    const extra = [];
    for (const q of source.also ?? []) {
      const m = findQuote(text, q);
      if (!m) { result.reason = [result.reason, `also-quote not found: "${q}"`].filter(Boolean).join('; '); continue; }
      const ls = lineRects(await quoteRects(page, rangeOf(map, m)));
      if (ls.length) extra.push({sentence: m.text, kind: m.kind, lines: ls, box: unionRect(ls)});
    }
    const allBoxes = [quoteBox, ...extra.map((e) => e.box)].filter(Boolean);
    const spanTop = allBoxes.length ? Math.min(...allBoxes.map((b) => b[1])) : 0;
    const spanBottom = allBoxes.length ? Math.max(...allBoxes.map((b) => b[1] + b[3])) : 0;
    if (quoteBox && (quoteBox[0] < -1 || quoteBox[0] + quoteBox[2] > viewport.width + 1)) result.reason = 'part of the quote is outside the page width: try view: desktop';
    const headTop = read.headline ? Math.max(0, Math.floor(read.headline[1] - 110)) : 0;
    let top = 0;
    let height = Math.min(read.docH, viewport.height);
    let oneShot = true;
    if (quoteBox) {
      const bottom = spanBottom + 240;
      oneShot = headTop <= spanTop && bottom - headTop <= MAX_ONE_SHOT;
      top = oneShot ? headTop : Math.max(0, Math.floor(spanTop - 300));
      height = Math.ceil(Math.min(read.docH - top, Math.max(oneShot ? viewport.height : 0, bottom - top + (oneShot ? 0 : 60))));
    }
    const name = `${source.id}-${slug(url)}`;
    const shot = async (file, y, h) => page.screenshot({path: path.join(outDir, file), fullPage: true, clip: {x: 0, y, width: viewport.width, height: h}, animations: 'disabled'});
    await shot(`${name}.png`, top, height);
    result.file = `${name}.png`;
    if (!oneShot && read.headline) {
      // the evidence stays: the headline and what sits under it (outlet, date)
      await shot(`${name}.head.png`, headTop, Math.ceil(Math.min(read.docH - headTop, read.headline[3] + 260)));
      result.head_file = `${name}.head.png`;
    }
    const px = (r) => r.map((v) => Math.round(v * SCALE));
    const shift = ([x, y, w, h]) => [x, y - top, w, h];
    const headline = read.headline && read.headline[1] >= top && read.headline[1] < top + height ? px(shift(read.headline)) : null;
    const boxes = {url, title: read.title, canonical: read.canonical, capturedAt: result.captured_at, imgW: viewport.width * SCALE, imgH: height * SCALE, headline};
    if (lines.length) Object.assign(boxes, {rects: lines.map((r) => px(shift(r))), quote: px(shift(quoteBox)), sentence: match.text});
    if (extra.length) boxes.extra = extra.map((e) => ({sentence: e.sentence, rects: e.lines.map((r) => px(shift(r))), quote: px(shift(e.box))}));
    fs.writeFileSync(path.join(outDir, `${name}.boxes.json`), JSON.stringify(boxes, null, 2) + '\n');
    result.boxes = `${name}.boxes.json`;
    return result;
  } catch (e) {
    return {...result, status: 'error', reason: e.message.split('\n')[0]};
  } finally {
    await context.close();
  }
}

async function capture(browser, s) {
  const base = {id: s.id, url: s.url, used_url: null, status: null, reason: null, file: null, boxes: null, title: null, outlet: null, date: null, quote_found: null, quote: s.quote, beat: s.beat, use: s.use, priority: s.priority};
  if (s.use === 'context') return {...base, status: 'not-captured', reason: 'context source: logged only', captured_at: new Date().toISOString()};
  if (!s.url) return {...base, status: 'error', reason: `no URL yet: ${s.find} (search, then write the URL into script.md)`, captured_at: new Date().toISOString()};
  // drop this source's earlier files, so a stale shot never outlives a new status
  for (const f of fs.readdirSync(outDir)) if (f.startsWith(`${s.id}-`)) fs.rmSync(path.join(outDir, f));
  const attempts = [await attempt(browser, s, s.url, s.quote)];
  // a miss, or only the quote's first words (an edition that rewrote it), tries the backup; an exact match wins
  const partial = (a) => a.status === 'ok' && a.quote_found === 'prefix';
  if ((attempts[0].status !== 'ok' || partial(attempts[0])) && s.backup) attempts.push(await attempt(browser, s, s.backup, s.backup_quote ?? s.quote));
  // every live try refused or gone (403, 404, timeout): the newest Wayback snapshot of the main URL, then of the
  // backup, flagged `archived`
  if (!flag('--no-archive') && !attempts.some((a) => a.status === 'ok') && attempts.some((a) => ARCHIVE_FIXES.includes(a.status))) {
    for (const [u, q] of [[s.url, s.quote], [s.backup, s.backup_quote ?? s.quote]]) {
      if (!u) continue;
      attempts.push({...(await attempt(browser, s, archiveUrl(u), q)), archived: true});
      if (attempts.at(-1).status === 'ok') break;
    }
  }
  const used = attempts.find((a) => a.status === 'ok' && a.quote_found !== 'prefix') ?? attempts.find((a) => a.status === 'ok') ?? attempts.filter((a) => !a.archived).at(-1);
  for (const a of attempts) {
    if (a !== used && a.file) for (const f of [a.file, a.head_file, a.boxes, a.pdf]) if (f) fs.rmSync(path.join(outDir, f), {force: true});
  }
  const {url: usedUrl, http, ...rest} = used;
  // quote_missing: a quote was asked for and no try found all of it (pipeline/web-capture.md)
  const quoteMissing = !!s.quote && !attempts.some((a) => a.quote_found === 'exact');
  return {...base, ...rest, used_url: usedUrl, archived: !!used.archived, quote_missing: quoteMissing, attempts: attempts.map((a) => ({url: a.url, status: a.status, reason: a.reason, http: a.http, quote_found: a.quote_found}))};
}

/** every capture on one labelled sheet, each tile cut around its focus box, the boxes drawn on it */
async function contactSheet(browser, entries) {
  const W = 400;
  const H = 520;
  const esc = (v) => String(v ?? '').replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`);
  const tiles = entries.filter((e) => e.use !== 'context').map((e) => {
    let inner = `<div class="none"><b>no capture</b><span>${esc(e.reason)}</span><span>${esc(e.used_url ?? e.url)}</span></div>`;
    if (e.file) {
      const boxes = JSON.parse(fs.readFileSync(path.join(outDir, e.boxes), 'utf8'));
      const k = W / boxes.imgW;
      const centre = boxes.quote ? (boxes.quote[1] + boxes.quote[3] / 2) * k : 0;
      const dy = Math.max(0, Math.min(boxes.imgH * k - H, centre - H / 2));
      const data = fs.readFileSync(path.join(outDir, e.file)).toString('base64');
      inner = `<div style="position:relative;top:${-dy}px"><img src="data:image/png;base64,${data}" style="width:${W}px;display:block">` +
        (boxes.rects ?? []).map(([x, y, w, h]) => `<i style="left:${x * k}px;top:${y * k}px;width:${w * k}px;height:${h * k}px"></i>`).join('') + '</div>';
    }
    return `<figure><figcaption class="${e.status === 'ok' ? 'ok' : 'bad'}">${esc(tileLabel(e))}<small>${esc(e.beat)} · ${esc(e.use)} · ${esc(e.outlet)}${e.date ? ` · ${esc(e.date)}` : ''}</small></figcaption><div class="view">${inner}</div></figure>`;
  });
  if (!tiles.length) return null;
  const cols = Math.min(4, tiles.length);
  const page = await browser.newPage({viewport: {width: cols * (W + 16) + 16, height: 600}, deviceScaleFactor: 1});
  await page.setContent(`<style>body{margin:0;padding:16px;background:#777;font:700 24px sans-serif;display:grid;grid-template-columns:repeat(${cols},${W}px);gap:16px}
    figure{margin:0;background:#fff}figcaption{padding:8px 10px;color:#fff}figcaption.ok{background:#111}figcaption.bad{background:#b00020}
    small{display:block;font:400 14px sans-serif;white-space:nowrap;overflow:hidden}.view{width:${W}px;height:${H}px;overflow:hidden}
    i{position:absolute;outline:2px solid #ff00aa;background:rgba(255,0,170,.14)}
    .none{height:100%;display:flex;flex-direction:column;justify-content:center;gap:14px;padding:24px;box-sizing:border-box;background:#eee;font:400 18px sans-serif;overflow-wrap:anywhere}</style>${tiles.join('')}`);
  const file = path.join(outDir, 'contact.png');
  await page.screenshot({path: file, fullPage: true});
  await page.close();
  return file;
}

const browser = await chromium.launch();
const done = new Map((previous?.sources ?? []).map((e) => [e.id, e]));
const entries = [];
for (const s of parsed.sources) {
  const keep = only && !only.includes(s.id) && done.get(s.id);
  const entry = keep || (only && !only.includes(s.id) ? null : await capture(browser, s));
  if (!entry) continue;
  entries.push(entry);
  console.log(`${keep ? 'KEPT ' : ''}${tileLabel(entry)}${entry.file ? ` · ${entry.file}` : ''}${entry.reason ? ` · ${entry.reason}` : ''}`);
  // written after every page, so a crash or a timeout keeps what was captured
  fs.writeFileSync(manifestPath, JSON.stringify({script: 'script.md', format: parsed.format, written_at: new Date().toISOString(), sources: entries}, null, 2) + '\n');
}
// work/captures.json: what each image is, for the layout QA (pipeline/fill-check.md, Captures). Every capture here is
// an element crop at SCALE x; text_px = the median quoted-line height in image px (null when no quote was found).
const median = (v) => (v.length ? [...v].sort((a, b) => a - b)[Math.floor(v.length / 2)] : null);
const capList = [];
for (const e of entries) {
  if (!e.file) continue;
  const bx = e.boxes && fs.existsSync(path.join(outDir, e.boxes)) ? JSON.parse(fs.readFileSync(path.join(outDir, e.boxes), 'utf8')) : {};
  const textPx = median((bx.rects ?? []).map((r) => r[3]));
  capList.push({file: `captures/${e.file}`, source: e.id, type: 'element', w: bx.imgW ?? null, h: bx.imgH ?? null, scale: e.scale ?? SCALE, text_px: textPx});
  if (e.head_file) capList.push({file: `captures/${e.head_file}`, source: e.id, type: 'element', w: bx.imgW ?? null, h: null, scale: e.scale ?? SCALE, text_px: null});
}
fs.writeFileSync(path.join(project, 'work', 'captures.json'), JSON.stringify({written_by: 'tools/capture_sources.mjs', captures: capList}, null, 2) + '\n');
const mdPath = path.join(outDir, 'captures.md');
fs.writeFileSync(mdPath, capturesMd(fs.existsSync(mdPath) ? fs.readFileSync(mdPath, 'utf8') : null, entries));
const sheet = await contactSheet(browser, entries);
await browser.close();
const ok = entries.filter((e) => e.status === 'ok').length;
const wanted = entries.filter((e) => e.use !== 'context').length;
console.log(`${ok}/${wanted} ok · ${manifestPath}${sheet ? ` · ${sheet}` : ''}`);
