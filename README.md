# GPUI ARCH — сайт об архитектуре GPUI

Статический сайт-исследование архитектуры **GPUI Kit 1.0.0** и upstream **GPUI 0.3.0**.

- Live: <https://yunusovt983-art.github.io/gpui_arch/>
- Источник-вики: `GPUI/gpui-kit-1.0.0/` (66 заметок, 44 Mermaid-диаграммы, 181 проверенная цитата)
- Справочник по коду: <https://github.com/yunusovt983-art/gpui>

## Страницы

- `index.html` — hero, живой граф 64 заметок, тезис, числа, три линзы, hotspots;
- `layers.html` — GPUI engine → Base → Component → Shell → фасад, state ownership, путь кадра;
- `navigation.html` — Symbol Index → AST → LSP, feature isolation, границы доказательств;
- `history.html` — 9–19 декабря 2026, governance и проверка утверждений OpenNET;
- `use-cases.html` — трейдинговый терминал, биржевой стакан, 3D-визуализация и скриншот-референс;
- `atlas.html` — 66 заметок с поиском и фильтром, а также вход в 8 категорий;
- `categories/<slug>/index.html` — 8 отдельных категорийных страниц (`architecture`, `deep-dives`, `concepts`, `crates`, `indexes`, `research`, `entry`, `service`);
- `note-<slug>.html` — 66 статических страниц заметок с уникальными title/description/OG; `note.html?id=…` — старая читалка (noindex) для обратной совместимости.

Данные (`assets/graph-data.js`, `assets/notes-data.js`) генерируются `build_site.py`
из `GPUI/gpui-kit-1.0.0/`; статический контент и CSS/JS лежат в `src/`, `assets/`.

## Локально

```sh
python3 -m http.server 8000
# → http://localhost:8000/index.html
```

Сайт не требует сборки для просмотра. Читалка заметок использует CDN `marked` и
`mermaid`; без сети будет показана ссылка на атлас. `build_site.py` также
генерирует `sitemap.xml`, JSON-LD, OG/Twitter-метаданные, категории и
`note-<slug>.html`. Это статический срез, а не бенчмарк: тесты и сборка GPUI Kit
не запускались.
