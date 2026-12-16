// SVG to MP4, GIF or WebP, frame by frame, plus a poster with the finished picture.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { parseArgs } from 'node:util';
import { openBrowser, openScene, seek } from './browser.mjs';

const { values, positionals } = parseArgs({ allowPositionals: true, options: {
  format: { type: 'string', default: 'mp4' }, fps: { type: 'string', default: '20' }, width: { type: 'string', default: '0' }, out: { type: 'string' } } });
const file = positionals[0], fps = Number(values.fps), width = Number(values.width);
if (!file || !(fps > 0 && fps <= 60) || !Number.isInteger(width) || width < 0) {
  console.error('Usage: export.mjs <scene.svg> --format mp4|gif|webp [--fps 20] [--width 1200] [--out file]');
  process.exit(2);
}
const out = path.resolve(values.out || file.replace(/\.svg$/i, `.${values.format}`));
const poster = out.replace(/\.\w+$/, '-poster.png');

function ffmpeg(args) {
  const run = spawnSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-threads', '2', ...args], { encoding: 'utf8' });
  if (run.error) throw new Error('ffmpeg not found. Install it with your package manager.');
  if (run.status !== 0) throw new Error(`ffmpeg failed: ${run.stderr.trim()}`);
}

const folder = await fs.mkdtemp(path.join(os.tmpdir(), 'flow-recipe-'));
const browser = await openBrowser();
try {
  const { page, ms } = await openScene(browser, file, width);
  // A video has no transparency: square corners, so nothing white shows around the scene.
  await page.evaluate(() => {
    const full = document.documentElement.viewBox.baseVal.width - 2;
    for (const rect of document.querySelectorAll('svg > g > rect')) if (Number(rect.getAttribute('width')) >= full) rect.setAttribute('rx', 0);
  });
  const frames = Math.max(1, Math.round(ms * fps / 1000));
  for (let i = 0; i < frames; i++) {
    await seek(page, i * 1000 / fps);
    await page.screenshot({ path: path.join(folder, `${String(i).padStart(5, '0')}.png`) });
  }
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await fs.mkdir(path.dirname(out), { recursive: true });
  await page.screenshot({ path: poster });
  const input = ['-framerate', String(fps), '-i', path.join(folder, '%05d.png')];
  if (values.format === 'mp4') {
    ffmpeg([...input, '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2', '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out]);
  } else if (values.format === 'gif') {
    ffmpeg([...input, '-filter_complex', '[0:v]split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle', '-loop', '0', out]);
  } else {
    ffmpeg([...input, '-c:v', 'libwebp_anim', '-quality', '82', '-loop', '0', out]);
  }
  for (const f of [out, poster]) console.log(`${f}  ${Math.round((await fs.stat(f)).size / 1024)} KB`);
} finally {
  await browser.close();
  await fs.rm(folder, { recursive: true, force: true });
}
