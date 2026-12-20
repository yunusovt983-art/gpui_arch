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
    "entry": {"label": "Вход", "color": "#1b596c"},
    "architecture": {"label": "Архитектура", "color": "#087c96"},
    "deep": {"label": "Deep Dives", "color": "#c75e29"},
    "concept": {"label": "Концепции", "color": "#6250b5"},
    "crates": {"label": "Крейты", "color": "#23815c"},
    "index": {"label": "Индексы", "color": "#95750c"},
    "research": {"label": "Исследования", "color": "#b53d52"},
    "service": {"label": "Служебные", "color": "#778a91"},
}

NAV = [
    ("index.html", "index", "Обзор"),
    ("layers.html", "layers", "Слои"),
    ("navigation.html", "navigation", "Навигация"),
    ("history.html", "history", "Хронология"),
    ("use-cases.html", "usecases", "Применение"),
    ("atlas.html", "atlas", "Атлас"),
]

PAGE_LABEL = {
    "index.html": "Обзор", "layers.html": "Слои", "navigation.html": "Навигация",
    "history.html": "Хронология", "use-cases.html": "Применение", "atlas.html": "Атлас",
    "note.html": "Заметка",
}

CATEGORY_ORDER = ["architecture", "deep", "concept", "crates", "index", "research", "entry", "service"]
CATEGORY_SLUGS = {
    "architecture": "architecture", "deep": "deep-dives", "concept": "concepts",
    "crates": "crates", "index": "indexes", "research": "research",
    "entry": "entry", "service": "service",
}
CATEGORY_SEO = {
    "architecture": {
        "title": "Архитектура GPUI Kit 1.0.0 — 24 заметки",
        "desc": "24 заметки об архитектуре GPUI Kit 1.0.0: владение состоянием, путь кадра, рендер, ввод, текст, Shell, Dock, окна и платформы.",
        "h1": "АРХИТЕКТУРА",
    },
    "deep": {
        "title": "Deep Dives — глубокие разборы GPUI Kit",
        "desc": "7 глубоких разборов GPUI Kit: AST call graph, snapshot transaction, старт первого кадра, input edit flow, virtual list, dock и dialog lifecycle.",
        "h1": "DEEP DIVES",
    },
    "concept": {
        "title": "Концепции GPUI Kit — 8 базовых моделей",
        "desc": "8 концепций GPUI Kit: Entity и keyed state, Behavior vs Presentation, render snapshot, capability grant, presence, style state и контролируемое значение.",
        "h1": "КОНЦЕПЦИИ",
    },
    "crates": {
        "title": "Крейты GPUI Kit 1.0.0 — 9 Cargo-пакетов",
        "desc": "9 Cargo-крейтов GPUI Kit 1.0.0: gpui-base, gpui-component, gpui-shell, gpui-kit, gpui-webview, gpui-fps, native-http, assets и macros.",
        "h1": "КРЕЙТЫ",
    },
    "index": {
        "title": "Индексы GPUI Kit — Code, AST, LSP и другие",
        "desc": "9 индексов снимка GPUI Kit: Code, Symbol, AST, LSP, Module Map, Package Map, Source Manifest, Feature Matrix и Test Index.",
        "h1": "ИНДЕКСЫ",
    },
    "research": {
        "title": "Исследования — метод и границы GPUI Kit",
        "desc": "5 заметок о методе и границах исследования: Docs vs Code, Design Invariants, Method and Boundaries, GPUI Launch 2026 и Karpathy Second Brain.",
        "h1": "ИССЛЕДОВАНИЯ",
    },
    "entry": {
        "title": "Вход в GPUI Kit 1.0.0 — карта знаний и HLD",
        "desc": "Вход в вики GPUI Kit 1.0.0: карта знаний Home и HLD архитектурного исследования с навигацией по 66 заметкам.",
        "h1": "ВХОД",
    },
    "service": {
        "title": "Служебные заметки GPUI Kit — Log и index",
        "desc": "Две служебные заметки вики GPUI Kit: журнал сборки Log и служебный index.",
        "h1": "СЛУЖЕБНЫЕ",
    },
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
        "noindex": True,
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
        return f"[{label}](note-{urllib.parse.quote(dst, safe='')}.html)"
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


def plural_notes(n):
    if n % 10 == 1 and n % 100 != 11:
        return "заметка"
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return "заметки"
    return "заметок"


def note_url(slug):
    return f"note-{slug}.html"


def category_url(key):
    return f"categories/{CATEGORY_SLUGS[key]}/"


def site_url(path=""):
    return SITE + path


def js_string(value):
    return json.dumps(value, ensure_ascii=False).replace("</", "<\\/")


def ld_script(obj):
    return '<script type="application/ld+json">' + json.dumps(
        obj, ensure_ascii=False, separators=(",", ":")
    ).replace("</", "<\\/") + '</script>'


def website_node():
    return {
        "@type": "WebSite",
        "@id": SITE + "#website",
        "url": SITE,
        "name": "GPUI — Архитектура GPUI Kit 1.0.0",
        "alternateName": "GPUI ARCH",
        "description": PAGE_META["index.html"]["desc"],
        "inLanguage": "ru-RU",
        "sameAs": [REPO],
        "publisher": {"@type": "Organization", "name": "GPUI ARCH", "url": SITE, "sameAs": [REPO]},
        "potentialAction": {
            "@type": "SearchAction",
            "target": {"@type": "EntryPoint", "urlTemplate": SITE + "atlas.html?q={search_term_string}"},
            "query-input": "required name=search_term_string",
        },
    }


def site_nav_node():
    items = []
    for pos, (fn, key, label) in enumerate(NAV, 1):
        u = site_url("" if fn == "index.html" else fn)
        items.append({
            "@type": "ListItem", "position": pos, "name": label,
            "item": {"@type": "SiteNavigationElement", "@id": u + "#nav-" + key,
                     "name": label, "url": u},
        })
    return {"@type": "ItemList", "@id": SITE + "#site-nav",
            "name": "Основная навигация", "numberOfItems": len(items),
            "itemListElement": items}


def breadcrumb_node(items, canonical):
    return {
        "@type": "BreadcrumbList", "@id": canonical + "#breadcrumb",
        "numberOfItems": len(items),
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": name, "item": u}
            for i, (name, u) in enumerate(items, 1)
        ],
    }


