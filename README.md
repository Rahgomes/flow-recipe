<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/banner-dark.svg">
  <img src="docs/images/banner-light.svg" alt="Flow Recipe: a short scene file becomes an animated SVG for READMEs and sites, a phone version, and MP4 or GIF" width="100%">
</picture>

An agent skill that turns an explanation into an animated scene: **SVG** for your README and site,
**GIF** and **MP4** for everything else.

[![MIT license](https://img.shields.io/badge/license-MIT-7cf0c4?style=flat-square)](LICENSE)
![8 scene kinds](https://img.shields.io/badge/scene%20kinds-8-a78bfa?style=flat-square)
![50 drawn objects](https://img.shields.io/badge/drawn%20objects-50-38bdf8?style=flat-square)
![No dependencies to build](https://img.shields.io/badge/build-plain%20Python-fbbf24?style=flat-square)
![Claude Code and Codex](https://img.shields.io/badge/works%20with-Claude%20Code%20%C2%B7%20Codex%20%C2%B7%20any%20agent-d38bff?style=flat-square)

[Install](#quick-start) · [What you can make](#what-you-can-make) · [How it works](#how-it-works) · [Where it plays](#where-it-plays) · [Scene format](references/scene-format.md) · [Contribute](CONTRIBUTING.md)

</div>

## One sentence in, one scene out

> "Animate what happens when someone clicks Buy in our shop."

<picture>
  <source media="(prefers-color-scheme: dark) and (min-width: 768px)" srcset="docs/images/checkout-flow-en-dark.svg">
  <source media="(prefers-color-scheme: light) and (min-width: 768px)" srcset="docs/images/checkout-flow-en-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/checkout-flow-en-dark-tall.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/checkout-flow-en-light-tall.svg">
  <img src="docs/images/checkout-flow-en-light.svg" alt="A shopper's request reaches the checkout API, the card is charged, the order is saved, the answer goes back, and the receipt email leaves later through a queue" width="100%">
</picture>

That picture is a file in this repository, not a video. Switch GitHub between dark and light, or open this
page on your phone: the scene changes with it. Its source is
[one JSON file](examples/checkout-flow.json) that also gives the Portuguese and Spanish versions.

## Why this exists

Ask an agent for an animated diagram and it writes hundreds of lines of coordinates. Text leaks out
of boxes, dots float away from their lines, the light theme is unreadable, and every edit starts
over. Here the agent writes only **what the scene says**; code takes care of the drawing.

- **It shows the change.** A note goes from *3 open* to *all closed*, a key travels, a bad version is turned away.
- **No coordinates.** The engine places nodes, routes lines around them and paces each step by the
  time it takes to read.
- **Text always fits.** Words wrap, never break in half, and a sentence that is too long is an error
  with the reason, not a surprise on the page.
- **One file, every version.** Dark and light, desktop and phone, as many languages as you write.
- **Your brand in one color.** A full palette comes from it, with readable contrast (4.5:1) in both themes.
- **Checked in a real browser.** Overlaps, cut text, missing still frame and CPU use are measured,
  and you get a contact sheet to look at.
- **Safe to embed.** No script, no external font or image, real text for search and screen readers,
  and a complete still picture for people who turn motion off.

## Quick start

<picture>
  <source media="(prefers-color-scheme: dark) and (min-width: 768px)" srcset="docs/images/install-dark.svg">
  <source media="(prefers-color-scheme: light) and (min-width: 768px)" srcset="docs/images/install-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/install-dark-tall.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/install-light-tall.svg">
  <img src="docs/images/install-light.svg" alt="Three steps: download the ZIP, copy the whole folder to where your agent reads skills, and ask for the animation" width="100%">
</picture>

### 1. Get the folder

**Without git:** [download flow-recipe.zip](https://github.com/Rahgomes/flow-recipe/releases/latest/download/flow-recipe.zip)
and extract it. You get one folder, `flow-recipe`, with only what the skill needs.

**With git:** run the line for your agent, and skip step 2.

```bash
# Claude Code
git clone --depth 1 https://github.com/Rahgomes/flow-recipe ~/.claude/skills/flow-recipe

# Codex, Gemini CLI
git clone --depth 1 https://github.com/Rahgomes/flow-recipe ~/.agents/skills/flow-recipe
```

### 2. Copy it to where your agent reads skills

Drag the folder in VS Code or in your file manager. Create the parent folders if they do not exist.

| Agent | Only in one project | In all your projects |
| --- | --- | --- |
| Claude Code | `.claude/skills/flow-recipe` | `~/.claude/skills/flow-recipe` |
| Codex | `.agents/skills/flow-recipe` | `~/.agents/skills/flow-recipe` |
| Gemini CLI | `.agents/skills/flow-recipe` | `~/.agents/skills/flow-recipe` |
| GitHub Copilot in VS Code | `.github/skills/flow-recipe` | `~/.copilot/skills/flow-recipe` |
| Another agent | any folder | ask it to read `flow-recipe/SKILL.md` |

In a project, it looks like this:

```text
your-project/
├── .claude/
│   └── skills/
│       └── flow-recipe/
│           ├── SKILL.md       the instructions your agent reads first
│           ├── recipe.py      the command that draws
│           ├── flow_recipe/   the engine: layouts, objects, themes
│           ├── references/    details the agent opens only when needed
│           ├── examples/      scenes to start from
│           └── tools/         review in a browser and export to MP4 or GIF
└── src/
```

> [!IMPORTANT]
> Copy the **whole folder**, not only `SKILL.md`. Many skills are a single Markdown file. This one also
> brings the code that draws, so your agent writes a short scene instead of hundreds of lines of SVG.

### 3. Ask

Open a new session of your agent in the project and say what you need:

> "Make an animated diagram of our login for the README."
>
> "Turn this Mermaid flowchart into an animation with our color, #e11d48."
>
> "Show before and after the migration, in English and Japanese, and give me an MP4 for LinkedIn."

The agent finds the skill by the request. To call it by name in Claude Code, type `/flow-recipe`.

### What you need installed

| To | You need |
| --- | --- |
| create the SVG files | Python 3.9 or newer, nothing else |
| review in a browser, export MP4, GIF or WebP | Node and Playwright, plus ffmpeg to export |

`python3 recipe.py doctor` says what is missing.

<details>
<summary><b>Use it by hand, without an agent</b></summary>

Inside the `flow-recipe` folder:

```bash
python3 recipe.py build examples/agent-loop.json --out out --snippet
python3 recipe.py review out/*.svg
python3 recipe.py export out/agent-loop-en-dark.svg --format mp4
```

Copy an example, change the texts and build again. `--snippet` prints the HTML to paste in your page.

</details>

<details>
<summary><b>Set your own rules: brand, languages, folders</b></summary>

Create a `LOCAL.md` inside the `flow-recipe` folder. The agent reads it first, git ignores it, and an
update does not touch it. For example:

```markdown
- Our color is #e11d48. Sign every scene with example.com.
- Always English and Spanish, wide and tall.
- Save the files in docs/images.
```

</details>

<details>
<summary><b>Update or remove</b></summary>

With git, run `git pull` inside the folder. With the ZIP, extract the new one over the folder.
To remove the skill, delete the folder. Nothing is installed outside it.

</details>

## What you can make

[Flow](#flow) · [Sequence](#sequence) · [Story](#story) · [Compare](#compare) · [Cycle](#cycle) · [Timeline](#timeline) · [Stats](#stats) · [Terminal](#terminal) · [Objects and themes](#objects-and-themes)

### Flow

Pipelines, architecture, request paths, failure paths. Also reads Mermaid flowcharts. [Source](examples/ci-pipeline.json)

<picture>
  <source media="(prefers-color-scheme: dark) and (min-width: 768px)" srcset="docs/images/ci-pipeline-dark.svg">
  <source media="(prefers-color-scheme: light) and (min-width: 768px)" srcset="docs/images/ci-pipeline-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/ci-pipeline-dark-tall.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/ci-pipeline-light-tall.svg">
  <img src="docs/images/ci-pipeline-light.svg" alt="Example of the flow kind" width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark) and (min-width: 768px)" srcset="docs/images/password-reset-en-dark.svg">
  <source media="(prefers-color-scheme: light) and (min-width: 768px)" srcset="docs/images/password-reset-en-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/password-reset-en-dark-tall.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/password-reset-en-light-tall.svg">
  <img src="docs/images/password-reset-en-light.svg" alt="Password reset: the hash of a token is saved, the email goes through a queue, the link brings the token back and every session is closed" width="100%">
</picture>

Nodes change state and the thing that travels has a face. [Source](examples/password-reset.json)

### Sequence

Who says what, and in which order. [Source](examples/token-refresh.json)

<picture>
  <source media="(prefers-color-scheme: dark) and (min-width: 768px)" srcset="docs/images/token-refresh-dark.svg">
  <source media="(prefers-color-scheme: light) and (min-width: 768px)" srcset="docs/images/token-refresh-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/token-refresh-dark-tall.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/token-refresh-light-tall.svg">
  <img src="docs/images/token-refresh-light.svg" alt="Example of the sequence kind" width="100%">
</picture>

### Story

Two to five moments with a drawing and details. [Source](examples/order-journey.json)

<picture>
  <source media="(prefers-color-scheme: dark) and (min-width: 768px)" srcset="docs/images/order-journey-dark.svg">
  <source media="(prefers-color-scheme: light) and (min-width: 768px)" srcset="docs/images/order-journey-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/order-journey-dark-tall.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/order-journey-light-tall.svg">
  <img src="docs/images/order-journey-light.svg" alt="Example of the story kind" width="100%">
</picture>

### Compare

Before and after, or one option against another, with small drawings inside. [Source](examples/deploy-before-after.json)

<picture>
  <source media="(prefers-color-scheme: dark) and (min-width: 768px)" srcset="docs/images/deploy-before-after-dark.svg">
  <source media="(prefers-color-scheme: light) and (min-width: 768px)" srcset="docs/images/deploy-before-after-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/deploy-before-after-dark-tall.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/deploy-before-after-light-tall.svg">
  <img src="docs/images/deploy-before-after-light.svg" alt="Before: 14 commands by hand, releases on Thursdays, 40 minutes to undo. After: a pipeline where tests stop bad versions, releases every day, 2 minutes to undo" width="100%">
</picture>

### Cycle

Anything that repeats until it is done. [Source](examples/agent-loop.json)

<picture>
  <source media="(prefers-color-scheme: dark) and (min-width: 768px)" srcset="docs/images/agent-loop-en-dark.svg">
  <source media="(prefers-color-scheme: light) and (min-width: 768px)" srcset="docs/images/agent-loop-en-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/agent-loop-en-dark-tall.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/agent-loop-en-light-tall.svg">
  <img src="docs/images/agent-loop-en-light.svg" alt="Example of the cycle kind" width="100%">
</picture>

### Timeline

Roadmaps, phases, history. [Source](examples/product-roadmap.json)

<picture>
  <source media="(prefers-color-scheme: dark) and (min-width: 768px)" srcset="docs/images/product-roadmap-dark.svg">
  <source media="(prefers-color-scheme: light) and (min-width: 768px)" srcset="docs/images/product-roadmap-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/product-roadmap-dark-tall.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/product-roadmap-light-tall.svg">
  <img src="docs/images/product-roadmap-light.svg" alt="Example of the timeline kind" width="100%">
</picture>

### Stats

The few numbers that matter, with where they were. [Source](examples/release-numbers.json)

<picture>
  <source media="(prefers-color-scheme: dark) and (min-width: 768px)" srcset="docs/images/release-numbers-dark.svg">
  <source media="(prefers-color-scheme: light) and (min-width: 768px)" srcset="docs/images/release-numbers-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/release-numbers-dark-tall.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/release-numbers-light-tall.svg">
  <img src="docs/images/release-numbers-light.svg" alt="Example of the stats kind" width="100%">
</picture>

### Terminal

Commands typed on screen. [Source](examples/quick-start.json)

<picture>
  <source media="(prefers-color-scheme: dark) and (min-width: 768px)" srcset="docs/images/quick-start-dark.svg">
  <source media="(prefers-color-scheme: light) and (min-width: 768px)" srcset="docs/images/quick-start-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/quick-start-dark-tall.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/quick-start-light-tall.svg">
  <img src="docs/images/quick-start-light.svg" alt="Example of the terminal kind" width="100%">
</picture>

## How it works

| Step | Who | What happens |
| --- | --- | --- |
| 1. Point | you and the agent | one sentence the reader should remember, and the kind of scene that tells it |
| 2. Scene | the agent | a short JSON file with the facts, the captions and the languages |
| 3. Build | `build` | layout, palette, timing and one SVG per version, always the same for the same input |
| 4. Check | `check` and `review` | the file contract, then a real browser and a contact sheet |
| 5. Deliver | `export` | the `<picture>` block to paste, and MP4, GIF or WebP when a place does not play SVG |

The scene is as short as this:

```json
{
  "kind": "flow",
  "title": "How a photo gets to the feed",
  "theme": "#e11d48",
  "formats": ["wide", "tall"],
  "nodes": [
    {"id": "phone", "label": {"en": "Phone", "pt": "Celular"}, "object": "phone"},
    {"id": "queue", "label": {"en": "Queue", "pt": "Fila"}, "object": "queue"},
    {"id": "feed", "label": "Feed", "object": "image"}
  ],
  "edges": [["phone", "queue"], ["queue", "feed"]]
}
```

### Objects and themes

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/objects-dark.svg">
  <img src="docs/images/objects-light.svg" alt="The 50 drawn objects" width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/themes-dark.svg">
  <img src="docs/images/themes-light.svg" alt="Presets: ocean, violet, forest, ember, gold and mono" width="100%">
</picture>

None fits your story? [Draw by hand](references/custom-scenes.md) with the same parts. The banner of
this page is [one of those](examples/custom/banner.py).

## Where it plays

| SVG | MP4 or GIF |
| --- | --- |
| GitHub, your site, docs, npm | LinkedIn, Instagram, X, slides, Notion, Slack, email |

Details and sizes in [publishing.md](references/publishing.md).

## Good to know

- Flow scenes take up to 14 nodes; past 9, two scenes usually explain better.
- Right-to-left languages are not supported yet.
- It explains ideas. For live dashboards use a chart library, and for free drawing a design tool.

## Contributing

New objects, examples from your field and Mermaid details are great first contributions. See
[CONTRIBUTING.md](CONTRIBUTING.md). From the same kitchen:
[App Recipe](https://github.com/Rahgomes/app-recipe), from an idea to a published app.

MIT licensed.
