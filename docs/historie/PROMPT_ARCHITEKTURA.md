> **Historický dokument — není zdroj pravdy.** Zachovává zadání nebo plán z doby vzniku; cesty a příkazy v něm mohou být zastaralé. Aktuální stav: [ARCHITEKTURA.md](../ARCHITEKTURA.md), [PRACOVNI_POSTUP.md](../PRACOVNI_POSTUP.md).

# Prompt: Architektura projektu a pracovní postup (rozšiřitelnost)

> Použití: vlož do nové relace Codexu s pracovním adresářem v kořeni projektu. Cílem je **nejdřív
> navrhnout a odsouhlasit** architekturu a pracovní postup, teprve potom
> refaktorovat. Výsledek (`ARCHITEKTURA.md`, případně `AGENTS.md`) pak slouží jako
> trvalá instrukce pro všechny další relace.

## 1. Role
Jsi softwarový architekt se zkušeností s vědeckými simulacemi v Pythonu (SimPy,
NumPy) a s malými frontend nástroji. Chci, aby se projekt dal bezpečně rozšiřovat
(nové scénáře, nové typy uzlů, nová data, nové vizualizace) a abych věděl, **jak
s ním pracovat a kam co patří**. Důraz je na jednoduchost: je to semestrální
projekt jednoho studenta, ne enterprise systém. Žádná zbytečná abstrakce.

## 2. Aktuální stav (zjisti sám a ověř)
Přečti si kód, než cokoli navrhneš. Z přehledu vím:

- `projekt_menza.py` (~850 řádků) je **monolit**: konfigurace (`SimulationConfig`, `Distribution`, `Wave`…), generování vstupů, SimPy model (`CanteenModel`, `CheckoutPool`), metriky, experimenty, agregace, grafy, report, ověření M/M/c a CLI v jednom souboru.
- `konfigurace.json` je jediný vstup parametrů; `vysledky/` jsou generované výstupy včetně `reprodukovatelnost.json` (hash zdrojáku).
- `viz/` je samostatná vrstva: `export_prubehy.py` importuje `projekt_menza`, spouští jeden seed pro 24 kombinací, vkládá data do HTML šablon (zástupné značky) a generuje `menza.html`, `menza-3d.html`. Existuje i `menza-preview.html`, `menza-2d-preview.html`, `menza-3d-preview.html` (nejasný vztah, patrně duplicitní).
- `data/` obsahuje šablony měření (`*_sablona.csv`), GIS/layout JSON a podklady (PDF/PNG).
- Testy: `test_projekt_menza.py` (Python), `viz/test_*.cjs` (Node).
- Dokumentace: `README.md`, `DOKUMENTACE.md`, `data/README.md`, `vysledky/*.md`, `PROMPT.md`.
- Žádný git, žádný jednotný příkaz pro build/test, `__pycache__` a `.mplconfig` v kořeni.

## 3. Cíle architektury
1. **Oddělené vrstvy s jednosměrnými závislostmi:**
   `konfigurace → vstupy (generátory) → model → metriky → experimenty → výstupy (CSV/JSON/grafy/report) → vizualizace`.
   Model nesmí znát grafy ani soubory; vizualizace nesmí znát interní detaily modelu mimo definovaný **datový kontrakt**.
2. **Datový kontrakt mezi simulací a vizualizací** (např. `prubehy.json` se schématem a verzí). Vizualizace čte kontrakt, ne importuje model. Kontrakt je zdokumentovaný a ověřený testem.
3. **Rozšiřitelnost bez editace jádra**, minimálně pro:
   - nový experiment / scénář (přidání záznamu do konfigurace nebo jedné funkce, ne úprava tří míst),
   - nové rozdělení pravděpodobnosti (registr místo řetězce `if/elif`),
   - nový typ obslužného uzlu nebo další stupeň za pokladnou,
   - nová metrika (registrace metriky s názvem, jednotkou a agregací),
   - načtení **reálných dat** (rozvrh, měření) místo ilustračních parametrů, včetně validace a jasného označení původu dat (`data_status`),
   - nový pohled ve vizualizaci (další šablona/modul).
4. **Reprodukovatelnost:** seedy, verze, hash zdrojů a konfigurace zůstanou zachovány; stejná konfigurace dá **bitově stejné** CSV jako dnes (regresní test).
5. **Jediný vstupní bod** pro práci: jeden příkaz pro simulaci, testy, generování vizualizace a kompletní build (např. `Makefile` nebo `python -m menza <příkaz>`; zvol jednodušší a zdůvodni).
6. **Dokumentace jako zdroj pravdy bez duplicit:** každý fakt (příkazy, struktura, parametry) je na jednom místě, ostatní jen odkazují.

