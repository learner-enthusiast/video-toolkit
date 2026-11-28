#!/usr/bin/env node
// ArticleWall prep (components/specs/ArticleWall.md, pipeline/web-capture.md): screenshot each page at a mobile
// viewport and read the pixel box of every line of the sentence to mark, from the DOM. The page's content is never
// changed; only overlays (cookie banners, pop-ups, sticky bars, ads) are hidden.
// usage: node tools/worlds/capture_article.mjs <manifest.json> <outDir>
// manifest: {"pages": [{"id": "tc", "url": "https://…", "sentence": "exact words on the page"}]}
// writes <outDir>/<id>.png, <id>.boxes.json ({imgW, imgH, rects, headline, title, url, capturedAt}) and check/<id>.png
import fs from 'node:fs';
import path from 'node:path';
import {execSync} from 'node:child_process';
import {createRequire} from 'node:module';

const [manifestPath, outDir] = process.argv.slice(2);
if (!manifestPath || !outDir) {
  console.error('usage: capture_article.mjs <manifest.json> <outDir>');
  process.exit(2);
}
// Playwright is the global install (/setup)
const globalRoot = execSync('npm root -g').toString().trim();
const {chromium} = createRequire(path.join(globalRoot, 'noop.js'))('playwright');

const SCALE = 2;
const WIDTH = 430;
const HIDE = [
  '[id*="cookie" i]', '[class*="cookie" i]', '[id*="consent" i]', '[class*="consent" i]', '[id^="onetrust"]', '[id^="sp_message"]',
  '[class*="newsletter-popup" i]', '[class*="paywall-overlay" i]', 'iframe', '[class*="ad-unit" i]', '[class*="adthrive" i]',
  '[id^="google_ads"]', '[class*="advert" i]',
].join(',');

