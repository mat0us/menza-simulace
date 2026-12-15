# Pracovní postup

Receptář: co spustit a kam co patří. Proč je projekt členěný tak, jak je, vysvětluje
[ARCHITEKTURA.md](ARCHITEKTURA.md); významy parametrů [PARAMETRY.md](PARAMETRY.md).
Všechny příkazy se spouští z kořene projektu.

## 1. Prostředí a příkazy

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt     # přesné verze: requirements-lock.txt
```

### Simulace (`python -m menza <příkaz>`, níže zkráceně `menza`)

| Chci | Příkaz | Čas |
|---|---|---|
| Plný běh (30 opakování): tabulky, grafy, zpráva do `vysledky/` | `.venv/bin/python -m menza run` | ~45 s |
| Rychlý běh (2 opakování) do `vysledky_zkusebni/` | `.venv/bin/python -m menza quick` | ~3 s |
| Teoretické ověření M/M/c | `.venv/bin/python -m menza validate` | ~20 s |
| Průběhy pro vizualizaci `vysledky/prubehy.json` | `.venv/bin/python -m menza contract` | ~3 s |
| **Kompletní běh** (`run` + `validate` + `contract`) | `.venv/bin/python -m menza build` | ~70 s |
| Testy (golden jen 2 opakování) | `.venv/bin/python -m menza test` | ~10 s |
| Testy včetně golden 30 opakování | `.venv/bin/python -m menza check` | ~60 s |
| Přepsat golden po ZÁMĚRNÉ změně výsledků | `.venv/bin/python -m menza golden` | ~1 min |
| Zip k odevzdání (jen simulace) | `.venv/bin/python -m menza submission` | ~1 s |
| Z měření vytvořit kalibrovanou konfiguraci | `.venv/bin/python -m menza import-data data/obsluha.csv` | ~1 s |

Přepínače `--config`, `--output`, `--replications` platí u všech příkazů. Při opakovaném běhu se soubory
ve výstupní složce přepíší.

### Vizualizace (samostatná, složka `viz/`)

| Chci | Příkaz |
|---|---|
| Jednou nainstalovat závislosti (esbuild, TypeScript) | `cd viz && npm ci` |
| Sestavit `viz/dist/*.html` z `vysledky/prubehy.json` | `.venv/bin/python viz/build.py` |
| Testy vizualizace (sestavení, `tsc`, Python a JS testy, golden HTML) | `.venv/bin/python viz/check.py` |
| Přepsat golden HTML po ZÁMĚRNÉ změně vizualizace | `.venv/bin/python viz/check.py --golden` |

Vizualizace potřebuje jen soubor `vysledky/prubehy.json` (`menza contract` nebo `menza build`); balíček `menza` neimportuje.

## 2. Recepty „Jak přidat…“

Po změně, která záměrně mění výstupy (nový scénář, metrika), spusť `menza golden` a v odevzdané zprávě
aktualizuj odkazy na výsledky.

### Scénář

*Varianta A: data, bez kódu.* Do `konfigurace.json` přidej záznam `custom_scenarios`:

```json
"custom_scenarios": [{
  "name": "teaching_5_waves", "family": "split_teaching", "compare_to": "staggered_c3",
  "changes": {"cashiers": 3},
  "config_overrides": {
    "waves": [{"end_minute": -10, "mean_size": null, "attendance_probability": 0.85},
              {"end_minute": 10, "mean_size": null, "attendance_probability": 0.85},
              {"end_minute": 30, "mean_size": null, "attendance_probability": 0.85},
              {"end_minute": 110, "mean_size": null, "attendance_probability": 0.85},
              {"end_minute": 230, "mean_size": null, "attendance_probability": 0.85}],
    "population_demand": {"wave_shares": [0.1167, 0.1167, 0.1166, 0.1, 0.02]}}
}]
```

`changes` přepisují pole `Scenario` (např. `cashiers`, `balk_limit`, `line_places`), `config_overrides` pole
konfigurace (slovníky se slučují do hloubky, seznamy se nahrazují; `seed`, `replications` a `custom_scenarios` nelze).
`compare_to` je srovnávací scénář: do `parova_porovnani.csv` přibude rozdíl *nový − srovnávací*
(záporné čekání = zlepšení). Počet vln a `wave_shares` musí souhlasit; konfigurace se po přepisu znovu validuje.

*Varianta B: celá rodina scénářů v kódu.* Funkce v `menza/experiments.py`, přidaná na konec `FAMILIES`:

```python
def _my_family(config, base):
    return [replace(base, name=f"my_{x}", family="my_family", cashiers=x,
                    compare=("staggered_c3", f"my_{x}")) for x in (2, 4)]
```

Pořadí v `FAMILIES` určuje pořadí řádků ve výstupech. Grafy a oddíly zprávy (`plots.py`, `outputs.py`)
znají jen dosavadní rodiny; nová rodina se objeví v úplné tabulce `VYSLEDKY.md` a ve všech CSV.

### Rozdělení

V `menza/distributions.py` přidej druh do slovníku `valid` v `Distribution.validate` a větev do `Distribution.sample`;
má-li konečnou horní mez, i do `_BOUNDED`. V konfiguraci pak `{"kind": "<druh>", "parameters": [...]}`.
Horní mez je nutná pro vlny (zpoždění a rozptyl musí být omezené). Přidej řádek do tabulky v [PARAMETRY.md](PARAMETRY.md).

### Metrika

V `menza/metrics.py` přidej klíč do funkce `_..._metrics`, která počítá podobné veličiny (`Day` dává záznamy,
kohortu a okno pozorování). Pořadí klíčů = pořadí sloupců `opakovani.csv`, proto nové klíče patří **na konec**
poslední funkce (`_checkout_metrics`), jinak se změní golden. Má-li být metrika v souhrnu s intervaly
spolehlivosti nebo v párových porovnáních, připiš ji na konec `SUMMARY_METRICS` / `PAIRED_METRICS`.

### Uzel obsluhy nebo další stupeň — recept (vědomě bez frameworku)

Nový stupeň, např. odkládání tácu za pokladnou:

1. `menza/config.py`: parametry (`ServiceNetwork`: doba, kapacita) a jejich validace.
2. `menza/inputs.py`: doba obsluhy do `CustomerInput` s **novým číslem proudu** v `random_stream(seed, …, klíč)`.
   Nikdy nepřečíslovávej stávající proudy, jinak se změní všechny výsledky.
3. `menza/model.py`: zdroj v `CanteenModel.__init__`, zastávka v `network_customer` (u pultů přes `self.visit(...)`
   s novou pozicí ve `LineSlot`, za pokladnou obyčejné `with resource.request()`), pole na konec `CustomerRecord`.
4. `menza/metrics.py`: využití a čekání nového stupně.
5. `menza/contract.py` a `viz/`: jen pokud se má stupeň animovat — rozšiř kontrakt (zvyš `SCHEMA_VERSION`) a `viz/build.py`.

### Vizualizační pohled

- *Nový pohled v existující stránce:* HTML v `viz/src/menza-3d-template.html`, logika ve `viz/src/app/` a `viz/src/scene/space.ts`,
  styl ve `viz/src/styles/`; data čti jen z kontraktu (typy ve `viz/src/types.ts`).
- *Nová samostatná stránka:* šablona `viz/src/<název>-template.html` + několik řádků ve `viz/build.py` (`main`).
  Chybí-li pole, přidej je do kontraktu (`menza/contract.py`); **neimportuj `menza` ve `viz/`**.

Po změně spusť `viz/check.py`; změna se projeví v golden HTML (`viz/check.py --golden`).
Při změně vzhledu porovnej snímky před a po (`viz/tools/qa_views.cjs`, `SEL='#menza-spatial'`).

### Reálná data

Dnes se importují **doby obsluhy**; rozvrh, příchody a fronty zůstávají v konfiguraci ručně
(viz [data/README.md](../data/README.md)).

1. Zkopíruj `data/obsluha_sablona.csv` jako `data/obsluha.csv` a vyplň řádky měření. Sloupce:
   `datum, anonymni_id, typ_zdroje, zacatek_obsluhy, konec_obsluhy, doba_sekundy, poznamka`.
   `typ_zdroje` ∈ `tray_1`, `food_1`…`food_5` (sdružují se do `line_time`), `salad`, `drink`, `regular`, `self`.
2. `menza import-data data/obsluha.csv` zvaliduje soubor (hlavička, známý typ, `doba_sekundy` v intervalu (0; 1800],
   duplicity) a zapíše `configs/kalibrovana.json`. Typ s alespoň 20 pozorováními se stane `empirical` rozdělením
   s `provenance.status = "measured"`; ostatní zůstávají ilustrační s poznámkou.
3. `data_status` se **nepíše ručně**: import ho nastaví na „ČÁSTEČNĚ NAMĚŘENO …“ a konfigurace odmítne
   `data_status` začínající „NAMĚŘEN…“, pokud nejsou naměřené všechny doby obsluhy.
4. `menza build --config configs/kalibrovana.json --output vysledky_kalibrovane`. Původ parametrů se vypíše
   na začátek `VYSLEDKY.md`.
5. Do `data/` ukládej původní měření (nikdy nevymýšlej řádky), do `data/README.md` způsob sběru a zdroj.

## 3. Generované soubory — ručně se neupravují

| Soubor/složka | Čím se regeneruje |
|---|---|
| `vysledky/*` (CSV, JSON, PNG/SVG, `VYSLEDKY.md`, `OVERENI.md`, `prubehy.json`) | `menza build` |
| `tests/golden/golden.json` | `menza golden` (jen po záměrné změně výsledků) |
| `odevzdani/simulace_menzy.zip` | `menza submission` |
| `viz/dist/*` | `viz/build.py` |
| `viz/.build/*` (mezivýstup bundleru) | `viz/build.py` (volá `node viz/bundle.mjs`) |
| `viz/tests/golden.json` | `viz/check.py --golden` (jen po záměrné změně vizualizace) |
| `viz/src/pudorys-fragment.html` | `.venv/bin/python viz/tools/prepare_floorplan.py`, potom `viz/build.py` |
| `viz/data/okoli_x.npz`, `okoli_x_zabaged.json`, `okoli_x.json` | `.venv/bin/python viz/tools/stahni_okoli.py` (jednorázově, vyžaduje síť) |
| `vysledky_zkusebni/`, `viz/qa/`, `.mplconfig/`, `__pycache__/` | zahazovat |

## 4. Odevzdání simulace

`menza submission` vytvoří `odevzdani/simulace_menzy.zip` se složkou `simulace_menzy/`: `menza/`, `tests/`,
`data/`, `docs/*.md` (bez `historie/`), `vysledky/` (bez `prubehy.json`), `konfigurace.json`, `README.md`
a `requirements*.txt`. Vizualizace (`viz/`), prezentace, `AGENTS.md` a soubory pro nasazení do něj nepatří.
Rozbalený zip funguje samostatně: `python -m menza quick`, `validate` i `test` v něm projdou.

Kontrolní seznam:

- [ ] `menza build` doběhl s **30 opakováními** (`konfigurace.json`: `replications: 30`) a `vysledky/` je čerstvé.
- [ ] `menza check` je zelený (testy a **golden shoda** pro 2 i 30 opakování). Pokud jsi výsledky měnil záměrně,
      spusť `menza golden` a v popisu změny uveď proč.
- [ ] Ve zprávě (`docs/DOKUMENTACE.md`) nejsou opsaná čísla výsledků: `grep -nE "[0-9],[0-9]+ ?min" docs/DOKUMENTACE.md`
      nevrací výsledky simulace. Čísla se berou z `VYSLEDKY.md` s datem běhu.
- [ ] Nic ilustračního není prezentováno jako naměřené: `data_status` v `VYSLEDKY.md` a grafech odpovídá `provenance`.
- [ ] Žádné ručně upravené generované soubory (kap. 3).
- [ ] `menza submission` a obsah zipu zkontrolován.

## 5. Práce s AI

- **Do promptu dej:** cíl jednou větou, část (simulace / vizualizace, případně modul), omezení „výstupy se nesmí
  změnit, golden musí projít“ (nebo „změna je záměrná, přegeneruj golden“), odkaz na [ARCHITEKTURA.md](ARCHITEKTURA.md)
  a `AGENTS.md`.
- **Nejdřív návrh** (bez zápisu souborů) žádej, když se změna týká modelu (`model.py`, `inputs.py`), datového kontraktu,
  mazání nebo přesouvání souborů. Drobné úpravy podle receptů výše lze zadat rovnou.
- **Ověř výsledek:** `menza check` (a `viz/check.py` u vizualizace), diff golden souborů a `vysledky/`.
  Modelové předpoklady (L-lišta, zákaz předbíhání) jsou odhady uživatele — AI je nesmí měnit bez výslovného zadání.
- **Pro AI platí stejná pravidla jako pro lidi:** generované soubory se neupravují, ilustrační data se neprezentují jako naměřená.
