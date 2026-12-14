// node tools/check.mjs                   check every paper in papers.json
// node tools/check.mjs <slug>            check tags, quotes (found on their page), links and image/clip files in a paper's notes;
//                                        warn (⚠, not a problem) about notes over 140 words, captions included
// node tools/check.mjs <slug> --dump 3   print page 3 text (to pick quotes from)
import fs from 'node:fs';
import * as pdfjs from '../vendor/pdfjs/pdf.min.mjs';
import { parseNotes, findQuote, KINDS, slugify, clipFiles, noteWords } from '../lib.js';

pdfjs.GlobalWorkerOptions.workerSrc = new URL('../vendor/pdfjs/pdf.worker.min.mjs', import.meta.url).href;
const root = new URL('../', import.meta.url);
const [slug, flag, pageArg] = process.argv.slice(2);
const papers = JSON.parse(fs.readFileSync(new URL('papers.json', root), 'utf8'));
const slugs = papers.map(p => p.slug);
const notesOf = s => {
  const file = new URL(`${s}/notes.md`, root);
  return fs.existsSync(file) ? parseNotes(fs.readFileSync(file, 'utf8')) : [];
};
// The local copy is gitignored for papers loaded from their source, so it can be missing.
const openPdf = s => {
  const file = new URL(`${s}/paper.pdf`, root);
  if (!fs.existsSync(file)) return null;
  return pdfjs.getDocument({ data: new Uint8Array(fs.readFileSync(file)), verbosity: 0 }).promise;
};
const pageItems = async (doc, n) => (await (await doc.getPage(n)).getTextContent()).items.map(i => i.str + (i.hasEOL ? '\n' : ''));
const source = s => papers.find(p => p.slug === s)?.pdf;
const missing = s => `${s}/paper.pdf is missing; download it${source(s) ? ` from ${source(s)}` : ''} to check quotes`;

async function check(slug) {
  const notes = notesOf(slug), doc = await openPdf(slug);
  let bad = 0, warned = 0;
  // A paper loaded from its source keeps no committed copy (see .gitignore), so a missing local PDF
  // only means quotes went unchecked. Without a "pdf" source the site itself needs the file: that is an error.
  if (!doc && source(slug)) console.log(`⚠ ${missing(slug)}`);
  else if (!doc) { bad++; console.log(`✗ ${missing(slug)}`); }
  for (const n of notes) {
    const problems = [];
    if (n.tag && !KINDS[n.tag]) problems.push(`unknown tag "${n.tag}" (use one of: ${Object.keys(KINDS).join(', ')})`);
    if (doc && (n.page < 1 || n.page > doc.numPages)) problems.push(`page ${n.page} out of range`);
    else if (doc && n.quote) {
      const m = findQuote(await pageItems(doc, n.page), n.quote);
      if (!m) problems.push('quote not found');
      else if (!m.unique) problems.push('quote matches more than once (first is used)');
    }
    // The reader already sees this page next to the card; a cutout of it repeats what's in view.
    for (const [, p] of n.body.matchAll(/\(crop:(\d+)\//g)) {
      if (Math.abs(Number(p) - n.page) <= 1) problems.push(`crop of page ${p} duplicates what is beside the note; use an external image or a far-away page`);
    }
    // ![caption](file) from the paper folder: the file must exist, and a clip needs all three of its files.
    for (const [, src] of n.body.matchAll(/!\[.*?\]\(([^)\s]+)/g)) {
      if (/^([a-z]+:|\/)/i.test(src)) continue; // crop:, http: and absolute paths are not files in this folder
      for (const f of clipFiles(src) || [src]) if (!fs.existsSync(new URL(`${slug}/${f}`, root))) problems.push(`missing file ${slug}/${f}`);
    }
    // Display math is $ on its own line; a lone $ there pairs with the wrong inline $ and garbles the card.
    if (/^\$[ \t]*$/m.test(n.body)) problems.push('a line with a single $: display math needs $$');
    // [x](#note-slug), [x](paper/) and [x](paper/#note-slug)
    for (const [, p = slug, hash] of n.body.matchAll(/\]\((?:([\w-]+)\/)?(?:#([\w-]+))?\)/g)) {
      const ok = slugs.includes(p) && (!hash || (p === slug ? notes : notesOf(p)).some(t => slugify(t.title) === hash));
      if (!ok) problems.push(`broken link ${p}/${hash ? `#${hash}` : ''}`);
    }
    // marked v15 leaves a " in alt text unescaped, so the caption ends there.
    for (const [, cap] of n.body.matchAll(/!\[([^\]]*)\]\(/g)) if (cap.includes('"')) problems.push(`caption has a " and would be cut off there; use ’ or “ ”`);
    // A warning, not a problem: a long card doesn't fit a phone screen; split it into notes with their own quotes.
    const words = noteWords(n.body), long = words > 140 ? [`${words} words with captions; split it or shorten captions (aim for ~120)`] : [];
    bad += problems.length;
    warned += long.length;
    console.log(`${problems.length ? '✗' : long.length ? '⚠' : '✓'} p${n.page} ${n.title}${[...problems, ...long].map(x => ` — ${x}`).join('')}`);
  }
  console.log(`${notes.length} notes, ${bad} problems${warned ? `, ${warned} long notes` : ''}`);
  return bad;
}

if (flag === '--dump') {
  const doc = await openPdf(slug);
  if (doc) console.log((await pageItems(doc, Number(pageArg))).join(''));
  else { console.error(missing(slug)); process.exitCode = 1; }
} else if (slug && !slugs.includes(slug)) {
  console.error(`unknown paper "${slug}" (papers.json has: ${slugs.join(', ')})`);
  process.exitCode = 1;
} else {
  let bad = 0;
  for (const s of slug ? [slug] : slugs) {
    if (!slug) console.log(`\n${s}`);
    bad += await check(s);
  }
  if (!slug) console.log(`\n${slugs.length} papers, ${bad} problems`);
  process.exitCode = bad ? 1 : 0;
}
