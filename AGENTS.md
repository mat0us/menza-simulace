# AGENTS.md — pravidla pro AI agenty

Semestrální projekt MS: SimPy simulace menzy MENDELU (Python) + 3D vizualizace (HTML/JS). Komunikuj **česky**.
Podrobnosti: [docs/ARCHITEKTURA.md](docs/ARCHITEKTURA.md) (proč), [docs/PRACOVNI_POSTUP.md](docs/PRACOVNI_POSTUP.md) (jak), [docs/STYL_KODU.md](docs/STYL_KODU.md) (jak psát kód).

## Příkazy (z kořene projektu, vždy `.venv/bin/python`)
Simulace (`menza/`, odevzdává se):
- `-m menza build` — simulace (30 opakování) + ověření M/M/c + průběhy `vysledky/prubehy.json`
- `-m menza quick` — rychlý běh, 2 opakování, do `vysledky_zkusebni/`
- `-m menza check` — testy simulace + golden shoda (2 i 30 opakování); `-m menza test` bez 30 opakování
- `-m menza golden` — přepíše golden hashe; jen po ZÁMĚRNÉ změně výsledků
- `-m menza submission` — zip jen se simulací do `odevzdani/`

Vizualizace (`viz/`, samostatná, neodevzdává se; první použití `cd viz && npm ci`):
- `viz/build.py` — `viz/dist/*.html` z `vysledky/prubehy.json`; `viz/check.py` — testy a golden HTML (`--golden`)

## Mapa
- `menza/` — balíček simulace (config, distributions, inputs, model, metrics, experiments, outputs, plots, validation, contract, data_import, `__main__`)
- `tests/` — testy simulace a `golden/` · `data/` — vstupy simulace (původ v `data/README.md`) · `konfigurace.json` — jediný vstup parametrů
- `vysledky/` — generované výstupy · `docs/` — dokumentace, `historie/` = archiv
- `viz/` — samostatná vizualizace: `build.py`, `check.py`, `data/`, `src/` (TypeScript, styly, šablony), `tests/`, `tools/`, `dist/` (generované), `.build/` (mezivýstup)

## Pravidla
1. **Vrstvy** jen jedním směrem: config/distributions → inputs → model → metrics → experiments → outputs/plots/contract.
   Model nezná grafy ani soubory. `menza/` o `viz/` neví; `viz/` **neimportuje `menza`**, čte jen `vysledky/prubehy.json`.
   Hlídají `tests/test_layers.py` a `viz/tests/test_build.py`.
2. **Generované soubory se neupravují ručně**: `vysledky/*`, `viz/dist/*`, `viz/.build/*`, `tests/golden/golden.json`, `viz/tests/golden.json`, `viz/src/pudorys-fragment.html`.
   Regenerace viz [PRACOVNI_POSTUP.md](docs/PRACOVNI_POSTUP.md), kap. 3.
3. **Reprodukovatelnost:** stejná konfigurace a verze knihoven dají bitově stejná CSV (`tests/test_golden.py`). Nepřečíslovávej
   RNG proudy (`random_stream`), neměň pořadí sloupců ani scénářů; nové věci se připojují na konec.
   Změna čísel ve výsledcích při refaktoru je chyba, ne zlepšení.
4. **Ilustrační data nikdy neprezentuj jako naměřená.** `data_status` nesmí tvrdit „naměřeno“ bez `provenance` (hlídá `validate`); nevymýšlej měření ani řádky v `data/`.
   Předpoklady L-lišty (kapacita ~22) a zákazu předbíhání jsou **odhady uživatele**; neměň je bez zadání a výsledky označuj jako podmíněné.
5. **Rozšiřování:** nový scénář = záznam `custom_scenarios` v konfiguraci; rozdělení a metrika = pár řádků v `distributions.py`
   / `metrics.py`; recepty v [PRACOVNI_POSTUP.md](docs/PRACOVNI_POSTUP.md). Žádné frameworky ani nové závislosti bez zdůvodnění.
6. **Před přesunem či smazáním souboru** napiš co a proč a nech schválit. Změny modelu a kontraktu nejdřív navrhni, pak implementuj.
7. Po každé změně spusť `-m menza check` (u změn vizualizace i `viz/check.py`) a v odpovědi uveď skutečný výsledek (i neúspěch).

## Jazyk
Komunikace, komentáře, docstringy a dokumenty **česky**. Identifikátory v kódu, klíče JSON a názvy sloupců **anglicky**
(`rail_capacity`, `mean_wait`); názvy výstupních souborů pro čtenáře zprávy zůstávají české (`souhrn.csv`, `vysledky/`).
