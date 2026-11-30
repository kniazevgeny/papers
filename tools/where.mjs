// node tools/where.mjs <slug> <page> — each text line with its top/bottom as page fractions,
// for picking crop:PAGE/x,y,w,h figure boxes in notes.
import fs from 'node:fs';
import * as pdfjs from '../vendor/pdfjs/pdf.min.mjs';

pdfjs.GlobalWorkerOptions.workerSrc = new URL('../vendor/pdfjs/pdf.worker.min.mjs', import.meta.url).href;
const [slug, n] = process.argv.slice(2);
const doc = await pdfjs.getDocument({ data: new Uint8Array(fs.readFileSync(new URL(`../${slug}/paper.pdf`, import.meta.url))), verbosity: 0 }).promise;
const page = await doc.getPage(Number(n));
const { width: W, height: H } = page.getViewport({ scale: 1 });
for (const i of (await page.getTextContent()).items) {
  if (!i.str.trim()) continue;
  const x = i.transform[4] / W, top = 1 - (i.transform[5] + i.height) / H, bottom = 1 - i.transform[5] / H;
  console.log(`x ${x.toFixed(3)}–${((i.transform[4] + i.width) / W).toFixed(3)}  y ${top.toFixed(3)}–${bottom.toFixed(3)}  ${i.str.slice(0, 60)}`);
}