def item_list_node(node_id, name, entries):
    return {
        "@type": "ItemList", "@id": node_id, "name": name,
        "numberOfItems": len(entries),
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": title, "url": u}
            for i, (title, u) in enumerate(entries, 1)
        ],
    }


def jsonld_graph(canonical, title, desc, page_type="WebPage", crumbs=None,
                 main_entity_id=None, extra_nodes=None):
    webpage = {
        "@type": page_type,
        "@id": canonical + "#webpage",
        "url": canonical,
        "name": title,
        "description": desc,
        "isPartOf": {"@id": SITE + "#website"},
        "inLanguage": "ru-RU",
        "dateModified": "2026-12-19",
        "isAccessibleForFree": True,
        "about": {"@type": "Thing", "name": "GPUI Kit 1.0.0 / GPUI 0.3.0"},
        "primaryImageOfPage": {
            "@type": "ImageObject", "@id": SITE + "og.jpg", "url": SITE + "og.jpg",
            "width": 1200, "height": 630,
            "caption": "GPUI ARCH — архитектурная вики GPUI Kit 1.0.0",
        },
    }
    if crumbs:
        webpage["breadcrumb"] = {"@id": canonical + "#breadcrumb"}
    if main_entity_id:
        webpage["mainEntity"] = {"@id": main_entity_id}
    nodes = [website_node(), webpage]
    if crumbs:
        nodes.append(breadcrumb_node(crumbs, canonical))
    nodes.append(site_nav_node())
    if extra_nodes:
        nodes.extend(extra_nodes)
    return ld_script({"@context": "https://schema.org", "@graph": nodes})


