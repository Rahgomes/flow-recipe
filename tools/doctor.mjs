import { spawnSync } from 'node:child_process';
import { tryBrowser } from './browser.mjs';

const { installed, browser } = await tryBrowser();
await browser?.close();
const ffmpeg = spawnSync('ffmpeg', ['-version']).status === 0;
const line = (ok, name, use, fix) => console.log(`${ok ? 'ok     ' : 'MISSING'} ${name}: ${use}${ok ? '' : `\n        ${fix}`}`);
line(true, 'Python and Node', 'build and check');
line(installed, 'Playwright', 'review and export', 'npm i -D playwright');
line(Boolean(browser), 'Chromium', 'review and export', 'npx playwright install chromium   (or set CHROME_PATH)');
line(ffmpeg, 'ffmpeg', 'export to MP4, GIF and WebP', 'install ffmpeg with your package manager');
