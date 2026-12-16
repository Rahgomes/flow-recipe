"""Checks that need no browser: the file contract. tools/review.mjs checks what only a browser sees."""
import re
import xml.etree.ElementTree as ET
from pathlib import Path

MAX_KB, MAX_ANIMATIONS = 120, 60


def check(path):
    """Returns [(level, message)], level is 'error' or 'warn'."""
    raw = Path(path).read_text(encoding="utf-8")
    out = []
    if "<!DOCTYPE" in raw or "<!ENTITY" in raw:
        return [("error", "has a DOCTYPE or ENTITY declaration")]
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as e:
        return [("error", f"not well-formed XML: {e}")]
    tags, ids, texts = [], [], []
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        tags.append(tag)
        if el.get("id"):
            ids.append(el.get("id"))
        if tag == "text":
            texts.append(el)
        for key, value in el.attrib.items():
            key = key.split("}")[-1]
            if key.startswith("on") or "javascript:" in value:
                out.append(("error", f"event handler or script URL in <{tag}>"))
            if key in ("href", "src") and not value.startswith(("#", "data:")):
                out.append(("error", f"loads something from outside: {value[:60]}"))
    for bad in ("script", "foreignObject"):
        if bad in tags:
            out.append(("error", f"<{bad}> does not work in an <img>"))
    if root.tag.split("}")[-1] != "svg" or not root.get("viewBox"):
        out.append(("error", "the root must be <svg> with a viewBox"))
    if "title" not in tags or "desc" not in tags:
        out.append(("error", "needs <title> and <desc> for screen readers"))
    for i in sorted({i for i in ids if ids.count(i) > 1}):
        out.append(("error", f"id {i!r} appears more than once"))
    css = "".join(el.text or "" for el in root.iter() if el.tag.endswith("style"))
    if "@import" in css or re.search(r"url\((?!['\"]?(#|data:))", css):
        out.append(("error", "the CSS loads something from outside"))
    moving = css.count("@keyframes")
    if moving and "prefers-reduced-motion" not in css:
        out.append(("error", "ignores prefers-reduced-motion"))
    if moving > MAX_ANIMATIONS:
        out.append(("warn", f"{moving} animations, above {MAX_ANIMATIONS}: heavy on phones, split the scene"))
    small = [t for t in texts if float(t.get("font-size", 16)) < 10.5]
    if small:
        out.append(("error", f"{len(small)} texts under 10.5px"))
    kb = len(raw.encode()) / 1024
    if kb > MAX_KB:
        out.append(("warn", f"{kb:.0f} KB, above {MAX_KB} KB"))
    return out
