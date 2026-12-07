# Architektura projektu menza

> **Stav: schváleno a implementováno** (11. 11. 2026). Dokument je zdroj pravdy o struktuře a rozhodnutích;
> příkazy a recepty jsou jen v [PRACOVNI_POSTUP.md](PRACOVNI_POSTUP.md), významy parametrů v [PARAMETRY.md](PARAMETRY.md).

Zásada: semestrální projekt jednoho studenta. Každé rozhodnutí níže má jednovětý důvod;
abstrakce, která by se použila jen jednou, se nepřidává.

## 1. Vrstvy a pravidla závislostí

```mermaid
flowchart LR
  cfg[config + distributions] --> inp[inputs]
  inp --> mod[model]
  mod --> met[metrics]
  met --> exp[experiments]
  exp --> out[outputs / plots]
  exp --> con[contract]
  con -. prubehy.json .-> viz[viz/build.py + JS]
```

Šipka = „smí importovat zleva doprava“, nikdy zpět. Plná čára je import v Pythonu, čárkovaná je
**jediný** přechod mezi simulací a vizualizací: soubor, ne import.

| Modul | Smí importovat | Nesmí znát |
|---|---|---|
| `distributions` | — | cokoli dalšího |
| `config` | `distributions` | model, soubory kromě JSON konfigurace |
| `inputs` | `config`, `distributions` | SimPy, model |
| `model` | `config`, `inputs` (jen datový typ `CustomerInput`) | grafy, soubory, metriky |
| `metrics` | `config`, `model` (jen datový typ `CustomerRecord`) | grafy, soubory |
| `experiments` | `config`, `inputs`, `metrics`, `model` | grafy, soubory |
| `outputs`, `plots` | `config` (výsledky jako obyčejné `dict`) | model, SimPy |
| `validation` (M/M/c) | `config`, `inputs`, `metrics`, `model`, `outputs` | grafy |
| `data_import` | `config` | model, SimPy |
| `contract` | `config`, `inputs`, `metrics`, `model`, `outputs` | šablony, HTML |
| `__main__` | vše | — |
| `viz/` (Python i JS) | **nic z `menza`** | model, metriky, konfigurace |

Pravidlo vynucuje `tests/test_layers.py` (`ast` projde importy a porovná s tabulkou; nový modul se musí do tabulky zapsat).
*Proč: pravidlo, které nikdo nehlídá, se po třech úpravách poruší.*

## 2. Struktura

```
projekt/
├─ menza/               # balíček simulace; python -m menza <příkaz>
│  ├─ __main__.py       # argparse + příkazy (run, quick, validate, contract, viz, build, test, check, golden, import-data, write-config)
│  ├─ config.py         # dataclassy, Scenario, ScenarioSpec, načtení/validace JSON, přepisy konfigurace
│  ├─ distributions.py  # Distribution + registr rozdělení
│  ├─ inputs.py         # generate_inputs (příchody, doby obsluhy)
│  ├─ model.py          # CanteenModel, CheckoutPool, CustomerRecord
│  ├─ metrics.py        # registr metrik, intervaly spolehlivosti
│  ├─ experiments.py    # registr stavitelů scénářů, běh, agregace, párová porovnání
│  ├─ outputs.py        # CSV/JSON, VYSLEDKY.md, hash zdrojů
│  ├─ plots.py          # matplotlib
│  ├─ validation.py     # M/M/c vs. teorie
│  ├─ contract.py       # simulace -> vysledky/prubehy.json
│  └─ data_import.py    # CSV s měřením -> kalibrovaná konfigurace
├─ viz/
│  ├─ build.py          # prubehy.json + geometrie z data/ + šablony -> dist/
│  ├─ surroundings.py   # okolní budovy z dat ČÚZK (data/podklady/okoli_x*) a stromy z ručních anotací (stromy_x.json)
│  ├─ src/              # TypeScript (main.ts, app/, scene/, replay.ts), styles/, HTML šablony
│  ├─ bundle.mjs        # esbuild: src -> .build/ (app.js, app.css, lib.cjs)
│  ├─ dist/             # GENEROVANÉ
│  └─ tools/            # volitelné QA, příprava půdorysu a stažení dat okolí, mimo build
├─ data/                # vstupní data a podklady (+ README s původem)
├─ vysledky/            # GENEROVANÉ (+ prubehy.json)
├─ tests/               # test_*.py, test_spatial*.cjs, golden/golden.json
├─ docs/                # ARCHITEKTURA, PRACOVNI_POSTUP, PARAMETRY, DOKUMENTACE, historie/
├─ configs/             # vznikne až prvním `import-data` (kalibrovaná konfigurace)
├─ konfigurace.json, AGENTS.md, README.md, requirements*.txt
```

