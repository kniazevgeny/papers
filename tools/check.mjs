// node tools/check.mjs <slug>            check tags, quotes (found on their page) and links in a paper's notes
// node tools/check.mjs <slug> --dump 3   print page 3 text (to pick quotes from)
import fs from 'node:fs';
import * as pdfjs from '../vendor/pdfjs/pdf.min.mjs';
import { parseNotes, findQuote, KINDS, slugify } from '../lib.js';

pdfjs.GlobalWorkerOptions.workerSrc = new URL('../vendor/pdfjs/pdf.worker.min.mjs', import.meta.url).href;
const root = new URL('../', import.meta.url);
const [slug, flag, pageArg] = process.argv.slice(2);
const notesOf = s => parseNotes(fs.readFileSync(new URL(`${s}/notes.md`, root), 'utf8'));
const doc = await pdfjs.getDocument({ data: new Uint8Array(fs.readFileSync(new URL(`${slug}/paper.pdf`, root))), verbosity: 0 }).promise;
const pageItems = async n => (await (await doc.getPage(n)).getTextContent()).items.map(i => i.str + (i.hasEOL ? '\n' : ''));

if (flag === '--dump') {
  console.log((await pageItems(Number(pageArg))).join(''));
} else {
  const notes = notesOf(slug);
  const papers = JSON.parse(fs.readFileSync(new URL('papers.json', root), 'utf8')).map(p => p.slug);
  let bad = 0;
  for (const n of notes) {
    const problems = [];
    if (n.tag && !KINDS[n.tag]) problems.push(`unknown tag "${n.tag}" (use one of: ${Object.keys(KINDS).join(', ')})`);
    if (n.page < 1 || n.page > doc.numPages) problems.push(`page ${n.page} out of range`);
    else if (n.quote) {
      const m = findQuote(await pageItems(n.page), n.quote);
      if (!m) problems.push('quote not found');
      else if (!m.unique) problems.push('quote matches more than once (first is used)');
    }
    // The reader already sees this page next to the card; a cutout of it repeats what's in view.
    for (const [, p] of n.body.matchAll(/\(crop:(\d+)\//g)) {
      if (Math.abs(Number(p) - n.page) <= 1) problems.push(`crop of page ${p} duplicates what is beside the note; use an external image or a far-away page`);
    }
    // [x](#note-slug), [x](paper/) and [x](paper/#note-slug)
    for (const [, p = slug, hash] of n.body.matchAll(/\]\((?:([\w-]+)\/)?(?:#([\w-]+))?\)/g)) {
      const ok = papers.includes(p) && (!hash || (p === slug ? notes : notesOf(p)).some(t => slugify(t.title) === hash));
      if (!ok) problems.push(`broken link ${p}/${hash ? `#${hash}` : ''}`);
    }
    bad += problems.length;
    console.log(`${problems.length ? '✗' : '✓'} p${n.page} ${n.title}${problems.map(x => ` — ${x}`).join('')}`);
  }
  console.log(`${notes.length} notes, ${bad} problems`);
  process.exitCode = bad ? 1 : 0;
}
