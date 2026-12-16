// What only a browser sees: overlaps, text outside its box or the canvas, a still frame that is
// incomplete, CPU use. Also writes a contact sheet, so a person or an agent can look at the motion.
import fs from 'node:fs/promises';
import path from 'node:path';
import { parseArgs } from 'node:util';
import { openBrowser, openScene, seek } from './browser.mjs';

const { values, positionals: files } = parseArgs({ allowPositionals: true, options: {
  sheet: { type: 'string', default: 'contact-sheet.png' }, cpu: { type: 'boolean', default: false } } });
const MAX_CPU = 12;

// Runs in the page. `strict` also counts text that is still fading in.
function findProblems({ w, h, scale, still }) {
  const opacity = el => {
    let o = 1;
    for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.display === 'none' || s.visibility === 'hidden') return 0;
      o *= Number(s.opacity);
    }
    return o;
  };
  const texts = [...document.querySelectorAll('text')].map(el => ({ el, o: opacity(el), b: el.getBoundingClientRect(), t: el.textContent.trim() }))
    .filter(x => x.t && x.o > .25 && x.b.width > 1);
  const out = [];
  const label = x => JSON.stringify(x.t.slice(0, 42));
  for (const x of texts) {
    if (x.b.left < 0 || x.b.top < 0 || x.b.right > w || x.b.bottom > h) out.push(`OUTSIDE ${label(x)} leaves the canvas`);
    if (x.el.dataset.box) {
      const [bx, , bw] = x.el.dataset.box.split(' ').map(Number);
      const m = x.el.getCTM();
      const left = bx * m.a + m.e, right = (bx + bw) * m.a + m.e;
      if (x.b.left < left - 3 * scale || x.b.right > right + 3 * scale) out.push(`CUT ${label(x)} is wider than its box by ${Math.round(Math.max(left - x.b.left, x.b.right - right))}px`);
    }
  }
  for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length; j++) {
    const a = texts[i].b, b = texts[j].b;
    const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left), oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    if (ox > 3 && oy > Math.min(a.height, b.height) * .35) out.push(`OVERLAP ${label(texts[i])} and ${label(texts[j])}`);
  }
  if (still) {
    for (const el of document.querySelectorAll('text')) {
      const fading = el.closest('[opacity="0"]');
      if (!fading && opacity(el) < .99) out.push(`STILL ${JSON.stringify(el.textContent.slice(0, 42))} is missing when nothing moves`);
    }
  }
  return out;
}

async function cpu(browser, file) {
  const page = await browser.newPage({ viewport: { width: 900, height: 900 } });
  try {
    const session = await page.context().newCDPSession(page);
    await session.send('Performance.enable');
    const data = (await fs.readFile(file)).toString('base64');
    await page.setContent(`<img style="width:100%" src="data:image/svg+xml;base64,${data}">`);
    await page.waitForTimeout(1200);
    const read = async () => (await session.send('Performance.getMetrics')).metrics.find(m => m.name === 'TaskDuration').value;
    const start = await read();
    await page.waitForTimeout(3000);
    return Math.round((await read() - start) / 3 * 100);
  } finally { await page.close(); }
}

// One sheet per format, at a size where text can be read.
async function sheet(browser, rows, target, cell) {
  const page = await browser.newPage({ viewport: { width: 1640, height: 300 } });
  try {
    const figure = f => `<figure><img src="data:image/jpeg;base64,${f.image}"><figcaption>${f.at}</figcaption></figure>`;
    await page.setContent(`<style>body{margin:0;padding:12px;background:#d4d4d8;font:13px system-ui}h2{font-size:14px;margin:10px 0 6px}section{display:flex;flex-wrap:wrap;gap:8px}figure{margin:0;width:${cell}px;background:#fff}img{width:100%;display:block}figcaption{padding:3px 6px}</style>`
      + rows.map(r => `<h2>${r.name}</h2><section>${r.frames.map(figure).join('')}</section>`).join(''));
    await page.evaluate(() => Promise.all([...document.images].map(i => i.decode())));
    await fs.mkdir(path.dirname(path.resolve(target)), { recursive: true });
    await page.screenshot({ path: target, fullPage: true });
  } finally { await page.close(); }
}

const browser = await openBrowser();
let problems = 0;
const rows = [], seen = new Set();
try {
  for (const file of files) {
    const { page, w, h, ms, scale } = await openScene(browser, file);
    const found = new Map(), frames = [];
    try {
      const last = Math.max(0, ms - 600);
      for (let t = 120; t < ms; t += Math.max(250, ms / 48)) {
        await seek(page, t);
        for (const p of await page.evaluate(findProblems, { w, h, scale, still: false })) if (!found.has(p)) found.set(p, `${(t / 1000).toFixed(1)}s`);
      }
      // Every step of the first variant of a scene; of the others (theme, language), only the finished frame.
      const tall = w < 600, scene = `${path.basename(file).split('-').slice(0, 2).join('-')}/${tall}`;
      const steps = await page.evaluate(() => (document.documentElement.dataset.steps || '').split(' ').filter(Boolean).map(Number));
      const ends = steps.length ? steps.map((t, i) => Math.min(last, ((steps[i + 1] ?? Infinity) - .35) * 1000)) : [last * .3, last * .6, last];
      const shots = seen.has(scene) ? [] : [0, ...ends];
      seen.add(scene);
      for (const t of shots) {
        await seek(page, t);
        frames.push({ at: `${(t / 1000).toFixed(1)}s`, image: (await page.screenshot({ type: 'jpeg', quality: 82 })).toString('base64') });
      }
      await page.emulateMedia({ reducedMotion: 'reduce' });
      for (const p of await page.evaluate(findProblems, { w, h, scale, still: true })) if (!found.has(p)) found.set(p, 'still frame');
      frames.push({ at: 'still frame', image: (await page.screenshot({ type: 'jpeg', quality: 82 })).toString('base64') });
    } finally { await page.close(); }
    let load = '';
    if (values.cpu) {
      let used = await cpu(browser, file);
      if (used > MAX_CPU) used = Math.min(used, await cpu(browser, file)); // a busy machine inflates one reading
      load = `, CPU ${used}%`;
      if (used > MAX_CPU) found.set(`HEAVY uses ${used}% of a core, above ${MAX_CPU}%`, 'playing');
    }
    for (const [p, at] of found) console.error(`${path.basename(file)} (${at}): ${p}`);
    problems += found.size;
    console.log(`${found.size ? 'FIX' : 'ok '} ${path.basename(file)}: ${found.size} problem(s)${load}`);
    rows.push({ name: path.basename(file), frames, tall: w < 600 });
  }
  for (const [format, tall, cell] of [['wide', false, 800], ['tall', true, 316]]) {
    const some = rows.filter(r => r.tall === tall);
    if (!some.length) continue;
    const target = values.sheet.replace(/(\.\w+)?$/, (_, ext) => `-${format}${ext || '.png'}`);
    await sheet(browser, some, target, cell);
    console.log(`Contact sheet: ${target}`);
  }
} finally { await browser.close(); }
process.exitCode = problems ? 1 : 0;
