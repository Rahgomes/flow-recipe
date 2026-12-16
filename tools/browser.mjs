// Finds Playwright and opens a scene at an exact instant. Shared by review and export.
import { execFileSync } from 'node:child_process';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

async function* installs() {
  const places = [process.env.PLAYWRIGHT_DIR, process.cwd(), path.dirname(fileURLToPath(import.meta.url))];
  try { places.push(path.join(execFileSync('npm', ['root', '-g'], { encoding: 'utf8' }).trim(), '..')); } catch { /* npm is optional */ }
  for (const place of places.filter(Boolean)) {
    const require = createRequire(path.join(path.resolve(place), 'package.json'));
    for (const name of ['playwright', '@playwright/test', 'playwright-core']) {
      try {
        const found = await import(pathToFileURL(require.resolve(name)).href);
        const chromium = found.chromium || found.default?.chromium;
        if (chromium) yield chromium;
      } catch { /* try the next place */ }
    }
  }
}

// { browser } when one opens; otherwise { installed } tells whether Playwright itself was found.
export async function tryBrowser() {
  const options = process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {};
  let installed = false;
  for await (const chromium of installs()) {
    installed = true;
    try { return { installed, browser: await chromium.launch(options) }; } catch { /* this install has no browser */ }
  }
  return { installed, browser: null };
}

export async function openBrowser() {
  const { installed, browser } = await tryBrowser();
  if (browser) return browser;
  console.error(installed
    ? 'Playwright is installed, but Chromium is not. Run `npx playwright install chromium`, or set CHROME_PATH.'
    : 'Playwright not found. Run `npm i -D playwright && npx playwright install chromium` in your project, or set PLAYWRIGHT_DIR.');
  process.exit(2);
}

export async function openScene(browser, file, width = 0) {
  const page = await browser.newPage({ viewport: { width: 900, height: 900 }, reducedMotion: 'no-preference' });
  // Scenes load nothing. Anything that is not the file itself is refused.
  const url = pathToFileURL(path.resolve(file)).href;
  await page.route('**/*', route => (route.request().url().split('#')[0] === url ? route.continue() : route.abort()));
  await page.goto(url);
  const size = await page.evaluate(wanted => {
    const svg = document.documentElement;
    if (svg.localName !== 'svg') throw new Error('Not an SVG file.');
    const { width: vw, height: vh } = svg.viewBox.baseVal;
    const w = wanted || Math.round(vw);
    const h = Math.round(w * vh / vw);
    svg.setAttribute('width', w);
    svg.setAttribute('height', h);
    const all = document.getAnimations();
    const ms = Number(svg.dataset.duration) * 1000 || Math.max(0, ...all.map(a => Number(a.effect.getTiming().duration) || 0));
    return { w, h, ms, scale: w / vw };
  }, width);
  await page.setViewportSize({ width: size.w, height: size.h });
  return { page, ...size };
}

export async function seek(page, ms) {
  await page.evaluate(async t => {
    for (const a of document.getAnimations()) { a.pause(); a.currentTime = t; }
    await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
  }, ms);
}