Odchylky od výchozího návrhu a proč:

- **Bez `cli.py`** — `python -m menza` stejně potřebuje `__main__.py`; dva soubory by dělaly totéž.
- **Přibyl `contract.py`** — kdo kontrakt *vyrábí*, musí znát model; proto leží na straně simulace a `viz/` nezná `menza` vůbec.
- **`viz/build.py` místo `export.py`** — geometrie budovy s modelem nesouvisí, jen čte `data/*.json`; patří k vizualizaci.
- **Bez předem vytvořené `configs/`** — složka s jedním souborem je zbytečná; vznikne prvním importem dat.
- **`inputs.py` samostatně** (~90 řádků) — je to čisté rozhraní „konfigurace + seed → zákazníci“.
- **`outputs.py` zahrnuje i report** — zpráva je jen formátování shrnutí; matplotlib zůstává zvlášť, ať se neimportuje zbytečně.
- **Přibyl `data_import.py`** — jediné místo, kde se čtou CSV s měřením; model je nikdy nečte.

## 3. Datový kontrakt simulace → vizualizace

Soubor `vysledky/prubehy.json`, produkuje `menza/contract.py` (`build_contract`), čte `viz/build.py`.
Před refaktorem kontrakt existoval jen implicitně (pozice v polích, bez verze).

```jsonc
{
  "schema_version": 1,
  "data_status": "…",
  "provenance": { "code_sha256": "…", "config_sha256": "…", "seed": 20261110 },
  "meta": { "opening_hours": {…}, "default_day": "mon_thu", "food_names": […], "line_places": 5,
            "balk_limit": 80, "tray_options": […], "default_trays": 1, "salad_places": 1, "drink_places": 1,
            "seed": …, "peak_horizon": …, "arrival_start": …, "demand_note": "…", "population_source": "…",
            "population_studies": …, "hours_source": "…", "hours_checked": "…", "network_note": "…" },
  "time_unit": "centiminute",                 // celé číslo, zaokrouhleno dolů; chybějící událost = null
  "upstream_columns": ["arrival","line_start","line_end","food_index","tray_end","food_start","food_end",
                       "salad_start","salad_end","drink_start","drink_end","tray_id"],
  "payment_columns":  ["checkout_wait","checkout_duration","checkout_index"],
  "wait_part_columns": ["tray","food","salad","drink","checkout"],
  "upstreams": { "<den>:<vzor>_<balk>_t<tácy>": [[…], …] },   // sdílené mezi variantami pokladen; řádek o 1 sloupci = odmítnutý
  "scenarios": { "<den>:<volba>_<vzor>_<balk>_t<tácy>": {
      "upstream": "…", "payments": [[…], …], "cashiers": 3, "self_checkouts": 0, "tray_stations": 1,
      "wait_parts": […], "day": "mon_thu", "horizon": 150, "start": -5, "end": 240,
      "metrics": { "mean_wait": 0, "p95_wait": 0, "served": 0, "balked": 0 } } }
}
```