## 4. Navrhovaná cílová struktura (výchozí návrh, kritizuj ho)
```
projekt/
├─ menza/                  # balíček
│  ├─ config.py            # dataclassy, načtení/validace JSON
│  ├─ distributions.py     # registr rozdělení
│  ├─ inputs.py            # generování příchodů (vlny, pozadí)
│  ├─ model.py             # SimPy: linka, pokladny, odmítání
│  ├─ metrics.py           # metriky + agregace + intervaly spolehlivosti
│  ├─ experiments.py       # build_scenarios, běh, párová porovnání
│  ├─ outputs.py           # CSV/JSON/report
│  ├─ plots.py             # matplotlib grafy
│  ├─ validation.py        # M/M/c vs. teorie
│  └─ cli.py               # argparse, jediný vstup
├─ viz/
│  ├─ export.py            # simulace → prubehy.json (kontrakt)
│  ├─ build.py             # kontrakt + šablony → HTML fragmenty
│  ├─ src/                 # šablony, spatial_scene.js, styly
│  └─ dist/                # generované (negitovat ručně)
├─ data/                   # vstupní data (+ README s původem a licencí)
├─ configs/                # konfigurace (výchozí, citlivostní, kalibrovaná)
├─ vysledky/               # generované výstupy
├─ tests/                  # py + js, regresní „golden" soubory
├─ docs/                   # ARCHITEKTURA.md, DOKUMENTACE.md, PRACOVNI_POSTUP.md
├─ AGENTS.md               # stručná pravidla pro AI agenty (Codex ho čte automaticky)
├─ Makefile (nebo cli)
└─ requirements*.txt
```
Pokud je jiné členění pro tuto velikost lepší (např. méně souborů), řekni to.
**Nepřesouvej soubory dřív, než odsouhlasím návrh.**

## 5. Postup práce
1. **Průzkum (jen čtení):** zmapuj závislosti (kdo co importuje), duplicity (`*-preview.html`, `PROMPT.md` vs. README), místa s tvrdě zadrátovanými hodnotami a místa, kde přidání nového scénáře dnes vyžaduje změnu na více místech. Výstup: stručná mapa + max. 10 nálezů.
2. **Návrh** do `docs/ARCHITEKTURA.md`: vrstvy a pravidla závislostí (diagram v textu/mermaid), datový kontrakt, rozšiřovací body, rozhodnutí a jejich důvody, co se vědomě **nedělá**. Počkej na můj souhlas.
3. **Pojistka před refaktorem:** vytvoř „golden" regresi (výstupy `souhrn.csv`, `opakovani.csv`, `parova_porovnani.csv` při 30 opakováních i při `--replications 2`) a ulož její hash. Inicializuj git (`git init`, `.gitignore` pro `.venv`, `__pycache__`, `.mplconfig`, generované výstupy podle dohody) a udělej výchozí commit **předtím**, než cokoli přesuneš.
4. **Refaktor po malých krocích**, každý samostatný commit a po každém kroku zelené testy + shodné golden výstupy: (a) balíček a přesun beze změny logiky → (b) registr rozdělení a metrik → (c) scénáře jako data → (d) kontrakt a oddělení `viz` → (e) CLI/Makefile → (f) úklid duplicit.
5. **Ukázka rozšíření** (důkaz, že architektura funguje): přidej jeden nový scénář (např. „rozdělená výuka do 5 vln") a jeden nový typ metriky **bez editace jádra**; popiš, které soubory bylo nutné změnit (cíl: 1–2).
6. **Pracovní postup** do `docs/PRACOVNI_POSTUP.md` (viz sekce 6) a stručné `AGENTS.md`.

## 6. Co musí popisovat `PRACOVNI_POSTUP.md` (receptáře, ne eseje)
- Nastavení prostředí a **jeden příkaz** pro: simulaci, rychlý běh (2 opakování), plný běh (30), testy, regeneraci vizualizace, kompletní build.
- Recepty „Jak přidat …": scénář · rozdělení · metriku · uzel obsluhy · vizualizační pohled · **reálná data** (formát CSV, validace, přepnutí `data_status` z ilustračních na naměřená).
- Pravidla pro generované soubory (co se nikdy needituje ručně a čím se regeneruje).
- Kontrolní seznam před odevzdáním: 30 opakování, golden shoda, testy py + js, aktualizace `vysledky/`, kontrola, že žádné číslo v dokumentaci není opsané z ilustrační kostry.
- Postup práce s AI: co dát do promptu, kdy žádat nejdřív návrh, jak ověřit výsledek.

## 7. Obsah `AGENTS.md` (max. ~60 řádků)
Příkazy (build/test/run), mapa adresářů s jednou větou, pravidla závislostí vrstev, zákaz ručních úprav generovaných souborů, požadavek reprodukovatelnosti, pravidlo „ilustrační data nikdy neprezentuj jako naměřená", jazyk (komunikace česky, identifikátory konzistentně — **rozhodni a zapiš, zda anglicky nebo česky**, dnes je to mix) a odkaz na `docs/ARCHITEKTURA.md`.

## 8. Omezení a pravidla
- Chování simulace a čísla ve výsledcích se **nesmí změnit**. Pokud se změní, je to chyba refaktoru, ne „zlepšení".
- Žádné nové závislosti bez zdůvodnění; žádné frameworky (plugin systémy, DI kontejnery, ORM). Registr = obyčejný slovník/dekorátor.
- Každé rozhodnutí v architektuře zapiš jednou větou „proč" — ať jde obhájit u zkoušky/obhajoby.
- Projekt je školní: preferuj čitelnost před obecností. Pokud je abstrakce použitá jen jednou, nepřidávej ji.
- Komunikuj česky. Než přesuneš nebo smažeš soubor, vypiš, co a proč, a **smazání duplicit (`*-preview.html` aj.) nech schválit**.

## 9. Kritéria přijetí
- Nový scénář / rozdělení / metrika se přidá úpravou 1–2 míst (doloženo ukázkou).
- Golden výstupy shodné s předrefaktorovými; všechny testy (py + js) zelené.
- Jeden příkaz postaví vše od simulace po HTML.
- `docs/ARCHITEKTURA.md`, `docs/PRACOVNI_POSTUP.md` a `AGENTS.md` existují, nemají duplicity a odpovídají skutečnému stavu.
- Vizualizace čte výhradně datový kontrakt, ne interní objekty modelu.
