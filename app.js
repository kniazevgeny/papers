import * as pdfjs from './vendor/pdfjs/pdf.min.mjs';
import { parseNotes, findQuote, KINDS, kindColor, slugify, clipFiles } from './lib.js';

pdfjs.GlobalWorkerOptions.workerSrc = new URL('./vendor/pdfjs/pdf.worker.min.mjs', import.meta.url).href;

const $ = s => document.querySelector(s);
const el = (tag, cls, text) => Object.assign(document.createElement(tag), cls ? { className: cls } : {}, text ? { textContent: text } : {});
const BAR = 56; // sticky header height, kept clear when scrolling to something
const GAP = 8;

const papers = await (await fetch('papers.json')).json();
// Each paper is served from its own folder, <slug>/index.html (made by tools/build.mjs), with <base href="../">.
const paper = papers.find(p => p.slug === location.pathname.split('/').filter(s => s && s !== 'index.html').at(-1));
if (paper) await openPaper(paper);
else showLibrary();

// Library: papers newest-first, grouped by the month they were added, with links between them.
async function showLibrary() {
  $('#title').textContent = 'Annotated papers';
  $('#bar .home').hidden = true; // it links to this page
  const lib = $('#library');
  lib.hidden = false;
  $('#bar').insertBefore(legend(Object.keys(KINDS)), $('#controls'));
  const notesOf = Object.fromEntries(await Promise.all(papers.map(async p =>
    [p.slug, parseNotes(await fetch(`${p.slug}/notes.md`).then(r => (r.ok ? r.text() : '')))])));
  const bySlug = Object.fromEntries(papers.map(p => [p.slug, p]));
  const linkRow = (label, items) => {
    const row = el('div', 'links', `${label} `);
    items.forEach(({ slug, why }, i) => {
      const a = el('a', '', bySlug[slug]?.short || slug);
      a.href = `${slug}/`;
      row.append(i ? '; ' : '', a, why ? ` — ${why}` : '');
    });
    return items.length ? row : '';
  };
  let month = '';
  for (const p of papers.toSorted((a, b) => (b.added || '').localeCompare(a.added || ''))) {
    const added = p.added && new Date(`${p.added}T00:00`);
    const m = added ? added.toLocaleDateString('en-US', { month: 'long', year: 'numeric' }) : 'Undated';
    if (m !== month) lib.append(el('h2', 'month', (month = m)));

    const href = `${p.slug}/`;
    const title = el('a', 'paper-title', p.short || p.title);
    title.href = href;
    const top = el('div', 'paper-top');
    top.append(title, el('time', '', added ? added.toLocaleDateString('en-US', { day: 'numeric', month: 'short' }) : ''));
    const meta = el('div', 'meta', [p.short && p.title, p.authors, p.year].filter(Boolean).join(' · '));
    if (p.url) meta.append(' · ', Object.assign(el('a', '', 'source ↗'), { href: p.url, target: '_blank' }));
    if (p.license) meta.append(' · ', el('span', '', p.license)); // credit required when we host the PDF

    const notes = notesOf[p.slug], foot = el('div', 'paper-foot'), dots = el('span', 'dots');
    for (const n of notes) dots.append(Object.assign(el('i'), { title: n.tag || '' }, { style: `background:${kindColor(n.tag)}` }));
    const read = localStorage[`page:${p.slug}`], total = localStorage[`pages:${p.slug}`];
    foot.append(dots, `${notes.length} notes`, read && total ? ` · read to p. ${read} of ${total}` : '');

    const followedBy = papers.flatMap(q => (q.builds_on || []).filter(l => l.slug === p.slug).map(l => ({ slug: q.slug, why: l.why })));
    const card = el('article', 'paper');
    card.append(top, meta, p.summary ? el('p', 'summary', p.summary) : '', foot,
      linkRow('Builds on', p.builds_on || []), linkRow('Followed by', followedBy));
    card.addEventListener('click', e => { if (!e.target.closest('a')) location.href = href; });
    lib.append(card);
  }
}