- Sloupce jsou **pojmenované** a součástí kontraktu; kompaktnost (sdílené `upstreams`, centiminuty) se zachovává.
- Geometrie budovy a okolí **není** součástí kontraktu; `viz/build.py` ji doplní z `data/`.
- `viz/build.py` kontrakt přijme jen s `schema_version == 1` a s přesně těmi sloupci, které očekává přehrávač
  (`viz/src/replay.ts`); převod na pozice sloupců dělá `build.py`, takže `scene/space.ts` a UI zůstaly beze změny.
  Změna sloupců = zvýšit `SCHEMA_VERSION` a upravit `build.py`, `replay.ts` a `types.ts` společně.
- Gzip + base64 obal pro offline HTML je věc `build.py`, ne kontraktu.
- Ověření: `check_contract` (ručně psaná kontrola klíčů, typů, odkazů a bilance, **bez** nové závislosti `jsonschema`),
  `tests/test_contract.py` a JS testy nad vygenerovaným HTML.

*Proč pojmenované sloupce: přidání sloupce pak nerozbije čtenáře a číslo verze řekne, kdy upravit JS.*

## 4. Rozšiřovací body (kolik míst se mění)

| Přidávám | Kde | Míst dnes → nyní |
|---|---|---|
| **Scénář** | záznam `custom_scenarios` v `konfigurace.json`, nebo jedna funkce `@scenario_builder` v `experiments.py` | 3–5 → 1 |
| **Rozdělení** | jedna funkce `@distribution(...)` v `distributions.py` | 3 → 1 |
| **Metrika** | jedna funkce `@metric(...)` v `metrics.py` | 4 → 1 |
| **Reálná data (doby obsluhy)** | CSV v `data/` → `menza import-data`; kód se nemění | nešlo → 0 míst v jádru |
| **Pohled ve vizualizaci** | šablona v `viz/src/` + řádky v `viz/build.py` | 2 → 2 |
| **Uzel obsluhy** | recept, ne framework (kap. 7) | 5 míst, zdokumentováno |

Mechanismy (obyčejné slovníky a seznamy, žádný plugin systém):

1. **Rodiny scénářů.** `experiments.py` drží seznam `SCENARIO_BUILDERS`; funkce vrací `Scenario` včetně pole `compare = (A, B)`
   pro párové porovnání (dříve v `paired_comparisons`). Pořadí registrace zachovává pořadí řádků ve výstupech.
   Scénáře lze zadat i jako data (`ScenarioSpec`: `changes`, `config_overrides`, `compare_to`); `config_overrides` se slučují
   do konfigurace (`apply_overrides`) a znovu validují, takže např. 5 vln nevyžaduje kód.
2. **Registr metrik.** Funkce `(RunView) -> float`; pořadí registrace = pořadí sloupců `opakovani.csv`. Starší pořadí souhrnu
   a párových porovnání je pevně v `SUMMARY_ORDER` a `PAIRED_ORDER` (bitová shoda), nové metriky se připojují na konec.
   Dynamické klíče (jídla, jednotlivé pokladny) řeší `@metric_group`. Jednotka a popisek žijí v registru; graf a report je zatím
   přebírají jen v kontraktu, ne ve všech textech.
3. **Registr rozdělení.** Funkce `sample(parametry, rng, size)` + kontrola parametrů + horní mez; formát JSON (`kind`, `parameters`) se nemění.

### Reálná data bez zásahu do jádra

Model nikdy nečte CSV. `menza import-data` načte `data/obsluha*.csv`, zvaliduje je (hlavička, typ zdroje, rozsah, duplicity)
a zapíše kalibrovanou konfiguraci; typy s ≥ 20 pozorováními se stanou `Distribution("empirical", …)` a každý parametr nese původ:

```jsonc
"provenance": { "payment_time": { "status": "measured", "source": "data/obsluha.csv", "n": 27 },
                "line_time":    { "status": "illustrative", "note": "žádná data" } }
```

