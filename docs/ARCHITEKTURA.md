# Architektura projektu menza

Dokument je zdroj pravdy o struktuře a rozhodnutích; příkazy a recepty jsou jen
v [PRACOVNI_POSTUP.md](PRACOVNI_POSTUP.md), významy parametrů v [PARAMETRY.md](PARAMETRY.md).

Zásada: semestrální projekt jednoho studenta. Každé rozhodnutí má jednovětý důvod;
abstrakce, která by se použila jen jednou, se nepřidává.

## 1. Dvě samostatné části

| Část | Složky | Závislosti | Odevzdává se |
|---|---|---|---|
| **Simulace** | `menza/`, `tests/`, `data/`, `konfigurace.json`, `docs/`, `vysledky/` | Python: SimPy, NumPy, SciPy, matplotlib | ano (`python -m menza submission`) |
| **Vizualizace** | `viz/` (kód, `viz/data/`, `viz/tests/`, npm) | Python + Node (esbuild, TypeScript) | ne |

Jediné spojení je **soubor** `vysledky/prubehy.json` (kap. 4): simulace ho zapíše (`menza contract`),
vizualizace ho čte (`viz/build.py`). Simulace o vizualizaci neví nic, vizualizace neimportuje `menza`
(hlídá `viz/tests/test_build.py`). *Proč: simulaci lze odevzdat, spustit a otestovat bez složky `viz/`.*

## 2. Vrstvy simulace

```mermaid
flowchart LR
  cfg[config + distributions] --> inp[inputs]
  inp --> mod[model]
  mod --> met[metrics]
  met --> exp[experiments]
  exp --> out[outputs / plots]
  exp --> con[contract]
  con -. prubehy.json .-> viz[viz/]
```

Šipka = „smí importovat zleva doprava“, nikdy zpět.

| Modul | Obsah | Smí importovat |
|---|---|---|
| `distributions` | `Distribution`: druhy rozdělení, kontrola, losování | — |
| `config` | dataclassy konfigurace, `Scenario`, načtení JSON, kontrola, přepisy | `distributions` |
| `inputs` | `generate_inputs`: kdo přijde, kdy a jak dlouho ho co zdrží | `config`, `distributions` |
| `model` | SimPy model: L-lišta, tácy, pulty, pokladny, odmítání; `CustomerRecord` | `config`, `inputs` |
| `metrics` | `summarize_run` (metriky jednoho dne), intervaly spolehlivosti | `config`, `model` |
| `experiments` | rodiny scénářů, běh opakování, souhrny, párová porovnání | `config`, `inputs`, `metrics`, `model` |
| `outputs`, `plots` | CSV/JSON, `VYSLEDKY.md`, grafy (matplotlib) | `config`; `plots` i `outputs` |
| `validation` | ověření modelu pokladen proti M/M/c (Erlang C) | `config`, `inputs`, `metrics`, `model`, `outputs` |
| `data_import` | naměřené doby obsluhy (CSV) → kalibrovaná konfigurace | `config` |
| `contract` | průběhy strávníků pro vizualizaci (`prubehy.json`) | `config`, `inputs`, `metrics`, `model`, `outputs` |
| `__main__` | příkazy `python -m menza …` | vše |

Model nezná grafy ani soubory; výsledky mezi vrstvami jsou obyčejná data (`dict`, dataclassy).
Pravidlo vynucuje `tests/test_layers.py`. *Proč: pravidlo, které nikdo nehlídá, se po třech úpravách poruší.*

## 3. Struktura