function legend(kinds) {
  const box = el('div', 'legend');
  for (const k of kinds) box.append(Object.assign(el('span', 'chip', k), { style: `--accent:${kindColor(k)}` }));
  return box;
}

async function openPaper(paper) {
  const base = `${paper.slug}/`;
  document.title = paper.short || paper.title;
  $('#title').textContent = paper.title;
  const status = el('p', 'loading', 'Loading PDF…');
  $('#doc').before(status);
  // "pdf" in papers.json: load from the source (arXiv allows cross-origin), so the site never republishes it.
  const task = pdfjs.getDocument(paper.pdf || new URL(base + 'paper.pdf', document.baseURI).href); // pdf.js ignores <base>
  task.onProgress = ({ loaded, total }) => {
    status.textContent = `Loading PDF… ${(loaded / 1e6).toFixed(1)}${total ? ` of ${(total / 1e6).toFixed(1)}` : ''} MB`;
  };
  const [doc, md] = await Promise.all([task.promise, fetch(base + 'notes.md').then(r => (r.ok ? r.text() : ''))]);
  status.remove();
  const pagesEl = $('#pages'), gutter = $('#gutter'), docEl = $('#doc');
  docEl.hidden = $('#controls').hidden = false;

  const pages = [];
  for (let n = 1; n <= doc.numPages; n++) {
    const page = await doc.getPage(n);
    const { width, height } = page.getViewport({ scale: 1 });
    const div = el('div', 'page');
    div.style.width = `calc(var(--scale-factor) * ${width}px)`;
    div.style.height = `calc(var(--scale-factor) * ${height}px)`;
    const hl = el('div', 'hl-layer'), text = el('div', 'textLayer');
    div.append(hl, text);
    pagesEl.append(div);
    pages.push({ n, page, div, hl, text, width, height });
  }
  localStorage[`pages:${paper.slug}`] = doc.numPages; // for "read to p. X of N" in the library

  // Phones, upright or sideways: pages fit the screen width and the open note sits in a bottom sheet (the gutter,
  // restyled in CSS). Their zoom is a multiple of that fit, remembered apart from the desktop zoom.
  const mobile = matchMedia('(max-width: 760px), (max-height: 500px) and (pointer: coarse)');
  const fit = () => Math.floor(((document.documentElement.clientWidth - 16) / pages[0].width) * 100) / 100;
  const bounds = () => (mobile.matches ? [fit(), 3 * fit()] : [0.5, 3]);
  const remembered = () => (mobile.matches ? fit() * (Number(localStorage['zoom:phone']) || 1)
    : Math.round((Number(localStorage.zoom) || Math.min(2, Math.max(0.8, (innerWidth - 480) / pages[0].width))) * 20) / 20);
  let scale = remembered();
  pagesEl.style.setProperty('--scale-factor', scale);
  $('#zoom-label').textContent = `${Math.round(scale * 100)}%`;

  // Canvases are painted only near the viewport and dropped when far away, to bound memory.
  const visible = new Set();
  const io = new IntersectionObserver(entries => {
    for (const e of entries) {
      const p = pages.find(p => p.div === e.target);
      if (e.isIntersecting) { visible.add(p); paint(p); }
      else { visible.delete(p); drop(p.canvas); p.canvas = null; p.painted = 0; }
    }
  }, { rootMargin: '150% 0px' });
  pages.forEach(p => io.observe(p.div));

  async function paint(p) {
    if (p.painting || p.painted === scale) return;
    p.painting = true;
    // iOS Safari leaves a canvas over 2^24 pixels blank: past that, draw fewer pixels and let CSS stretch them.
    const s = scale, vp = p.page.getViewport({ scale: Math.min(s * devicePixelRatio, Math.sqrt(2 ** 24 / (p.width * p.height))) });
    const canvas = el('canvas');
    canvas.width = Math.floor(vp.width);
    canvas.height = Math.floor(vp.height);
    try { await p.page.render({ canvasContext: canvas.getContext('2d'), viewport: vp }).promise; }
    finally { p.painting = false; }
    if (!visible.has(p)) return drop(canvas);
    drop(p.canvas);
    p.div.prepend(canvas);
    Object.assign(p, { canvas, painted: s });
    if (s !== scale) paint(p);
  }

  // Zeroing the size frees the pixels now; iOS otherwise holds on to them and soon refuses to draw more.
  function drop(canvas) {
    if (canvas) { canvas.width = canvas.height = 0; canvas.remove(); }
  }

  // Text layers scale with --scale-factor, so they are built once and survive zoom.
  for (const p of pages) {
    await new pdfjs.TextLayer({ textContentSource: p.page.streamTextContent(), container: p.text, viewport: p.page.getViewport({ scale }) }).render();
  }

  const notes = parseNotes(md);
  for (const note of notes) anchor(note, pages[note.page - 1]);
  notes.sort((a, b) => a.page - b.page || a.y - b.y);
  for (const note of notes) gutter.append(makeCard(note, base));
  $('#bar').insertBefore(legend(Object.keys(KINDS).filter(k => notes.some(n => n.tag === k))), $('#controls'));
  const wire = $('#wire path');

  let active = null, hovered = null;

  function setHover(note) {
    if (note === hovered) return;
    for (const n of [hovered, note]) if (n) [n.card, ...n.hls].forEach(x => x.classList.toggle('hover', n === note));
    pagesEl.classList.toggle('over-note', !!note);
    hovered = note;
  }

  function setActive(note) {
    if (active) [active.card, ...active.hls].forEach(x => x.classList.remove('active'));
    active = note === active ? null : note;
    if (active) {
      if (!active.rendered) renderBody(active, base, doc);
      [active.card, ...active.hls].forEach(x => x.classList.add('active'));
    }
    history.replaceState(null, '', location.pathname + (active ? `#${slugify(active.title)}` : '')); // full path: <base> would resolve a bare #hash to the library
    const tops = layoutCards();
    if (active && mobile.matches) {
      // The note opens in the bottom sheet; keep its highlight visible in the space above it.
      gutter.scrollTop = 0;
      const h = active.hls[0]?.getBoundingClientRect();
      if (h && (h.top < BAR || h.bottom > innerHeight * 0.45)) scrollTo({ top: scrollY + h.top - BAR - innerHeight * 0.12, behavior: 'smooth' });
      if (h && (h.left < 0 || h.right > innerWidth)) docEl.scrollBy({ left: h.left - 16, behavior: 'smooth' }); // zoomed in
    } else if (active) {
      const top = gutter.getBoundingClientRect().top + scrollY + tops[notes.indexOf(active)];
      if (top < scrollY + BAR || top + 120 > scrollY + innerHeight) scrollTo({ top: top - BAR - 80, behavior: 'smooth' });
    }
  }

  // Cards sit beside their anchors and stay within their note's page when they fit (reading goes
  // page by page). The open card keeps its anchor height if it can; the others move around it.
  function layoutCards() {
    if (mobile.matches) return (wire.setAttribute('d', ''), []); // bottom sheet: no positioning, no connector
    const tops = [], hs = notes.map(n => n.card.offsetHeight);
    for (const p of pages) {
      const idx = notes.flatMap((n, i) => (n.page === p.n ? [i] : []));
      if (!idx.length) continue;
      const pTop = p.div.offsetTop, pBot = pTop + p.div.offsetHeight;
      const want = i => Math.max(pTop, Math.min(pTop + notes[i].y * p.div.offsetHeight, pBot - hs[i]));
      const a = Math.max(idx.indexOf(notes.indexOf(active)), 0);
      for (let k = a, lim = -Infinity; k < idx.length; k++) lim = (tops[idx[k]] = Math.max(want(idx[k]), lim)) + hs[idx[k]] + GAP;
      for (let k = a - 1; k >= 0; k--) tops[idx[k]] = Math.min(want(idx[k]), tops[idx[k + 1]] - GAP - hs[idx[k]]);
      // squeeze back inside the page: up from its bottom, then down from its top
      for (let k = idx.length - 1, lim = pBot; k >= 0; k--) lim = (tops[idx[k]] = Math.min(tops[idx[k]], lim - hs[idx[k]])) - GAP;
      for (let k = 0, lim = pTop; k < idx.length; k++) lim = (tops[idx[k]] = Math.max(tops[idx[k]], lim)) + hs[idx[k]] + GAP;
    }
    for (let i = 0, bottom = -GAP; i < notes.length; i++) { // a page too full spills over, but cards never overlap
      tops[i] = Math.max(tops[i], bottom + GAP);
      bottom = tops[i] + hs[i];
      notes[i].card.style.top = `${tops[i]}px`;
    }
    drawWire(tops);
    return tops;
  }

  // A curve from the open note's highlight to its card, in the note's color.
  function drawWire(tops) {
    if (!active?.hls.length) return wire.setAttribute('d', '');
    const d = $('#doc').getBoundingClientRect(), h = active.hls[0].getBoundingClientRect(), g = gutter.getBoundingClientRect();
    const x1 = h.right - d.left, y1 = h.top + h.height / 2 - d.top;
    const x2 = g.left - d.left, y2 = g.top - d.top + tops[notes.indexOf(active)] + 24, dx = (x2 - x1) / 2;
    wire.setAttribute('d', `M${x1},${y1} C${x1 + dx},${y1} ${x2 - dx},${y2} ${x2},${y2}`);
    wire.style.stroke = kindColor(active.tag);
  }

  function noteAt(e) {
    const div = e.target.closest?.('.page');
    if (!div) return null;
    const box = div.getBoundingClientRect(), x = (e.clientX - box.left) / box.width, y = (e.clientY - box.top) / box.height;
    const n = pages.findIndex(p => p.div === div) + 1;
    return notes.find(note => note.page === n && note.rects.some(r => x >= r.x && x <= r.x + r.w && y >= r.y && y <= r.y + r.h)) || null;
  }

  // Highlights sit under the text layer so text stays selectable; clicks are hit-tested instead.
  pagesEl.addEventListener('pointermove', e => setHover(noteAt(e)));
  pagesEl.addEventListener('pointerleave', () => setHover(null));
  pagesEl.addEventListener('click', e => {
    const note = getSelection().isCollapsed && noteAt(e);
    if (note) setActive(note);
  });
  const ro = new ResizeObserver(() => layoutCards()); // card bodies grow when fonts and images load
  for (const note of notes) {
    ro.observe(note.card);
    const i = notes.indexOf(note), [prev, next] = [notes[i - 1], notes[i + 1]];
    note.card.querySelector('.card-toggle').addEventListener('click', () => setActive(note));
    note.card.querySelector('.close').addEventListener('click', () => setActive(note));
    Object.assign(note.card.querySelector('.prev'), { disabled: !prev, onclick: () => setActive(prev) });
    Object.assign(note.card.querySelector('.next'), { disabled: !next, onclick: () => setActive(next) });
    note.card.querySelector('.link').addEventListener('click', e => {
      const url = location.origin + location.pathname + '#' + slugify(note.title);
      navigator.clipboard?.writeText(url).then(() => { e.target.textContent = '✓'; setTimeout(() => (e.target.textContent = '#'), 1200); });
    });
    note.card.addEventListener('pointerenter', () => setHover(note));
    note.card.addEventListener('pointerleave', () => setHover(null));
  }
  addEventListener('keydown', e => {
    if (!active || e.target.closest?.('input, textarea')) return;
    if (e.key === 'Escape') setActive(active);
    if (e.key === 'j') active.card.querySelector('.next').click();
    if (e.key === 'k') active.card.querySelector('.prev').click();
  });
  let phone = mobile.matches, width = innerWidth;
  addEventListener('resize', () => {
    // A phone turned sideways refits its pages (a height change alone is the URL bar sliding); crossing between
    // phone and desktop layout switches to that layout's zoom.
    if (mobile.matches !== phone || (phone && innerWidth !== width)) setScale(remembered());
    [phone, width] = [mobile.matches, innerWidth];
    layoutCards();
  });
  // #note-slug opens that note: shared links, and [text](#slug) links between notes.
  const openFromHash = () => {
    const note = notes.find(n => slugify(n.title) === decodeURIComponent(location.hash.slice(1)));
    if (note && note !== active) setActive(note);
  };
  addEventListener('hashchange', openFromHash);

  function currentPage() {
    return pages.findLast(p => p.div.getBoundingClientRect().top < innerHeight / 3) || pages[0];
  }

  // The point of the page at (x, y) on screen stays there: the top left of the view for the buttons, the fingers for a pinch.
  function setScale(s, x = 0, y = BAR) {
    const [min, max] = bounds();
    s = Math.min(max, Math.max(min, s));
    const p = pages.findLast(p => p.div.getBoundingClientRect().top <= y) || pages[0], a = p.div.getBoundingClientRect();
    const fx = (x - a.left) / a.width, fy = (y - a.top) / a.height;
    scale = s;
    if (mobile.matches) localStorage['zoom:phone'] = s / fit();
    else localStorage.zoom = s;
    pagesEl.style.setProperty('--scale-factor', s);
    $('#zoom-label').textContent = `${Math.round(s * 100)}%`;
    const b = p.div.getBoundingClientRect(), dx = b.left + fx * b.width - x;
    docEl.scrollLeft += dx; // sideways, #doc scrolls on phones and the window on desktop; the other one can't move
    scrollBy(dx, b.top + fy * b.height - y);
    layoutCards();
    visible.forEach(paint);
  }
  // Phones step by half the fitted width, so − lands back on the fit; desktop by 10%.
  const zoomBy = dir => setScale(mobile.matches ? (fit() * (Math.round((scale / fit()) * 2) + dir)) / 2 : Math.round((scale + dir * 0.1) * 20) / 20);
  $('#zoom-in').onclick = () => zoomBy(1);
  $('#zoom-out').onclick = () => zoomBy(-1);

  // A pinch on a phone zooms the pages, not the whole screen, so the header and the note sheet keep their size.
  // The pages stretch under the fingers and are redrawn sharp when they lift.
  let pinch = null;
  const spread = ([a, b]) => Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY);
  docEl.addEventListener('touchstart', e => {
    if (e.touches.length !== 2 || !mobile.matches || e.target.closest('#gutter')) return; // the sheet is inside #doc
    const [a, b] = e.touches, r = pagesEl.getBoundingClientRect();
    pinch = { x: (a.clientX + b.clientX) / 2, y: (a.clientY + b.clientY) / 2, d: spread(e.touches), k: 1 };
    pagesEl.style.transformOrigin = `${pinch.x - r.left}px ${pinch.y - r.top}px`;
  });
  docEl.addEventListener('touchmove', e => {
    if (!pinch || e.touches.length !== 2) return;
    e.preventDefault(); // no browser zoom or scroll under a pinch
    const [min, max] = bounds();
    pinch.k = Math.min(max / scale, Math.max(min / scale, spread(e.touches) / pinch.d));
    pagesEl.style.transform = `scale(${pinch.k})`;
  }, { passive: false });
  const endPinch = () => {
    if (!pinch) return;
    pagesEl.style.transform = '';
    setScale(scale * pinch.k, pinch.x, pinch.y);
    pinch = null;
  };
  docEl.addEventListener('touchend', endPinch);
  docEl.addEventListener('touchcancel', endPinch);

  const posKey = `page:${paper.slug}`;
  let ticking = false;
  addEventListener('scroll', () => {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(() => {
      ticking = false;
      const n = currentPage().n;
      $('#pageno').textContent = `p. ${n} / ${pages.length}`;
      localStorage[posKey] = n;
    });
  });

  layoutCards();
  const saved = pages[Number(localStorage[posKey]) - 1];
  if (saved) scrollTo(0, saved.div.getBoundingClientRect().top + scrollY - BAR);
  openFromHash();
  $('#pageno').textContent = `p. ${currentPage().n} / ${pages.length}`;
  requestAnimationFrame(() => gutter.classList.add('animate')); // no slide-in on first layout
}

