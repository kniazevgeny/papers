// Shared by the viewer (app.js) and the checker (tools/check.mjs).

// Notes file: text before the first "## " is ignored. Each note is
//   ## Title
//   page: 3
//   quote: exact words from the PDF (optional; without it the note pins to the page top)
//   tag: one of KINDS below (optional; sets the color)
//   topic: free-text subject, e.g. Architecture, Hardware, Loss (optional; shown next to the kind)
//   <blank line>
//   Markdown body with $math$ / $math$. Use ### or deeper for headings inside a body.
//   Link another note with [text](#note-title-slug), another paper with [text](other-slug/#note-title-slug).
//   Embed a looping clip with ![caption](anim/name.webm); see clipFiles below.
//   Don't reproduce the paper's tables or figures in a card, the page is beside it; keep only the numbers the point needs.
//   Keep a note, captions included, under ~120 words; captions ≤ ~25 words; at most one display equation beside a clip.
//   Split a longer note into notes with their own quotes. A caption can't hold a straight double quote (marked cuts it off there).

// A fixed set of note kinds, so a color means the same thing in every paper.
export const KINDS = {
  'Context': '#5b66f1',   // history, prior work, where the paper sits
  'Core idea': '#e0b000', // the main mechanism, intuition
  'Method': '#22a39f',    // training / evaluation details, how it is done
  'Math': '#8a63c7',      // equations unpacked
  'Result': '#3fae4f',    // findings, ablations, numbers worth remembering
  'Caveat': '#e15c75',    // gotchas, misleading claims, limits
};
export const kindColor = tag => KINDS[tag] || '#9a968c';

// "Why throw away the projection head?" -> "why-throw-away-the-projection-head"
export const slugify = s => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

// A clip is an image whose path ends in .webm: ![caption](anim/name.webm). It is rendered offline
// (anim-src/) into three files side by side: name.webm, name.mp4 (for browsers without WebM) and
// name.png (its first frame, the poster). Returns those paths, or null for an ordinary image.
export const clipFiles = src => (src.endsWith('.webm') ? ['.webm', '.mp4', '.png'].map(ext => src.slice(0, -5) + ext) : null);

// Words on a card: the body with the captions of its ![caption](file) embeds, not bare Markdown marks (###, -, |) or file paths.
// A card should fit a phone screen.
export const noteWords = body => body.replace(/!\[([^\]]*)\]\([^)]*\)/g, ' $1 ').split(/\s+/).filter(w => /[\p{L}\p{N}]/u.test(w)).length;

export function parseNotes(md) {
  return md.split(/^## /m).slice(1).map(block => {
    const lines = block.split('\n');
    const note = { title: lines.shift().trim() };
    while (lines.length && /^\w+:/.test(lines[0])) {
      const [, key, value] = lines.shift().match(/^(\w+):\s*(.*)$/);
      note[key] = value.trim();
    }
    note.page = Number(note.page) || 1;
    note.body = lines.join('\n').trim();
    return note;
  });
}

// PDF text is split into items with arbitrary spaces, line-break hyphens and ligatures,
// so matching ignores whitespace and hyphens and compares NFKC-folded, lowercased text.
const SKIP = /[\s\-\u00ad\u2010\u2011]/;
const fold = ch => ch.normalize('NFKC').toLowerCase().replace(/[‘’]/g, "'").replace(/[“”]/g, '"');

// pieces: the page's text items in order. Returns the match as item/offset pairs, or null.
export function findQuote(pieces, quote) {
  let hay = '';
  const map = [];
  pieces.forEach((s, i) => {
    for (let j = 0; j < s.length;) {
      const cp = String.fromCodePoint(s.codePointAt(j));
      for (const c of fold(cp).split('')) if (!SKIP.test(c)) { hay += c; map.push([i, j, j + cp.length]); }
      j += cp.length;
    }
  });
  const needle = [...fold(quote)].filter(c => !SKIP.test(c)).join('');
  const k = needle ? hay.indexOf(needle) : -1;
  if (k < 0) return null;
  const [si, so] = map[k], [ei, , eo] = map[k + needle.length - 1];
  return { si, so, ei, eo, unique: hay.indexOf(needle, k + 1) < 0 };
}
