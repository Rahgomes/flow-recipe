"""Scene file -> every variant: languages x modes x formats."""
import json
import re
from pathlib import Path

from .engine import SceneError
from .layouts import KINDS, Context
from .themes import palette

KEYS = {"name", "kind", "title", "subtitle", "highlight", "alt", "theme", "brand", "pace", "langs", "modes", "formats"}
OWN = {"flow": {"nodes", "edges", "steps", "groups", "mermaid"}, "sequence": {"actors", "messages"}, "compare": {"sides"},
       "timeline": {"items"}, "stats": {"items"}, "cycle": {"items", "center"}, "story": {"panels"}, "terminal": {"lines", "window", "prompt"}}
_LANG = re.compile(r"^[a-z]{2,3}(-[A-Za-z]{2,4})?$")


def languages(value, found=None):
    """Languages used anywhere in the scene: objects whose keys are all language codes."""
    found = {} if found is None else found
    if isinstance(value, dict):
        if value and all(_LANG.match(k) for k in value) and all(isinstance(v, str) for v in value.values()) and not ({"to", "say", "cmd", "out", "bar", "was"} & set(value)):
            found.update(dict.fromkeys(value))
        else:
            for k, v in value.items():
                if k == "set" and isinstance(v, dict):  # keys are nodes, only the notes have languages
                    languages(list(v.values()), found)
                elif k != "mark":  # {"pay": "ok"} looks like a language, but it is a node
                    languages(v, found)
    elif isinstance(value, list):
        for v in value:
            languages(v, found)
    return found


def load(path):
    path = Path(path)
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise SceneError(f"{path}: not valid JSON ({e}).") from None
    spec.setdefault("name", path.stem)
    kind = spec.get("kind")
    if kind not in KINDS:
        raise SceneError(f"{path}: `kind` must be one of {', '.join(KINDS)}.")
    if not spec.get("title"):
        raise SceneError(f"{path}: `title` is required.")
    unknown = set(spec) - KEYS - OWN[kind]
    if unknown:
        raise SceneError(f"{path}: unknown keys {sorted(unknown)} for kind {kind!r}. It takes {sorted(OWN[kind])}.")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", spec["name"]):
        raise SceneError("`name` uses lowercase letters, numbers and hyphens.")
    brand = spec.get("brand")
    if isinstance(brand, dict) and brand.get("logo"):
        brand["logo"] = str((path.parent / brand["logo"]).resolve())
    return spec


def variants(spec, theme=None):
    langs = spec.get("langs") or list(languages({k: v for k, v in spec.items() if k not in ("theme", "brand")})) or ["en"]
    for lang in langs:
        for mode in spec.get("modes", ["dark", "light"]):
            if mode not in ("dark", "light"):
                raise SceneError("`modes` takes dark and light.")
            for fmt in spec.get("formats", ["wide"]):
                if fmt not in ("wide", "tall"):
                    raise SceneError("`formats` takes wide and tall.")
                ctx = Context(spec, palette(theme or spec.get("theme", "ocean"), mode), lang, langs, fmt == "tall")
                name = "-".join([spec["name"]] + ([lang] if len(langs) > 1 else []) + [mode] + (["tall"] if fmt == "tall" else []))
                yield name, lang, mode, fmt, ctx


def build(path, out, theme=None):
    """Writes the files and returns [(path, scene, lang, mode, format)]. All or nothing."""
    spec, ready, problems = load(path), [], []
    for name, lang, mode, fmt, ctx in variants(spec, theme):
        scene = KINDS[spec["kind"]](ctx)
        if scene.problems:
            problems += scene.problems
        else:
            ready.append((name, scene, lang, mode, fmt, scene.svg()))
    if problems:
        raise SceneError("shorten or split:\n  " + "\n  ".join(dict.fromkeys(problems)))
    Path(out).mkdir(parents=True, exist_ok=True)
    done = []
    for name, scene, lang, mode, fmt, markup in ready:
        target = Path(out) / f"{name}.svg"
        target.write_text(markup, encoding="utf-8")
        done.append((target, scene, lang, mode, fmt))
    return spec, done


def snippet(done, lang, base=None):
    """The <picture> block: follows the reader's theme, and the phone when there is a tall file."""
    mine = {(m, f): f"{base.rstrip(chr(47))}/{p.name}" if base else p.name for p, _, g, m, f in done if g == lang}
    scene = next(s for _, s, g, _, _ in done if g == lang)
    both = len({f for _, f in mine}) > 1
    out = ["<picture>"]
    for fmt in ("wide", "tall"):
        for mode in ("dark", "light"):
            if (mode, fmt) in mine and len(mine) > 1:
                media = f"(prefers-color-scheme: {mode})" + (" and (min-width: 768px)" if both and fmt == "wide" else "")
                out.append(f'  <source media="{media}" srcset="{mine[mode, fmt]}">')
    base = mine.get(("light", "wide")) or next(iter(mine.values()))
    alt = scene.desc.replace("&", "&amp;").replace('"', "&quot;")
    return "\n".join(out + [f'  <img src="{base}" alt="{alt}" width="{scene.w}">', "</picture>"])