function anchor(note, p) {
  note.rects = [];
  note.hls = [];
  note.y = 0.04;
  if (!p) { note.lost = `page ${note.page} does not exist`; note.page = 1; return; }
  if (!note.quote) return;
  const spans = [...p.text.querySelectorAll('span')].filter(s => s.firstChild?.nodeType === Node.TEXT_NODE);
  const m = findQuote(spans.map(s => s.firstChild.data), note.quote);
  if (!m) { note.lost = 'quote not found on this page'; console.warn(`[notes] "${note.title}": ${note.lost}`); return; }
  const range = document.createRange();
  range.setStart(spans[m.si].firstChild, m.so);
  range.setEnd(spans[m.ei].firstChild, m.eo);
  const box = p.div.getBoundingClientRect();
  note.rects = mergeLines([...range.getClientRects()].filter(r => r.width > 0 && r.height > 0).map(r => ({
    x: (r.left - box.left) / box.width, y: (r.top - box.top) / box.height, w: r.width / box.width, h: r.height / box.height,
  })));
  note.y = Math.max(0, note.rects[0].y - 0.005);
  for (const r of note.rects) {
    const d = el('div', 'hl');
    d.style.setProperty('--accent', kindColor(note.tag));
    Object.assign(d.style, { left: `${r.x * 100}%`, top: `${r.y * 100}%`, width: `${r.w * 100}%`, height: `${r.h * 100}%` });
    p.hl.append(d);
    note.hls.push(d);
  }
}

