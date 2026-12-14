// node --test tools/lib.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { parseNotes, findQuote, clipFiles, noteWords } from '../lib.js';

test('noteWords counts body and caption words, leaving out file paths', () => {
  assert.equal(noteWords('One two $x^2$\n\n### three\n- four | 5 |'), 6);
  assert.equal(noteWords('Before.\n\n![A long caption (with parens), many words](anim/a.webm)\n\nAfter [a link](#b).'), 11);
  assert.equal(noteWords('![](figure.png)'), 0);
  assert.equal(noteWords(''), 0);
});

test('clipFiles names the three files of a clip, and leaves ordinary images alone', () => {
  assert.deepEqual(clipFiles('anim/dice.webm'), ['anim/dice.webm', 'anim/dice.mp4', 'anim/dice.png']);
  assert.equal(clipFiles('figure.png'), null);
  assert.equal(clipFiles('crop:3/0.1,0.2,0.5,0.3'), null);
});

test('findQuote spans items, line-break hyphens, ligatures and math italics', () => {
  const pieces = ['We simplify con-', '', 'trastive self-', 'super', 'vised ﬁne tuning of 𝑥 here'];
  assert.deepEqual(findQuote(pieces, 'contrastive self supervised'), { si: 0, so: 12, ei: 4, eo: 5, unique: true });
  const fine = findQuote(pieces, 'fine tuning of x');
  assert.equal(pieces[fine.si].slice(fine.so, fine.so + 1), 'ﬁ');
  assert.equal(pieces[fine.ei].slice(fine.eo - 2, fine.eo), '𝑥');
  assert.equal(findQuote(pieces, 'not on this page'), null);
  assert.equal(findQuote(pieces, '   '), null);
  assert.equal(findQuote(['a b', 'a b'], 'ab').unique, false);
});

test('parseNotes reads headers and body, ignores preamble', () => {
  const [a, b] = parseNotes('preamble\n## One\npage: 3\nquote: some words\n\nBody $x$\n### sub\n## Two\nno header\n');
  assert.deepEqual({ ...a }, { title: 'One', page: 3, quote: 'some words', body: 'Body $x$\n### sub' });
  assert.equal(b.page, 1);
  assert.equal(b.body, 'no header');
});
