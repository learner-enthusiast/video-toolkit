// Reads the real on-screen boxes components mark with fillBox() (components/code/layout/FillProbe.tsx), for the box
// checks in fill_check.py. One still per frame at quarter scale; the image is thrown away.
// usage: gpu-run node tools/qa/layout_boxes.mjs <work/remotion> <jobs.json> <out.json>
//   jobs: [{"comp": "Main", "frame": 120}]     out: {"Main:120": [{kind, id, x, y, w, h, opacity}] | null}
import {createRequire} from 'node:module';
import fs from 'node:fs';
import path from 'node:path';

const [dir, jobsFile, outFile] = process.argv.slice(2);
if (!outFile) {
  console.error('usage: layout_boxes.mjs <remotion dir> <jobs.json> <out.json>');
  process.exit(2);
}
const root = path.resolve(dir);
// @remotion/* come from the project, not the toolkit
const need = createRequire(path.join(root, 'package.json'));
const {bundle} = need('@remotion/bundler');
const {openBrowser, selectComposition, renderStill} = need('@remotion/renderer');

const envFile = path.join(root, '.env');
const envText = fs.existsSync(envFile) ? fs.readFileSync(envFile, 'utf8') : '';
const captions = process.argv.includes('--captions');
const prefix = captions ? 'CAPTIONBOX ' : 'FILLBOX ';
const envVariables = {REMOTION_BRAND: /^REMOTION_BRAND=["']?([1234])/m.exec(envText)?.[1] ?? '1',
  [captions ? 'REMOTION_CAPTION_PROBE' : 'REMOTION_FILL_PROBE']: '1'};
const chromiumOptions = {gl: process.env.REMOTION_GL || null};

const jobs = JSON.parse(fs.readFileSync(jobsFile, 'utf8'));
const serveUrl = await bundle({entryPoint: path.join(root, 'src/index.ts'), publicDir: path.join(root, 'public'), webpackOverride: (c) => ({...c, resolve: {...c.resolve, symlinks: false}})});
const browser = await openBrowser('chrome', {chromiumOptions});
const compositions = {};
const out = {};
try {
  for (const {comp, frame} of jobs) {
    compositions[comp] ??= await selectComposition({serveUrl, id: comp, envVariables, chromiumOptions, puppeteerInstance: browser});
    let last = null;
    await renderStill({
      serveUrl, composition: compositions[comp], frame, scale: 0.25, output: null, envVariables, chromiumOptions, puppeteerInstance: browser,
      onBrowserLog: (log) => {
        const at = log.text.indexOf(prefix);
        if (at >= 0) {
          const sample = JSON.parse(log.text.slice(at + prefix.length));
          if (!captions || sample.frame === frame) last = sample;
        }
      },
    });
    // null = no probe ran in this composition (no BoxProvider, world or <FillProbe/>)
    out[`${comp}:${frame}`] = captions ? last : last?.boxes ?? null;
  }
} finally {
  await browser.close({silent: true});
}
fs.writeFileSync(outFile, JSON.stringify(out));