// A range over many text-layer spans yields one box per span; join boxes on the same line.
function mergeLines(rects) {
  rects.sort((a, b) => a.y - b.y || a.x - b.x);
  const out = [];
  for (const r of rects) {
    const cur = out.at(-1);
    if (cur && Math.abs(r.y + r.h / 2 - (cur.y + cur.h / 2)) < cur.h / 2 && r.x <= cur.x + cur.w + 0.02) {
      const x2 = Math.max(cur.x + cur.w, r.x + r.w), y2 = Math.max(cur.y + cur.h, r.y + r.h);
      cur.x = Math.min(cur.x, r.x); cur.y = Math.min(cur.y, r.y);
      cur.w = x2 - cur.x; cur.h = y2 - cur.y;
    } else out.push({ ...r });
  }
  return out;
}

function makeCard(note) {
  const card = el('article', 'card' + (note.lost ? ' lost' : ''));
  card.style.setProperty('--accent', kindColor(note.tag));
  const toggle = el('button', 'card-toggle');
  const meta = el('span', 'card-meta');
  meta.append(el('span', 'pg', `p. ${note.page}`), note.lost ? ` · ⚠ ${note.lost}` : '');
  if (note.topic) meta.prepend(el('span', 'topic', note.topic), ' · ');
  if (note.tag) meta.prepend(el('b', 'kind', note.tag), ' · ');
  toggle.append(meta, el('span', 'card-title', note.title));
  const nav = el('div', 'card-nav');
  for (const [cls, label, text] of [['link', 'Copy link to this note', '#'], ['prev', 'Previous note (k)', '↑'], ['next', 'Next note (j)', '↓'], ['close', 'Close (Esc)', '×']]) {
    nav.append(Object.assign(el('button', cls, text), { title: label, ariaLabel: label }));
  }
  const head = el('div', 'card-head');
  head.append(toggle, nav);
  card.append(head, el('div', 'card-body'));
  note.card = card;
  return card;
}

