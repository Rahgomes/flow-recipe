# Scene format

One JSON file per scene. Unknown keys are errors, so a typo never passes in silence.

## Common to every kind

| Key | Value |
| --- | --- |
| `kind` | required: `flow` `sequence` `compare` `timeline` `stats` `cycle` `story` `terminal` |
| `title` | required, up to about 45 characters |
| `highlight` | words of the title to color |
| `subtitle` | one line that gives context |
| `alt` | what happens in the scene, for screen readers; default: the subtitle |
| `theme` | preset (`ocean` `violet` `forest` `ember` `gold` `mono`), `"#rrggbb"`, or `{"accent": "#..", "accent2": "#..", "dark": {"bg": "#.."}, "light": {}}` |
| `brand` | `"example.com"` or `{"name": "Example", "logo": "logo.png"}` (up to 40 KB), bottom right |
| `formats` | `["wide"]` (880px, default), add `"tall"` (400px) for phones |
| `modes` | `["dark", "light"]` (default) |
| `pace` | seconds per step; default: the time needed to read each caption |
| `name` | file name; default: the name of the JSON file |

**Any text** can be `"plain"` or `{"en": "...", "pt": "...", "ja": "..."}`. One file comes out per
language, all with the same timing. A missing translation is an error.

**`say`** is the caption of a step. **`tone`** is `accent` `accent2` `ok` `warn` `bad` `muted`.
**`object`** is a drawing: `RECIPE objects` lists them.

Comfortable lengths, so the phone version fits at the first try:

| Text | Characters |
| --- | --- |
| title / subtitle | 45 / 75 |
| caption (`say`) | 50 |
| `flow` label / note / line label | 14 / 12 / 8 |
| `compare` title / item | 18 / 34 |
| `story` title / text / chip code | 24 / 80 / 24 |
| `timeline` and `cycle` title / text | 16 / 42 |

## flow

```json
{"kind": "flow", "title": "What happens when you click Buy",
 "nodes": [{"id": "api", "label": "Checkout API", "note": "Node 22", "object": "server"}, {"id": "pay", "object": "card"}],
 "edges": [["api", "pay"], {"from": "pay", "to": "api", "label": "declined", "dashed": true}],
 "steps": [{"path": ["api", "pay"], "say": "The card is charged first", "carry": "coin", "set": {"pay": "paid"}, "mark": {"pay": "ok"}}],
 "groups": [{"label": "Private network", "nodes": ["api"]}]}
```

- 2 to 14 nodes. Positions come from the edges; order the nodes as the story goes.
- `steps` (up to 9): `path` follows lines that exist and may go backwards (a reply). `paths` sends
  several at once. `mark` leaves `ok`, `bad` or `warn` on a node. Without `steps`, the flow
  advances column by column.
- `set` replaces the `note` of a node from that step on: `{"db": "hash saved"}`. `carry` is the object
  that travels. Together they show what changes, not only where it goes.
- When the story returns to the start, send a `path` through the lines that exist
  (`["person", "api", "db"]` again) instead of drawing a long line back.
- A line label that finds no free place is an error: move it to a caption.
- `mermaid`: a `flowchart` source instead of `nodes` and `edges`. `nodes` can then add drawings:
  `[{"id": "db", "object": "database"}]`.

## sequence

`actors` (2 to 5, 3 in tall): `{id, label, object}`. `messages` (up to 10):
`{from, to, text, say, tone, dashed, mark}`. Keep `text` under 20 characters.

## compare

`sides`, exactly 2: `{title, tag, object, tone, mark, visual, items, measure, say}`. Combine what helps:

- `tag`: a word in a pill before the title, such as `"Before"` and `"After"`.
- `visual`: one or two of the drawings below.
- `items`: up to 6 short lines. `mark` is their sign: `bad` (default on the left), `ok` (right) or `dot`.
- `measure`: one to three `{label, value, amount}`. Bars in the same position share a scale, so
  `amount` is the real number.
- `tone` colors the side: `muted` on the left and `accent` (the brand) on the right by default.

### Visuals, for `compare` and `story`

| Visual | Example |
| --- | --- |
| stations with things moving | `{"pipeline": [{"label": "Merge", "object": "branch"}, {"label": "Tests", "object": "shield"}], "blocked": {"at": 1, "label": "Bad version"}}` |
| commands | `{"terminal": ["git pull", "make"], "window": "ssh"}` or `{"terminal": true, "count": 14, "note": "14 commands"}` |
| cells in a row | `{"track": ["Mon", "Tue", "Wed"], "on": [1], "label": "Releases", "value": "Tuesdays"}` |

`pipeline` takes 2 to 4 stations. Positions (`at`, `on`) start at 0.

## timeline

`items`, 2 to 6: `{when, title, text, object, tone, say}`.

## stats

`items`, 1 to 8: `{value, label, note, object, tone, bar, was, say}`. `bar` goes from 0 to 1 and
`was` draws a mark where it stood before. Use `bar` only when the value has a real maximum.

## cycle

`items`, 3 to 6: `{title, text, object, say}`. `center`: a few words inside the ring.

## story

`panels`, 2 to 5: `{title, tag, text, object, tone, chips, say}`. `chips`, up to 3:
`"text"` or `{label, code}`. A panel may have a `visual` (above) instead of chips.

## terminal

`lines`, 1 to 8: `{cmd, out, say}`. `out`: a line, or a list of lines, or `{text, tone}`.
`prompt` and `window` change the prompt and the title. Show only output the command really gives.