```
projekt/
├─ menza/               # balíček simulace (moduly viz kap. 2)
├─ tests/               # testy simulace, golden/golden.json
├─ data/                # vstupy simulace: populace MENDELU, šablony měření, podklady o výdejně (+ README)
├─ docs/                # ARCHITEKTURA, PRACOVNI_POSTUP, PARAMETRY, DOKUMENTACE, STYL_KODU, historie/
├─ vysledky/            # GENEROVANÉ výstupy simulace (+ prubehy.json pro vizualizaci)
├─ konfigurace.json     # jediný vstup parametrů
├─ viz/                 # SAMOSTATNÁ vizualizace (není součástí odevzdání simulace)
│  ├─ build.py          # prubehy.json + viz/data + šablony -> viz/dist/
│  ├─ check.py          # testy vizualizace a golden HTML
│  ├─ surroundings.py   # okolní budovy a stromy z dat ČÚZK
│  ├─ data/             # půdorys, rozmístění pultů, ortofoto, výškopis, stromy
│  ├─ src/              # TypeScript, CSS, HTML šablony
│  ├─ tests/            # Python a JS testy, golden.json (hashe HTML)
│  ├─ tools/            # volitelné QA a jednorázová stažení podkladů
│  ├─ dist/             # GENEROVANÉ HTML
│  └─ package.json      # esbuild + typescript (`cd viz && npm ci`)
└─ README.md, AGENTS.md, requirements*.txt, vercel.json (nasazení viz/dist)
```

## 4. Datový kontrakt simulace → vizualizace

Soubor `vysledky/prubehy.json`, vyrábí `menza/contract.py` (`build_contract`), čte `viz/build.py`.

```jsonc
{
  "schema_version": 1,
  "data_status": "…",
  "provenance": { "code_sha256": "…", "config_sha256": "…", "seed": 20261110 },
  "meta": { "opening_hours": {…}, "default_day": "mon_thu", "food_names": […], "line_places": 5,
            "balk_limit": 80, "tray_options": […], "default_trays": 1, "salad_places": 1, "drink_places": 1, … },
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

- Sloupce jsou pojmenované; `viz/build.py` přijme jen `schema_version == 1` a přesně tyto sloupce.
  Změna sloupců = zvýšit `SCHEMA_VERSION` a upravit `build.py`, `replay.ts` a `types.ts` společně.
- Geometrie budovy a okolí není součástí kontraktu; doplní ji `viz/build.py` z `viz/data/`.
- Ověření: `check_contract` (struktura), hash obsahu v `tests/golden/golden.json` (simulace)
  a hashe HTML ve `viz/tests/golden.json` (vizualizace).

*Proč pojmenované sloupce: přidání sloupce nerozbije čtenáře a číslo verze řekne, kdy upravit JS.*

## 5. Rozšiřování

| Přidávám | Kde |
|---|---|
| **Scénář** | záznam `custom_scenarios` v `konfigurace.json` (bez kódu), nebo funkce v `experiments.py` přidaná do `FAMILIES` |
| **Rozdělení** | větev v `Distribution.validate` a `Distribution.sample` (`distributions.py`) |
| **Metrika** | klíč v jedné z funkcí `_..._metrics` v `metrics.py`; do souhrnu/párů přes `SUMMARY_METRICS`, `PAIRED_METRICS` |
| **Reálná data (doby obsluhy)** | CSV v `data/` → `menza import-data`; kód se nemění |
| **Uzel obsluhy** | recept v [PRACOVNI_POSTUP.md](PRACOVNI_POSTUP.md) (vědomě bez frameworku, kap. 7) |

Scénáře jako data (`ScenarioSpec`: `changes`, `config_overrides`, `compare_to`): `config_overrides` se slučují
do konfigurace (`apply_overrides`) a znovu validují, takže např. 5 vln nevyžaduje kód (`tests/test_extension.py`).

### Reálná data bez zásahu do jádra

Model nikdy nečte CSV. `menza import-data` načte `data/obsluha*.csv`, zvaliduje je a zapíše kalibrovanou
konfiguraci; typy s ≥ 20 pozorováními se stanou `Distribution("empirical", …)` a každý parametr nese původ:

```jsonc
"provenance": { "payment_time": { "status": "measured", "source": "data/obsluha.csv", "n": 27 },
                "line_time":    { "status": "illustrative", "note": "žádná data" } }