// Images: ![caption](file.png) from the paper folder, or ![caption](crop:PAGE/x,y,w,h), a region of
// this paper's PDF in page fractions (find them with tools/where.mjs), rendered sharp from the PDF.
// Clips: ![caption](anim/name.webm), a short looping animation (see clipFiles in lib.js).
function renderBody(note, base, doc) {
  const body = note.card.querySelector('.card-body');
  // Paths are set below: a bare src would be fetched at once, as written and relative to <base> (the library folder).
  body.innerHTML = renderMarkdown(note.body).replace(/<img src="/g, '<img data-src="');
  const at = f => (/^([a-z]+:|\/)/i.test(f) ? f : base + f); // a bare path is a file in the paper's folder
  for (const img of body.querySelectorAll('img')) {
    const src = img.dataset.src || '', crop = src.match(/^crop:(\d+)\/([\d.]+),([\d.]+),([\d.]+),([\d.]+)$/);
    const fig = el('figure'), p = img.parentElement, clip = clipFiles(src);
    (p.tagName === 'P' && p.childNodes.length === 1 ? p : img).replaceWith(fig);
    if (crop) fig.append(cropCanvas(doc, ...crop.slice(1).map(Number)));
    else if (clip) fig.append(clipVideo(clip.map(at)));
    else {
      img.src = at(src);
      fig.append(img);
    }
    // A clip is a simplified drawing; say so, so it is never read as the paper's own figure or data.
    if (clip || img.alt) {
      const caption = el('figcaption');
      if (clip) caption.append(el('i', '', 'Illustration.'), img.alt ? ' ' : '');
      caption.append(img.alt);
      fig.append(caption);
    }
  }
  for (const a of body.querySelectorAll('a[href^="http"]')) a.target = '_blank';
  // <base href="../"> would send #note links to the library; keep them on this page.
  for (const a of body.querySelectorAll('a[href^="#"]')) a.setAttribute('href', location.pathname + a.getAttribute('href'));
  note.rendered = true;
}

function clipVideo([webm, mp4, poster]) {
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches; // then: the poster, and controls to play on request
  // defaultMuted is the muted attribute: some browsers look at it, not at the property, before they autoplay.
  const v = Object.assign(el('video'), { muted: true, defaultMuted: true, loop: true, playsInline: true, poster, autoplay: !still, controls: still });
  for (const [src, type] of [[webm, 'video/webm'], [mp4, 'video/mp4']]) v.append(Object.assign(el('source'), { src, type }));
  return v;
}

function cropCanvas(doc, n, x, y, w, h) {
  const canvas = el('canvas', 'crop');
  canvas.style.aspectRatio = '2'; // placeholder until the page renders
  doc.getPage(n).then(page => {
    const { width: W, height: H } = page.getViewport({ scale: 1 }), s = (700 * devicePixelRatio) / (w * W); // ~700 CSS px wide
    canvas.width = Math.round(w * W * s);
    canvas.height = Math.round(h * H * s);
    canvas.style.aspectRatio = `${canvas.width} / ${canvas.height}`;
    return page.render({ canvasContext: canvas.getContext('2d'), viewport: page.getViewport({ scale: s, offsetX: -x * W * s, offsetY: -y * H * s }) }).promise;
  }).catch(e => console.warn('[notes] crop failed:', e));
  return canvas;
}

// Math is pulled out before Markdown so marked can't mangle `_` and `*` inside it.
// shortcut: a `$` inside code spans is also treated as math; escape it as \$ if that ever matters.
function renderMarkdown(md) {
  const math = [];
  const stash = (tex, displayMode) => `@@MATH${math.push({ tex, displayMode }) - 1}@@`;
  md = md
    .replace(/\$\$([\s\S]+?)\$\$|\\\[([\s\S]+?)\\\]/g, (_, a, b) => stash(a ?? b, true))
    .replace(/\\\((.+?)\\\)|(?<![\\$])\$([^\s$](?:[^$\n]*?[^\s$\\])?)\$/g, (_, a, b) => stash(a ?? b, false));
  // marked leaves " unescaped in alt="…", which cut a clip caption off at its first quote
  md = md.replace(/!\[([^\]]*)\]\(/g, (_, alt) => `![${alt.replaceAll('"', '&quot;')}](`);
  return marked.parse(md).replace(/@@MATH(\d+)@@/g, (_, i) =>
    katex.renderToString(math[i].tex, { displayMode: math[i].displayMode, throwOnError: false }));
}
