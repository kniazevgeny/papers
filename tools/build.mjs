// node tools/build.mjs — writes <slug>/index.html for every paper in papers.json, so each paper
// has its own URL (/papers/<slug>/) on a static host. Rerun after adding a paper or editing index.html.
import fs from 'node:fs';

const root = new URL('../', import.meta.url);
const shell = fs.readFileSync(new URL('index.html', root), 'utf8').replace('<meta charset="utf-8">', '<meta charset="utf-8">\n  <base href="../">');
for (const { slug } of JSON.parse(fs.readFileSync(new URL('papers.json', root), 'utf8'))) {
  fs.writeFileSync(new URL(`${slug}/index.html`, root), shell);
  console.log(`${slug}/index.html`);
}