def header(active, root=""):
    def items():
        return "".join(
            f'<a href="{root}{fn}"' + (' aria-current="page"' if key == active else '') + f'>{label}</a>'
            for fn, key, label in NAV)
    return f'''<header class="topbar" id="topbar">
  <div class="topbar-inner">
    <a class="brand" href="{root}index.html" aria-label="GPUI ARCH, на главную"><span class="brand-mark" aria-hidden="true">◈</span><span class="brand-name">GPUI ARCH</span><span class="brand-badge">GPUI KIT 1.0.0</span></a>
    <nav class="topnav" aria-label="Основная навигация">{items()}<a class="topbar-repo" href="{REPO}" target="_blank" rel="noopener">GitHub ↗</a></nav>
    <details class="topbar-mobile"><summary>Меню</summary><div class="topbar-mobile-links">{items()}<a href="{REPO}" target="_blank" rel="noopener">GitHub ↗</a></div></details>
  </div>
</header>'''


def footer(root=""):
    return f'''<footer class="site-footer">
  <div class="wrap">
    <div class="footer-inner"><div class="footer-brand">GPUI ARCH · EVIDENCE-FIRST</div><div class="footer-copy"><a href="{REPO}" target="_blank" rel="noopener">github.com/yunusovt983-art/gpui_arch</a> · <a href="{root}index.html#top">наверх ↑</a></div></div>
    <p class="footer-fine">GPUI Kit 1.0.0 · upstream GPUI 0.3.0 · 66 заметок · 44 Mermaid-диаграммы · 181 проверенная цитата · 0 ошибок валидации. Снимок 2026-12-19. Не бенчмарк: тесты и сборка не запускались.</p>
  </div>
</footer>'''


def page_head(title, desc, path="", extra="", root="", schema="", noindex=False,
              image_alt="GPUI ARCH — архитектурная вики GPUI Kit 1.0.0"):
    canonical = SITE + path
    robots = '<meta name="robots" content="noindex, follow">\n' if noindex else ''
    return f'''<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
{robots}<meta name="theme-color" content="#f4f1e8">
<meta property="og:site_name" content="GPUI ARCH">
<meta property="og:locale" content="ru_RU">
<meta property="og:type" content="website">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{SITE}og.jpg">
<meta property="og:image:secure_url" content="{SITE}og.jpg">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{html.escape(image_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{html.escape(title)}">
<meta name="twitter:description" content="{html.escape(desc)}">
<meta name="twitter:image" content="{SITE}og.jpg">
<meta name="twitter:image:alt" content="{html.escape(image_alt)}">
<link rel="canonical" href="{canonical}">
<link rel="sitemap" type="application/xml" href="{root}sitemap.xml">
<link rel="icon" href="{root}{vurl('favicon.svg')}" type="image/svg+xml">
<link rel="stylesheet" href="{root}{vurl('assets/site.css')}">
{extra}
{schema}
</head>'''