```

`SimulationConfig.validate()` odmítne `data_status` začínající „NAMĚŘEN…“, pokud nejsou naměřené všechny doby obsluhy.
*Proč: pravidlo „ilustrační data nikdy neprezentuj jako naměřená“ je vlastnost kódu, ne poznámka v textu.*
Rozvrh, příchody a fronty se zatím neimportují (mapování na poptávkový model je rozhodnutí o metodice).

## 6. Reprodukovatelnost a golden regrese

- Pravidlo seedů: opakování `i` používá `seed + i`; každá náhodná veličina má vlastní proud `random_stream(seed, …)`,
  takže jiný počet pokladen ani odmítnutí neposune ostatní losování (společná náhodná čísla).
- `tests/golden/golden.json`: SHA-256 `souhrn.csv`, `opakovani.csv`, `parova_porovnani.csv`, `priklad_stravnici.csv`,
  `VYSLEDKY.md` pro 2 i 30 opakování a obsahu kontraktu (bez hashe kódu). Mimo golden: `scenare.json`,
  `reprodukovatelnost.json` (hash zdrojů), `konfigurace_behu.json`, grafy (závisí na verzi matplotlibu).
- `viz/tests/golden.json`: SHA-256 obou HTML sestavených z `vysledky/prubehy.json`.
- Bitová shoda platí jen pro verze z `requirements-lock.txt`; při jiných verzích se golden testy přeskočí.

## 7. Rozhodnutí a důvody

| Rozhodnutí | Proč (jedna věta) |
|---|---|
| Jediný vstup `python -m menza <příkaz>`, žádný Makefile | Jeden jazyk, funguje i na Windows a volá správný Python. |
| Vizualizace je samostatná složka s vlastními testy a golden | Simulaci jde odevzdat a ověřit bez Node a bez 3D podkladů. |
| Metriky v jedné funkci místo registru s dekorátory | Pořadí sloupců CSV je vidět přímo v kódu; registr přidával nepřímost bez užitku. |
| Rozdělení a rodiny scénářů jako obyčejné `if` a seznam funkcí | Pět druhů a devět rodin se čte snáz přímo než přes registr. |
| Scénář = data (`custom_scenarios`) včetně přepisů konfigurace | Nový experiment nevyžaduje kód a projde stejnou validací. |
| `Scenario.compare` | Pravidlo porovnání leží u scénáře, který ho zavádí. |
| Kontrakt = pojmenované sloupce + `schema_version` | Odstraní implicitní závislost na pozicích a dá se otestovat. |
| Identifikátory, JSON klíče a sloupce anglicky; komentáře, dokumenty a názvy výstupů česky | Kód byl z většiny anglicky; přejmenování výstupů by rozbilo odkazy ve zprávě. |
| Golden regrese přes SHA-256 | Rychlé a malé; při neshodě se teprve porovná obsah. |

## 8. Co se vědomě NEDĚLÁ

- **Obecný graf obslužných uzlů.** Model má dvě cesty (`network_customer` a `simple_customer` pro M/M/c);
  pevná pole `CustomerInput`/`CustomerRecord` tvoří sloupce CSV a vstup vizualizace. Nový uzel je recept.
- Grafy a oddíly zprávy znají jen dosavadní rodiny scénářů; nová rodina se objeví v CSV a úplné tabulce.
- Žádný plugin systém, `pydantic`/`jsonschema`, CI, `pyproject.toml`, paralelní běhy (30 opakování ≈ 45 s).
- Žádná změna chování modelu ani čísel při úpravách kódu; jakákoli odchylka v golden je chyba.
- Import rozvrhu, příchodů a front (kap. 5).

## 9. Dokumentace bez duplicit

| Fakt | Jediné místo |
|---|---|
| Příkazy, recepty, kontrolní seznam | `PRACOVNI_POSTUP.md` |
| Struktura, vrstvy, kontrakt, rozhodnutí | `ARCHITEKTURA.md` |
| Význam parametrů a sloupců výstupů | `PARAMETRY.md` + `konfigurace.json` |
| Výsledná čísla | `vysledky/VYSLEDKY.md`, `OVERENI.md` (generované) |
| Text zprávy | `DOKUMENTACE.md` (čísla neopisuje) |
| 3D vizualizace | `viz/README.md` |
| Původ a formát dat | `data/README.md` |
| Původní zadání a plány | `docs/historie/` (není zdroj pravdy) |
