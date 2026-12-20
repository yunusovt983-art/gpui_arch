#!/usr/bin/env python3
"""Build the static GPUI Architecture site from GPUI/gpui-kit-1.0.0/.

Reads only the wiki (MD) and writes HTML + JS data next to this script.
No external Python dependencies: frontmatter is parsed just for title/aliases.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import sys
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
WIKI = HERE.parent / "gpui-kit-1.0.0"
SITE = "https://yunusovt983-art.github.io/gpui_arch/"
REPO = "https://github.com/yunusovt983-art/gpui_arch"

GROUPS = {
    "entry": {"label": "Вход", "color": "#e6f4fb"},
    "architecture": {"label": "Архитектура", "color": "#64d9ee"},
    "deep": {"label": "Deep Dives", "color": "#ff9a5c"},
    "concept": {"label": "Концепции", "color": "#b7a1ff"},
    "crates": {"label": "Крейты", "color": "#7fe7ae"},
    "index": {"label": "Индексы", "color": "#f1d875"},
    "research": {"label": "Исследования", "color": "#ff7f93"},
    "service": {"label": "Служебные", "color": "#8c9eaa"},
}

PAGE_META = {
    "index.html": {
        "template": "page_index.html", "nav": "index",
        "title": "GPUI — Архитектура GPUI Kit 1.0.0",
        "desc": "GPU-ускоряемый UI на Rust: архитектура GPUI 0.3.0 и GPUI Kit 1.0.0 — 66 заметок, AST, LSP, слои, состояние, рендер, Shell и хронология.",
    },
    "layers.html": {
        "template": "page_layers.html", "nav": "layers",
        "title": "Слои — Архитектура GPUI",
        "desc": "Слои GPUI Kit 1.0.0: upstream GPUI 0.3.0, Base, Component, Shell, фасад; владение состоянием и путь кадра.",
    },
    "navigation.html": {
        "template": "page_navigation.html", "nav": "navigation",
        "title": "Навигация — Архитектура GPUI",
        "desc": "Три линзы на код GPUI Kit: Symbol Index, AST syn 2.0.119 и семантический LSP rust-analyzer 1.100.1.",
    },
    "history.html": {
        "template": "page_history.html", "nav": "history",
        "title": "Хронология — Архитектура GPUI",
        "desc": "9–19 декабря 2026: выделение GPUI в отдельный репозиторий, GPUI 0.3.0, GPUI Kit 1.0.0 и проверка утверждений OpenNET.",
    },
    "atlas.html": {
        "template": "page_atlas.html", "nav": "atlas",
        "title": "Атлас заметок — Архитектура GPUI",
        "desc": "66 заметок об архитектуре GPUI Kit: полный поиск по атласу, категории и чтение исходных заметок.",
    },
    "use-cases.html": {
        "template": "page_usecases.html", "nav": "usecases",
        "title": "Применение — трейдинг, биржевой стакан и 3D — Архитектура GPUI",
        "desc": "Почему GPU-UI GPUI и GPUI Kit подходят для трейдинговых терминалов, виртуального стакана и 3D-визуализации. Со скриншотом трейдингового workspace.",
    },
    "note.html": {
        "template": "page_note.html", "nav": "atlas",
        "title": "Заметка — Архитектура GPUI",
        "desc": "Чтение заметки из архитектурной вики GPUI Kit 1.0.0.",
    },
}

LOOKUP = {}
UNRESOLVED = []


def stamp(rel):
    return hashlib.sha256((HERE / rel).read_bytes()).hexdigest()[:10]


def vurl(rel):
    return f"{rel}?v={stamp(rel)}"


def parse_frontmatter(text):
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            return text[4:end], text[end + 4:].lstrip("\n")
    return "", text


def parse_aliases(fm):
    out = []
    lines = fm.splitlines()
    for i, line in enumerate(lines):
        if not line.startswith("aliases:"):
            continue
        rest = line.split(":", 1)[1].strip()
        if rest.startswith("["):
            rest = rest.strip("[]")
            out.extend(x.strip().strip("\"'") for x in rest.split(",") if x.strip())
        elif rest:
            out.append(rest.strip().strip("\"'"))
        for x in lines[i + 1:]:
            if x.startswith("  - "):
                out.append(x[4:].strip().strip("\"'"))
            elif x and not x.startswith(" "):
                break
    return out


def norm(s):
    return s.strip().lower().replace("_", " ").replace("ё", "е")


def slug_of(title):
    # stable, ASCII-safe id also for URLs; collisions checked below
    s = title.lower().replace("—", "-").replace("ё", "е")
    s = re.sub(r"[^0-9a-zа-я]+", "-", s).strip("-")
    return s


def note_group(rel):
    folder = rel.split("/")[0] if "/" in rel else ""
    if folder == "Architecture":
        return "architecture"
    if folder == "Deep Dives":
        return "deep"
    if folder == "Concepts":
        return "concept"
    if folder == "Crates":
        return "crates"
    if folder == "Indexes":
        return "index"
    if folder == "Research":
        return "research"
    if rel in ("Home.md", "HLD — Architecture Research.md"):
        return "entry"
    return "service"


def load_notes():
    global LOOKUP
    notes = []
    for p in sorted(WIKI.rglob("*.md")):
        if ".workflow" in p.parts or p.name == "AGENTS.md":
            continue
        rel = p.relative_to(WIKI).as_posix()
        text = p.read_text(encoding="utf-8")
        fm, body = parse_frontmatter(text)
        title = p.stem
        for line in fm.splitlines():
            if line.startswith("title:"):
                title = line.split(":", 1)[1].strip().strip("\"")
                break
        slug = slug_of(title)
        note = {
            "slug": slug, "title": title, "rel": rel, "body": body,
            "group": note_group(rel), "aliases": parse_aliases(fm),
        }
        notes.append(note)
        LOOKUP[norm(title)] = slug
        LOOKUP[norm(p.stem)] = slug
    # title/alias lookup (last wins is okay for unique wiki stems)
    for n in notes:
        for a in n["aliases"]:
            LOOKUP.setdefault(norm(a), n["slug"])
    return notes


WIKILINK = re.compile(r"\[\[([^\]\n]+)\]\]")


def link_parts(inner):
    target, _, label = inner.partition("|")
    target = target.split("#", 1)[0].strip()
    label = (label or inner.split("#", 1)[0]).strip()
    return target, label


def resolve_target(target):
    return LOOKUP.get(norm(target)) or LOOKUP.get(norm(target.split("/")[-1]))


def convert_wikilinks(text, resolve=True):
    def sub(m):
        target, label = link_parts(m.group(1))
        dst = resolve_target(target) if resolve else None
        if not dst:
            if resolve and target:
                UNRESOLVED.append((target, label))
            return label
        return f"[{label}](note.html?id={urllib.parse.quote(dst, safe='')})"
    return WIKILINK.sub(sub, text)


def strip_fences(text):
    return re.sub(r"(?ms)^```.*?^```\s*$", "", text)


def extract_links(body):
    out = []
    for m in WIKILINK.finditer(strip_fences(body)):
        target, _ = link_parts(m.group(1))
        dst = resolve_target(target)
        if dst:
            out.append(dst)
    return sorted(set(out))


def make_notes(notes):
    """Add link/graph metadata, summary JSON and processed md for the reader."""
    by_slug = {n["slug"]: n for n in notes}
    for n in notes:
        n["out"] = extract_links(n["body"])
        n["inn"] = []
    for n in notes:
        for dst in n["out"]:
            if dst in by_slug:
                by_slug[dst]["inn"].append(n["slug"])
    graph_ids = [n["slug"] for n in notes if n["group"] != "service"]
    graph_set = set(graph_ids)
    edges = set()
    for n in notes:
        for dst in n["out"]:
            if n["slug"] in graph_set and dst in graph_set and n["slug"] != dst:
                edges.add(tuple(sorted((n["slug"], dst))))
    deg = {s: 0 for s in graph_ids}
    for a, b in edges:
        deg[a] += 1
        deg[b] += 1
    return by_slug, graph_ids, edges, deg


def js_json(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def write_data(notes, graph_ids, edges, deg):
    by = {n["slug"]: n for n in notes}
    groups = []
    for key, meta in GROUPS.items():
        xs = [n for n in notes if n["group"] == key]
        if key == "service":
            continue
        groups.append({"k": key, "label": meta["label"], "color": meta["color"], "count": len(xs)})
    graph = {
        "groups": groups,
        "nodes": [{"id": s, "t": by[s]["title"], "g": by[s]["group"], "d": deg[s]} for s in graph_ids],
        "links": [list(e) for e in sorted(edges)],
    }
    (HERE / "assets" / "graph-data.js").write_text(
        "window.GPUI_GRAPH = " + js_json(graph) + ";\n", encoding="utf-8")

    payload = {}
    for n in notes:
        md = n["body"].strip()
        md = re.sub(r"\A# .*\n+", "", md, count=1)
        md = convert_wikilinks(md)
        payload[n["slug"]] = {
            "title": n["title"], "group": n["group"], "groupLabel": GROUPS[n["group"]]["label"],
            "color": GROUPS[n["group"]]["color"], "rel": n["rel"], "degree": deg.get(n["slug"], 0),
            "out": [{"id": s, "title": by[s]["title"]} for s in n["out"] if s in by],
            "inn": [{"id": s, "title": by[s]["title"]} for s in n["inn"]],
            "md": md,
        }
    (HERE / "assets" / "notes-data.js").write_text(
        "window.GPUI_NOTES = " + js_json(payload) + ";\n", encoding="utf-8")
    return graph, payload


def header(active):
    links = [("index.html", "index", "Обзор"), ("layers.html", "layers", "Слои"),
             ("navigation.html", "navigation", "Навигация"), ("history.html", "history", "Хронология"),
             ("use-cases.html", "usecases", "Применение"), ("atlas.html", "atlas", "Атлас")]
    def items():
        return "".join(
            f'<a href="{fn}"' + (' aria-current="page"' if key == active else '') + f'>{label}</a>'
            for fn, key, label in links)
    return f'''<header class="topbar" id="topbar">
  <div class="topbar-inner">
    <a class="brand" href="index.html" aria-label="GPUI ARCH, на главную"><span class="brand-mark" aria-hidden="true">◈</span><span class="brand-name">GPUI ARCH</span><span class="brand-badge">GPUI KIT 1.0.0</span></a>
    <nav class="topnav" aria-label="Основная навигация">{items()}<a class="topbar-repo" href="{REPO}" target="_blank" rel="noopener">GitHub ↗</a></nav>
    <details class="topbar-mobile"><summary>Меню</summary><div class="topbar-mobile-links">{items()}<a href="{REPO}" target="_blank" rel="noopener">GitHub ↗</a></div></details>
  </div>
</header>'''


def footer():
    return f'''<footer class="site-footer">
  <div class="wrap">
    <div class="footer-inner"><div class="footer-brand">GPUI ARCH · EVIDENCE-FIRST</div><div class="footer-copy"><a href="{REPO}" target="_blank" rel="noopener">github.com/yunusovt983-art/gpui_arch</a> · <a href="index.html#top">наверх ↑</a></div></div>
    <p class="footer-fine">GPUI Kit 1.0.0 · upstream GPUI 0.3.0 · 66 заметок · 44 Mermaid-диаграммы · 181 проверенная цитата · 0 ошибок валидации. Снимок 2026-12-19. Не бенчмарк: тесты и сборка не запускались.</p>
  </div>
</footer>'''


def page_head(title, desc, path="", extra=""):
    canonical = SITE + path
    return f'''<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<meta name="theme-color" content="#031017">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{SITE}og.jpg">
<link rel="canonical" href="{canonical}">
<link rel="icon" href="{vurl('favicon.svg')}" type="image/svg+xml">
<link rel="stylesheet" href="{vurl('assets/site.css')}">
{extra}
</head>'''


def build():
    notes = load_notes()
    by_slug, graph_ids, edges, deg = make_notes(notes)
    graph, payload = write_data(notes, graph_ids, edges, deg)

    for filename, meta in PAGE_META.items():
        body = (HERE / "src" / meta["template"]).read_text(encoding="utf-8").strip()
        extra = ""
        if filename == "index.html":
            extra = f'<script src="{vurl("assets/graph-data.js")}" defer></script><script src="{vurl("assets/graph.js")}" defer></script>'
        elif filename == "atlas.html":
            extra = f'<script src="{vurl("assets/notes-data.js")}" defer></script><script src="{vurl("assets/atlas.js")}" defer></script>'
        elif filename == "use-cases.html":
            extra = f'<script src="{vurl("assets/usecases.js")}" defer></script>'
        elif filename == "note.html":
            extra = f'<script src="{vurl("assets/notes-data.js")}" defer></script><script src="{vurl("assets/note.js")}" defer></script>'
        path = "" if filename == "index.html" else filename
        doc = page_head(meta["title"], meta["desc"], path) + f'''
<body class="page page--{meta["nav"]}">
<a class="skip" href="#main">К содержанию</a>
{header(meta["nav"])}
<main id="main">
{body}
</main>
{footer()}
<script src="{vurl('assets/app.js')}" defer></script>
{extra}
</body>
</html>
'''
        (HERE / filename).write_text(doc, encoding="utf-8")

    print("notes", len(notes), "graph nodes", len(graph_ids), "graph links", len(edges))
    print("groups", {g["label"]: g["count"] for g in graph["groups"]})
    from collections import Counter
    print("all groups", Counter(n["group"] for n in notes))
    print("unresolved", len(UNRESOLVED), Counter(x[0] for x in UNRESOLVED).most_common(15))


if __name__ == "__main__":
    build()
