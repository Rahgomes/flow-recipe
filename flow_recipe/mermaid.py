"""Reads the common subset of Mermaid flowcharts: nodes, shapes, lines, labels and `&`."""
import re

from .engine import SceneError

_NODE = re.compile(r'\s*([A-Za-z0-9_][\w.-]*?)(?=\s|$|[\[({>&:]|--|==|-\.)\s*'
                   r'(\[\[.*?\]\]|\[\(.*?\)\]|\(\(.*?\)\)|\(\[.*?\]\)|\[.*?\]|\(.*?\)|\{\{.*?\}\}|\{.*?\}|>.*?\])?(?::::?\w+)?')
_LINK = re.compile(r'\s*(<)?(?:(--|==|-\.)\s+([^|>\n]+?)\s+(-->|==>|\.->|---|===|-\.-)|(-{2,}>|={2,}>|-\.+->|-{3,}|={3,}|-\.+-))\s*(?:\|([^|]*)\|)?')
_SKIP = re.compile(r'^(classDef|class|style|linkStyle|click|direction|subgraph|end|%%)\b|^%%|^$')
_SHAPES = {"[(": "database", "((": "flag", "{": "filter"}


def parse(source):
    lines = [x.strip().rstrip(";") for x in source.strip().splitlines()]
    lines = [x for x in lines if x and not x.startswith("%%")]
    if not lines or not re.match(r"(flowchart|graph)\b", lines[0]):
        raise SceneError("Only Mermaid `flowchart` and `graph` are read. Write other diagrams as a scene.")
    nodes, edges = {}, []

    def node(text, at):
        m = _NODE.match(text, at)
        if not m or m.end() == at:
            raise SceneError(f"Could not read this Mermaid line: {text!r}")
        name, shape = m[1], m[2]
        item = nodes.setdefault(name, {"id": name, "label": name})
        if shape:
            label = shape.strip("[](){}>").strip().strip('"').strip()
            item["label"] = re.sub(r"<br\s*/?>", " ", label)
            for mark, obj in _SHAPES.items():
                if shape.startswith(mark) and not shape.startswith("{{"):
                    item["object"] = obj
        return name, m.end()

    def group(text, at):
        out = []
        while True:
            name, at = node(text, at)
            out.append(name)
            m = re.compile(r"\s*&\s*").match(text, at)
            if not m:
                return out, at
            at = m.end()
    for line in lines[1:]:
        if _SKIP.match(line):
            continue
        left, at = group(line, 0)
        while at < len(line) and line[at:].strip():
            m = _LINK.match(line, at)
            if not m:
                raise SceneError(f"Could not read this Mermaid line: {line!r}")
            label = (m[3] or m[6] or "").strip().strip('"')
            dashed = "." in (m[4] or m[5] or "")
            right, at = group(line, m.end())
            for a in left:
                for b in right:
                    edges.append({k: v for k, v in (("from", a), ("to", b), ("label", label), ("dashed", dashed)) if v})
            left = right
    return list(nodes.values()), edges
