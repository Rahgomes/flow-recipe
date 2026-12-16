---
name: flow-recipe
description: Creates animated explainers (SVG, plus GIF, MP4 and WebP) from a short scene file - flows, architecture and request paths, sequences, before/after comparisons, timelines, numbers, cycles, illustrated step-by-step stories and terminal demos. Dark and light, phone version, several languages, any brand color. Use when the user asks for an animated diagram, animated SVG or GIF, a moving flowchart, an animated README banner or image, or to animate a process, an architecture or a Mermaid flowchart. Not for data dashboards, logos, UI animation in an app or filmed video.
license: MIT
metadata:
  version: "0.1.0"
---

# Flow Recipe

You write what the scene says. The engine decides positions, sizes, colors and timing.
Never write SVG coordinates for something a ready kind can draw.

If there is a `LOCAL.md` next to this file, read it first: it has the rules of this team and wins over the
text below.

`RECIPE` below is `python3 <folder of this file>/recipe.py`.

## Steps

1. **Find the point.** One sentence the reader should remember. If nothing changes, moves or
   happens in order, say that a still picture serves better and stop.
2. **Pick the kind** by that sentence:

| The point is about | `kind` |
| --- | --- |
| where something goes, what changes on the way, a branch, a failure path | `flow` |
| the exact order of messages between 2 to 5 parties (3 on phones) | `sequence` |
| before and after, A against B | `compare` |
| dates, phases, a roadmap | `timeline` |
| results, a few numbers that changed | `stats` |
| something that repeats | `cycle` |
| 2 to 5 moments that deserve a drawing and details | `story` |
| commands and their output | `terminal` |

3. **Read `references/scene-format.md`**, only the common part and the section of that kind.
   Start from the matching file in `examples/`.
4. **Write `<name>.json`.** Facts come from the user's text or code. Never invent a number, a name
   or a step; if one is missing, ask or leave it out. Say "illustrative" on screen for made-up data.
   A scene that only lists boxes is weak: show the change. In `flow`, use `set` (the note of a node
   changes), `carry` (what travels) and `mark`. In `compare` and `story`, prefer a `visual` to a list.
5. **Build:** `RECIPE build <name>.json --out <folder> --snippet --base <path of the images in the page>`.
   Nothing is written until every version fits. The error lists all the texts to shorten.
6. **Look at it:** `RECIPE review <folder>/*.svg --sheet sheet.png --cpu`, then open `sheet-wide.png` and
   `sheet-tall.png`, which show every step. "0 problems" only means that nothing overlaps or is cut.
   Judge by eye: is the point clear in the last frame? Does each caption match what moves? Is any
   line confusing? If it needs a browser, `RECIPE doctor` says what is missing (`PLAYWRIGHT_DIR` points to
   a project that already has Playwright). Could not review? Say so.
7. **Deliver** the files, the `<picture>` block and the scene file, which is the source for edits.
   Only when asked: `RECIPE export <file>.svg --format mp4|gif|webp`. See `references/publishing.md`
   for what each place accepts.

## Rules

- One idea per scene. Over 9 nodes or 6 steps, make two scenes.
- Captions (`say`) explain why, in up to 9 words. They do not repeat the labels.
- Color has meaning: `ok`, `warn` and `bad` only for success, attention and failure.
- Languages: write `{"en": "...", "pt": "..."}` in any text. Translate the meaning, keep it short.
- Keep the user's brand: `"theme": "#rrggbb"`. Shapes keep that color; text in it is
  lightened or darkened until it is readable.
- Nothing fits? `references/custom-scenes.md` draws by hand with the same parts. Last resort.

`RECIPE objects` lists the drawings, `RECIPE themes` the palettes, `RECIPE doctor` what review and
export still need.