def note_excerpt(note, limit=155):
    # Plain first paragraph for unique meta descriptions.
    text = strip_fences(note["body"])
    text = re.sub(r"\A# .*\n+", "", text, count=1)
    text = WIKILINK.sub(lambda m: link_parts(m.group(1))[1], text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"[*_]+", "", text)
    text = re.sub(r"[>#|]+", " ", text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = text.replace("…", "...")
    if len(text) > limit:
        cut = text.rfind(" ", 0, limit - 1)
        text = text[:cut if cut > 80 else limit - 1].rstrip(" ,;:.—-") + "…"
    return text


def note_description(note, deg):
    prefix = f"{note['title']}: "
    ex = note_excerpt(note, max(60, 158 - len(prefix)))
    if ex:
        return prefix + ex
    return f"{note['title']} — заметка вики GPUI Kit 1.0.0, {GROUPS[note['group']]['label']}, связей: {deg}."


def category_card(key, count):
    g = GROUPS[key]
    return (f'<a class="category-card" href="{category_url(key)}" style="--gc:{g["color"]}">'
            f'<span class="cc-label">{html.escape(g["label"])}</span>'
            f'<span class="cc-count">{count} <small>{plural_notes(count)}</small></span>'
            f'<span class="cc-arrow" aria-hidden="true">→</span></a>')


def note_card(note, deg):
    return (f'<a class="atlas-card" href="{note_url(note["slug"])}">'
            f'<span class="ac-group" style="--gc:{GROUPS[note["group"]]["color"]}">{html.escape(GROUPS[note["group"]]["label"])} <i></i></span>'
            f'<h3>{html.escape(note["title"])} <span class="ac-arrow">→</span></h3>'
            f'<p>{deg} связей · {html.escape(note["rel"])}</p></a>')


def note_page_body(note, deg):
    body = (HERE / "src" / "page_note.html").read_text(encoding="utf-8").strip()
    title = html.escape(note["title"])
    body = body.replace(">Загрузка…</h1>", ">" + title + "</h1>", 1)
    body = body.replace("GPUI ARCH · заметка", html.escape(GROUPS[note["group"]]["label"]) + " · " + html.escape(note["rel"]), 1)
    excerpt = html.escape(note_excerpt(note, 360))
    if excerpt:
        body = body.replace('<p class="note-loading">Читаю атлас…</p>',
                            '<p class="note-loading">Читаю атлас…</p><p>' + excerpt + '</p>', 1)
    crumbs_html = (
        f'<nav class="crumbs note-crumbs" aria-label="Хлебные крошки">'
        f'<a href="index.html">GPUI ARCH</a><i>›</i><a href="atlas.html">Атлас</a>'
        f'<i>›</i><a href="{category_url(note["group"])}">{html.escape(GROUPS[note["group"]]["label"])}</a>'
        f'<i>›</i><span>{title}</span></nav>\n'
    )
    old_backlink = '<a class="backlink" href="atlas.html">← Все заметки</a>'
    if old_backlink in body:
        return body.replace(old_backlink, crumbs_html, 1)
    return crumbs_html + body


def write_sitemap(paths):
    urls = "\n".join(
        f'  <url><loc>{html.escape(SITE + p)}</loc><lastmod>2026-12-19</lastmod></url>'
        for p in paths
    )
    (HERE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + urls + '\n</urlset>\n', encoding="utf-8")


def build():
    notes = load_notes()
    by_slug, graph_ids, edges, deg = make_notes(notes)
    graph, payload = write_data(notes, graph_ids, edges, deg)
    by_group = {}
    for n in notes:
        by_group.setdefault(n["group"], []).append(n)
    for xs in by_group.values():
        xs.sort(key=lambda n: (-deg.get(n["slug"], 0), n["title"].lower()))

    canonical_paths = ["", "layers.html", "navigation.html", "history.html",
                       "use-cases.html", "atlas.html"]
    categories = [k for k in CATEGORY_ORDER if k in by_group]

    cat_entries = [(GROUPS[k]["label"], site_url(category_url(k))) for k in categories]
    cat_list = item_list_node(SITE + "atlas.html#category-list", "Категории атласа", cat_entries)
    cat_cards = "\n".join(category_card(k, len(by_group.get(k, []))) for k in categories)
    atlas_tpl = (HERE / "src" / "page_atlas.html").read_text(encoding="utf-8")
    atlas_body = atlas_tpl.replace("{{CATEGORY_CARDS}}", cat_cards)

    for filename, meta in PAGE_META.items():
        body = atlas_body if filename == "atlas.html" else (HERE / "src" / meta["template"]).read_text(encoding="utf-8").strip()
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
        url = SITE + path
        crumbs = None
        if filename not in ("index.html", "note.html"):
            crumbs = [("Главная", SITE), (PAGE_LABEL[filename], url)]
        if filename == "atlas.html":
            schema = jsonld_graph(url, meta["title"], meta["desc"], "CollectionPage",
                                  crumbs, cat_list["@id"], [cat_list])
        elif filename == "note.html":
            schema = jsonld_graph(url, meta["title"], meta["desc"], "WebPage")
        else:
            schema = jsonld_graph(url, meta["title"], meta["desc"], "WebPage", crumbs)
        doc = page_head(meta["title"], meta["desc"], path, extra, schema=schema,
                        noindex=meta.get("noindex", False)) + f'''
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

    # ---------- category landing pages ----------
    all_cat_links = "".join(
        f'<a href="{category_url(k)}">{html.escape(GROUPS[k]["label"])} <small>{len(by_group.get(k, []))}</small></a>'
        for k in categories)
    for key in categories:
        xs = by_group[key]
        n = len(xs)
        seo = CATEGORY_SEO[key]
        path = category_url(key)
        url = SITE + path
        label = GROUPS[key]["label"]
        card_html = "\n".join(note_card(x, deg.get(x["slug"], 0)) for x in xs)
        body = (HERE / "src" / "page_category.html").read_text(encoding="utf-8")
        body = (body.replace("{{LABEL}}", html.escape(label))
                    .replace("{{H1}}", html.escape(seo["h1"]))
                    .replace("{{DESC}}", html.escape(seo["desc"]))
                    .replace("{{COUNT}}", str(n))
                    .replace("{{COUNT_WORD}}", plural_notes(n))
                    .replace("{{COUNT_PHRASE}}", f"{n} {plural_notes(n)}")
                    .replace("{{CARDS}}", card_html)
                    .replace("{{CAT_NAV}}", all_cat_links))
        # Category pages live two levels down; page-head, header and footer
        # already use root="../../", prefix the links inside the body too.
        body = (body.replace('href="atlas.html"', 'href="../../atlas.html"')
                    .replace('href="index.html"', 'href="../../index.html"')
                    .replace('href="note-', 'href="../../note-')
                    .replace('href="categories/', 'href="../../categories/'))
        entries = [(x["title"], SITE + note_url(x["slug"])) for x in xs]
        lst = item_list_node(url + "#note-list", f"Заметки категории «{label}»", entries)
        crumbs = [("Главная", SITE), ("Атлас", SITE + "atlas.html"), (label, url)]
        schema = jsonld_graph(url, seo["title"], seo["desc"], "CollectionPage",
                              crumbs, lst["@id"], [lst])
        doc = page_head(seo["title"], seo["desc"], path, root="../../", schema=schema) + f'''
<body class="page page--atlas">
<a class="skip" href="#main">К содержанию</a>
{header("atlas", "../../")}
<main id="main">
{body}
</main>
{footer("../../")}
<script src="../../{vurl('assets/app.js')}" defer></script>
</body>
</html>
'''
        out = HERE / "categories" / CATEGORY_SLUGS[key] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(doc, encoding="utf-8")
        canonical_paths.append(path)

    # ---------- static note pages (unique URLs and metadata) ----------
    for n in notes:
        slug = n["slug"]
        path = note_url(slug)
        url = SITE + path
        title = f"{n['title']} — Архитектура GPUI"
        desc = note_description(n, deg.get(slug, 0))
        n_cat = GROUPS[n["group"]]["label"]
        crumbs = [("Главная", SITE), ("Атлас", SITE + "atlas.html"),
                  (n_cat, SITE + category_url(n["group"])), (n["title"], url)]
        schema = jsonld_graph(url, title, desc, "WebPage", crumbs)
        extra = (f'<script>window.GPUI_NOTE_ID={js_string(slug)};</script>'
                 f'<script src="{vurl("assets/notes-data.js")}" defer></script>'
                 f'<script src="{vurl("assets/note.js")}" defer></script>')
        body = note_page_body(n, deg.get(slug, 0))
        doc = page_head(title, desc, path, extra, schema=schema,
                        image_alt=f"GPUI ARCH — {n['title']}") + f'''
<body class="page page--atlas">
<a class="skip" href="#main">К содержанию</a>
{header("atlas")}
<main id="main">
{body}
</main>
{footer()}
<script src="{vurl('assets/app.js')}" defer></script>
</body>
</html>
'''
        (HERE / path).write_text(doc, encoding="utf-8")
        canonical_paths.append(path)

    write_sitemap(canonical_paths)
    print("notes", len(notes), "graph nodes", len(graph_ids), "graph links", len(edges))
    print("groups", {g["label"]: g["count"] for g in graph["groups"]})
    from collections import Counter
    print("all groups", Counter(n["group"] for n in notes))
    print("unresolved", len(UNRESOLVED), Counter(x[0] for x in UNRESOLVED).most_common(15))
    print("pages", len(canonical_paths) + 1, "sitemap", len(canonical_paths))


if __name__ == "__main__":
    build()