const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
fs.mkdirSync(path.join(outDir, 'check'), {recursive: true});
const browser = await chromium.launch();
let failed = 0;
for (const p of manifest.pages) {
  const context = await browser.newContext({viewport: {width: WIDTH, height: 932}, deviceScaleFactor: SCALE, colorScheme: manifest.colorScheme ?? 'light', locale: 'en-US'});
  const page = await context.newPage();
  try {
    await page.goto(p.url, {waitUntil: 'domcontentloaded', timeout: 60000});
    await page.waitForLoadState('networkidle', {timeout: 15000}).catch(() => {});
    for (const name of [/^reject( all)?$/i, /^close$/i, /^no,? thanks$/i]) {
      await page.getByRole('button', {name}).first().click({timeout: 1200}).catch(() => {});
    }
    await page.addStyleTag({content: `${HIDE}{display:none !important} html,body{overflow:visible !important}`});
    await page.evaluate(async () => {
      for (let y = 0; y < Math.min(document.body.scrollHeight, 9000); y += 600) {
        window.scrollTo(0, y);
        await new Promise((r) => setTimeout(r, 120));
      }
      window.scrollTo(0, 0);
      await document.fonts.ready;
    });
    await page.waitForTimeout(1500);
    await page.evaluate(() => {
      // sticky and fixed bars cover the article in a tall shot
      for (const el of document.querySelectorAll('body *')) {
        const pos = getComputedStyle(el).position;
        if (pos === 'fixed' || pos === 'sticky') el.style.setProperty('visibility', 'hidden', 'important');
      }
      // floating and inline video players: they cover the text and show people's faces
      for (const v of document.querySelectorAll('video')) {
        const box = v.closest('[class*="player" i], [id*="player" i]') ?? v;
        box.style.setProperty('display', 'none', 'important');
      }
    });
    await page.waitForTimeout(600);
    const found = await page.evaluate((sentence) => {
      // match across text nodes (links split sentences), with quotes and spaces normalised
      const norm = (c) => (/\s/.test(c) ? ' ' : c.replace(/[‘’]/, "'").replace(/[“”]/, '"'));
      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      let text = '';
      const map = [];
      for (let node = walker.nextNode(); node; node = walker.nextNode()) {
        const el = node.parentElement;
        if (!el || ['SCRIPT', 'STYLE', 'NOSCRIPT'].includes(el.tagName) || !el.getClientRects().length) continue;
        for (let i = 0; i < node.data.length; i++) {
          const c = norm(node.data[i]);
          if (c === ' ' && text.endsWith(' ')) continue;
          text += c;
          map.push([node, i]);
        }
      }
      const want = [...sentence].map(norm).join('').replace(/ +/g, ' ');
      const at = text.indexOf(want);
      if (at < 0) return null;
      const range = document.createRange();
      range.setStart(map[at][0], map[at][1]);
      range.setEnd(map[at + want.length - 1][0], map[at + want.length - 1][1] + 1);
      // one rect per printed line
      const lines = [];
      for (const r of range.getClientRects()) {
        if (r.width < 2) continue;
        const line = lines.find((l) => Math.abs(l.y - r.y) < r.height * 0.6);
        if (line) {
          const right = Math.max(line.x + line.w, r.x + r.width);
          line.x = Math.min(line.x, r.x);
          line.w = right - line.x;
        } else lines.push({x: r.x, y: r.y, w: r.width, h: r.height});
      }
      const h1 = document.querySelector('h1')?.getBoundingClientRect();
      return {rects: lines.map((l) => [l.x, l.y + window.scrollY, l.w, l.h]), headline: h1 ? [h1.x, h1.y + window.scrollY, h1.width, h1.height] : null, docH: document.documentElement.scrollHeight};
    }, p.sentence);
    if (!found || !found.rects.length) throw new Error(`the sentence is not on the page as written (page title: "${await page.title()}")`);
    const bottom = Math.max(...found.rects.map((r) => r[1] + r[3]));
    // start just above the headline: the empty ad slots and hero art above it say nothing
    const top = found.headline ? Math.max(0, Math.floor(found.headline[1] - 110)) : 0;
    const height = Math.min(found.docH - top, Math.ceil(Math.max(932, bottom + 260 - top)));
    const file = path.join(outDir, `${p.id}.png`);
    await page.screenshot({path: file, fullPage: true, clip: {x: 0, y: top, width: WIDTH, height}});
    const cropped = found.rects.map(([x, y, w, h]) => [x, y - top, w, h]);
    const head = found.headline && [found.headline[0], found.headline[1] - top, found.headline[2], found.headline[3]];
    const px = (r) => r.map((v) => Math.round(v * SCALE));
    const boxes = {url: p.url, title: await page.title(), capturedAt: new Date().toISOString(), imgW: WIDTH * SCALE, imgH: height * SCALE, rects: cropped.map(px), headline: head && px(head), sentence: p.sentence};
    fs.writeFileSync(path.join(outDir, `${p.id}.boxes.json`), JSON.stringify(boxes, null, 2) + '\n');
    // the check copy: the boxes drawn on the shot, to look at
    const check = await context.newPage();
    await check.setViewportSize({width: WIDTH, height: Math.min(height, 4000)});
    await check.setContent(`<body style="margin:0"><img style="width:${WIDTH}px;display:block" src="data:image/png;base64,${fs.readFileSync(file).toString('base64')}">` +
      cropped.map(([x, y, w, h]) => `<div style="position:absolute;left:${x}px;top:${y}px;width:${w}px;height:${h}px;outline:2px solid red"></div>`).join(''));
    await check.screenshot({path: path.join(outDir, 'check', `${p.id}.png`), fullPage: true});
    console.log(`OK ${p.id}: ${WIDTH * SCALE}x${height * SCALE}, ${found.rects.length} marked lines`);
  } catch (e) {
    failed++;
    console.log(`FAIL ${p.id}: ${e.message}`);
  }
  await context.close();
}
await browser.close();
process.exit(failed ? 1 : 0);