`data_status` import nastaví na „ČÁSTEČNĚ NAMĚŘENO …“ (poptávka zůstává odhad) a `SimulationConfig.validate()` odmítne
`data_status` začínající „NAMĚŘEN…“, pokud nejsou naměřené všechny doby obsluhy. `VYSLEDKY.md` začíná výpisem původu parametrů.
*Proč: pravidlo „ilustrační data nikdy neprezentuj jako naměřená“ je tak vlastnost kódu, ne poznámka v textu.*

**Rozsah:** importují se jen doby obsluhy. Rozvrh, příchody a fronty (`data/rozvrh_*`, `prichody_*`, `fronty_*`) zůstávají zatím ruční;
jejich mapování na poptávkový model (`population_demand` vs. přímé `waves.mean_size`) je rozhodnutí o metodice, ne o architektuře.

### Ukázka rozšíření (důkaz)

`tests/test_extension.py` bez úpravy jediného souboru jádra přidává (a po sobě uklízí) nové rozdělení (`triangular`), novou metriku
(`served_per_cashier`) a scénář „výuka do 5 vln“ jako data. Skutečný zásah by byl: scénář = **1 soubor** (`konfigurace.json`, jeden záznam),
metrika = **1 soubor** (`menza/metrics.py`, jedna funkce), rozdělení = **1 soubor** (`menza/distributions.py`). Ukázkové záznamy
nejsou v `konfigurace.json` záměrně: změnily by dodané výsledky.

## 5. Reprodukovatelnost a golden regrese

- Pravidlo seedů (`seed + replication`, oddělené proudy `random_stream`) se nezměnilo; generátory a model se přesunuly doslova.
- Golden: `souhrn.csv`, `opakovani.csv`, `parova_porovnani.csv`, `priklad_stravnici.csv`, `VYSLEDKY.md` pro 2 i 30 opakování a HTML vizualizace
  (`menza-3d.html`, `menza-3d-preview.html`) v `tests/golden/golden.json`, spolu s verzemi knihoven. Mimo golden: `scenare.json` (přibyla pole
  `compare`, `config_overrides`), `reprodukovatelnost.json` (hash zdrojů se změnil z podstaty), `konfigurace_behu.json` (přibyla pole), grafy
  (závisí na verzi matplotlibu).
- Bitová shoda platí **jen pro verze z `requirements-lock.txt`**; při jiných verzích se golden testy přeskočí s upozorněním.
- `menza check` ověří 2 i 30 opakování; `menza golden` hashe přepíše po záměrné změně.
- `code_sha256` se počítá přes všechny `menza/*.py` (seřazené názvy + obsah).

## 6. Rozhodnutí a důvody

| Rozhodnutí | Proč (jedna věta) |
|---|---|
| Jediný vstup `python -m menza <příkaz>`, žádný Makefile | Jeden jazyk, funguje i na Windows, volá správný Python a podpříkazy jdou testovat; Makefile by přidal druhý nástroj. |
| `build` = `run` + `validate` + `viz`; `check` = všechny testy | Odevzdání potřebuje oboje, ale testy trvají a nemají být součástí každého buildu. |
| Staré přepínače (`--config`, `--output`, `--replications`, `--validate`) fungují | Dokumentace a návyky se nerozbijí. |
| Registry jsou seznam/slovník + dekorátor | Pro jednoho studenta je to čitelnější než plugin systém. |
| Scénář = data (`custom_scenarios`) včetně přepisů konfigurace | Nový experiment (např. 5 vln) tak nevyžaduje kód a projde stejnou validací. |
| `Scenario.compare` místo pravidel v `paired_comparisons` | Pravidlo porovnání leží u scénáře, který ho zavádí, ne na třetím místě. |
| Kontrakt = pojmenované sloupce + `schema_version` | Odstraní implicitní závislost na pozicích a dá se otestovat. |
| `viz/` nikdy neimportuje `menza` | Jinak by změna modelu rozbíjela šablony bez varování. |
| Styly offline stránky uložené v `viz/src/base-styles.html` | Dříve se brala z pluginu mimo projekt (nepřenosné); build teď nepotřebuje nic mimo repozitář. |
| Identifikátory, JSON klíče a sloupce **anglicky**; komentáře, dokumenty a názvy výstupních souborů **česky** | Kód už byl z ~95 % anglicky; přejmenování výstupů by rozbilo odkazy ve zprávě bez přínosu. |
| Golden regrese přes SHA-256 | Rychlé, malé a snadno uložitelné; při neshodě se teprve porovná obsah. |
| Historické prompty a plány v `docs/historie/` | Nejsou zdrojem pravdy, ale dokumentují postup práce s AI. |

