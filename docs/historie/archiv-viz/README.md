# Archiv vizualizace

Soubory vyřazené při refaktoru (nejsou součástí buildu a **nemusí fungovat**; zachovány jen pro historii):

| Soubor | Důvod vyřazení |
|---|---|
| `menza-template.html`, `menza-floorplan-template.html` | Starší 2D varianty; nic je negeneruje, udržovaná je jen 3D vizualizace |
| `test_replay.cjs`, `qa_browser.cjs` | Testy/QA starší 2D stránky (`menza.html`, `menza-2d-preview.html`) |
| `export_prubehy.py` | Nahrazen `menza/contract.py` (simulace → kontrakt) a `viz/build.py` (kontrakt → HTML) |
| `generate_previews.py` | Nahrazen `viz/build.py`; závisel na skriptu v cache pluginu Codexu (nepřenosné), styly jsou nyní v `viz/src/base-styles.html` |

Smazané jako duplicitní vygenerované výstupy: `viz/menza.html`, `viz/menza-2d-preview.html`, `viz/menza-preview.html`
(bajtově shodný alias `menza-3d-preview.html`). Původní stav celého projektu před refaktorem uchovává záloha vytvořená před jeho zahájením.
