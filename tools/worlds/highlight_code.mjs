#!/usr/bin/env node
// CodeMorph prep (components/specs/CodeMorph.md): highlight each code version once with Code Hike and write plain
// data, so renders need no highlighter and no network. Colours are NOT taken from a code theme: each token gets a
// role, and CodePane colours roles from the active brand.
// usage (from work/remotion/, scaffolded with --code):
//   node <toolkit>/tools/worlds/highlight_code.mjs <manifest.json> <out.json>
// manifest: {"versions": [{"id": "plain", "file": "plain.ts", "lang": "ts"}]}  (files relative to the manifest)
// Mark lines the video points at with Code Hike annotations:  // !ref(1:3) cacheRead
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';

const [manifestPath, outPath] = process.argv.slice(2);
if (!manifestPath || !outPath) {
  console.error('usage: highlight_code.mjs <manifest.json> <out.json>  (run from work/remotion/)');
  process.exit(2);
}
const entry = path.join(process.cwd(), 'node_modules/codehike/dist/code.js');
if (!fs.existsSync(entry)) {
  console.error('codehike is not installed here: scaffold with --code, then npm i');
  process.exit(2);
}
const {highlight} = await import(pathToFileURL(entry).href);

// one sentinel colour per role; the first matching rule of a VS Code theme wins
const ROLES = {plain: '#000001', keyword: '#000002', string: '#000003', comment: '#000004', fn: '#000005', number: '#000006', type: '#000007', punct: '#000008'};
const rule = (role, scope) => ({scope, settings: {foreground: ROLES[role]}});
const theme = {
  name: 'vt-roles',
  type: 'light',
  colors: {'editor.foreground': ROLES.plain, 'editor.background': '#ffffff'},
  tokenColors: [
    {settings: {foreground: ROLES.plain, background: '#ffffff'}},
    rule('punct', ['punctuation', 'meta.brace', 'keyword.operator']),
    rule('keyword', ['keyword', 'storage', 'storage.type', 'keyword.control', 'keyword.operator.new', 'keyword.operator.expression', 'variable.language']),
    rule('string', ['string', 'string punctuation', 'punctuation.definition.string']),
    rule('comment', ['comment', 'punctuation.definition.comment']),
    rule('fn', ['entity.name.function', 'support.function', 'meta.function-call entity.name.function']),
    rule('number', ['constant.numeric', 'constant.language']),
    rule('type', ['entity.name.type', 'support.type', 'support.class']),
  ],
};
const roleOf = Object.fromEntries(Object.entries(ROLES).map(([role, hex]) => [hex, role]));

const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
const base = path.dirname(path.resolve(manifestPath));
const out = [];
for (const v of manifest.versions) {
  const value = fs.readFileSync(path.join(base, v.file), 'utf8').replace(/\s+$/, '');
  const h = await highlight({value, lang: v.lang, meta: ''}, theme);
  const lines = [[]];
  for (const token of h.tokens) {
    const [text, color] = typeof token === 'string' ? [token, undefined] : token;
    const role = roleOf[String(color ?? '').toLowerCase()] ?? 'plain';
    text.split('\n').forEach((piece, i) => {
      if (i > 0) lines.push([]);
      if (piece) lines[lines.length - 1].push([piece, role]);
    });
  }
  const refs = {};
  for (const a of h.annotations) {
    if (a.name !== 'ref') {
      console.error(`${v.file}: only "// !ref(from:to) name" annotations are used, found !${a.name}`);
      process.exit(1);
    }
    refs[a.query.trim()] = [a.fromLineNumber - 1, a.toLineNumber - 1];
  }
  out.push({id: v.id, lang: v.lang, lines, refs});
  console.log(`${v.id}: ${lines.length} lines, longest ${Math.max(...lines.map((l) => l.reduce((n, [t]) => n + t.length, 0)))} chars, refs ${Object.keys(refs).join(', ') || 'none'}`);
}
fs.mkdirSync(path.dirname(path.resolve(outPath)), {recursive: true});
fs.writeFileSync(outPath, JSON.stringify(out) + '\n');