## 7. Co se vědomě NEDĚLÁ

- **Obecný graf/pipeline obslužných uzlů.** Model má dvě cesty (`customer` pro M/M/c a `network_customer`) a `CustomerInput`/`CustomerRecord`
  mají pevná pole, která tvoří sloupce CSV a vstup vizualizace; zobecnění by změnilo spotřebu RNG a výstupy. Nový uzel je **recept**
  ([PRACOVNI_POSTUP.md](PRACOVNI_POSTUP.md)). Obecnější se to udělá, až bude druhý skutečný uzel.
- Grafy a oddíly zprávy zůstávají psané pro dosavadní rodiny scénářů; nová rodina se objeví v CSV a úplné tabulce, ne v grafech.
- Žádný plugin systém, DI kontejner, `pydantic`/`jsonschema`, ORM, bundler pro JS, CI, `pyproject.toml`.
- Žádné paralelní běhy (30 opakování ≈ 45 s).
- Žádná změna chování modelu ani čísel; jakákoli odchylka v golden je chyba refaktoru.
- Žádné přejmenování výstupních souborů.
- Import rozvrhu, příchodů a front (viz kap. 4).

## 8. Dokumentace bez duplicit

| Fakt | Jediné místo | Ostatní |
|---|---|---|
| Příkazy, recepty, kontrolní seznam | `PRACOVNI_POSTUP.md` | `README.md`, `AGENTS.md` odkazují |
| Struktura, vrstvy, kontrakt, rozhodnutí | `ARCHITEKTURA.md` | `README.md` má jen mapu dokumentů |
| Význam parametrů a sloupců výstupů | `PARAMETRY.md` + `konfigurace.json` | |
| Výsledná čísla | `vysledky/VYSLEDKY.md`, `OVERENI.md` (generované) | `DOKUMENTACE.md` je neopisuje, jen odkazuje na scénáře |
| 3D vizualizace | `viz/README.md` | |
| Původ a formát dat | `data/README.md` | `PRACOVNI_POSTUP.md` (recept) odkazuje |
| Původní zadání a plány | `docs/historie/` | označeno jako neplatný zdroj pravdy |

## 9. Provedený refaktor a jeho ověření

Kroky: (a) balíček `menza/` doslovným přesunem → (b) registry rozdělení a metrik → (c) rodiny scénářů a `config_overrides` →
(d) kontrakt a `viz/build.py` → (e) příkazy, `import-data`, provenance → (f) úklid dokumentace a mrtvého kódu.

Ověřeno po každém kroku: Python testy, golden 2 opakování; po krocích (a), (c) a na konci i golden 30 opakování. Výsledek:
CSV a `VYSLEDKY.md` bitově shodné s původním `projekt_menza.py`, obě HTML vizualizace bajt po bajtu shodné s původním exportérem
a `menza golden` přegenerovaný z nového kódu dává tytéž hashe jako uložené z původního.

Vědomě změněno: `scenare.json`, `reprodukovatelnost.json`, `konfigurace_behu.json` (nová pole / hash). Vyřazeno: 2D varianta vizualizace
(`menza.html`, šablony, `test_replay.cjs`) — archiv v `docs/historie/archiv-viz/`.
