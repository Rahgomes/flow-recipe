# Where each format works

| Place | Use | Why |
| --- | --- | --- |
| GitHub README | SVG in a `<picture>` | animates, sharp at any size, follows the reader's theme |
| Your site or docs | SVG in `<img>` or `<picture>` | 5 to 25 KB, real text |
| npm, PyPI | SVG in `<img>`, full URL | no `<picture>` support everywhere |
| LinkedIn, X, Instagram, slides | MP4 | they do not play SVG |
| Email, chat, old wikis | GIF | the only one that plays almost everywhere |
| Notion, Slack, Medium | GIF or MP4 | SVG shows as a still picture or not at all |

- `build --snippet` prints the `<picture>` block with theme and phone sources. Fix the paths if
  the files move.
- GIF is heavy. Try `--fps 12 --width 800` first and check the size.
- `file.svg#still` shows the finished picture without motion, for print or a pause link.
- Readers who ask for reduced motion get that still picture on their own.
- Always use `<img>`, not the SVG pasted inline: the browser isolates it and it paints cheaper.
- Social posts: export with `--width 1080` from a tall scene for vertical video.
