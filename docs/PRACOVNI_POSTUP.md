# Pracovní postup

Receptář: co spustit a kam co patří. Proč je projekt členěný tak, jak je, vysvětluje
[ARCHITEKTURA.md](ARCHITEKTURA.md); významy parametrů [PARAMETRY.md](PARAMETRY.md).
Všechny příkazy se spouští z kořene projektu.

## 1. Prostředí a příkazy

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt     # přesné verze: requirements-lock.txt
```

Jediný vstupní bod je `python -m menza <příkaz>` (zdůvodnění v ARCHITEKTURA.md); níže zkráceně `menza`.

| Chci | Příkaz | Čas |
|---|---|---|
| Plný běh (30 opakování): tabulky, grafy, zpráva do `vysledky/` | `.venv/bin/python -m menza run` | ~45 s |
| Rychlý běh (2 opakování) do `vysledky_zkusebni/` | `.venv/bin/python -m menza quick` | ~3 s |
| Teoretické ověření M/M/c | `.venv/bin/python -m menza validate` | ~20 s |
| Kontrakt `vysledky/prubehy.json` pro vizualizaci | `.venv/bin/python -m menza contract` | ~3 s |
| Obnovit vizualizaci (`viz/dist/`) | `.venv/bin/python -m menza viz` | ~4 s |
| **Kompletní build** (`run` + `validate` + `viz`) | `.venv/bin/python -m menza build` | ~70 s |
| Testy (Python + JS; golden jen 2 opakování) | `.venv/bin/python -m menza test` | ~40 s |
| Testy včetně golden 30 opakování | `.venv/bin/python -m menza check` | ~70 s |
| Přepsat golden po ZÁMĚRNÉ změně výsledků | `.venv/bin/python -m menza golden` | ~1 min |
| Z měření vytvořit kalibrovanou konfiguraci | `.venv/bin/python -m menza import-data data/obsluha.csv` | ~1 s |

Přepínače `--config`, `--output`, `--replications` platí u všech příkazů; zápis `menza --replications 2`
bez příkazu spustí `run`. Při opakovaném běhu se soubory ve výstupní složce přepíší.
JS testy (`tests/test_spatial*.cjs`) čtou `viz/dist/menza-3d.html` (vytvoří ho `viz` nebo `build`) a moduly z `viz/.build/lib.cjs` (sestaví `node viz/bundle.mjs`; dělá to `menza test`).
První spuštění vyžaduje `npm ci` (nainstaluje `esbuild` a `typescript` podle `package-lock.json`).

## 2. Recepty „Jak přidat…“

U každého receptu je **počet míst, které se mění**. Po změně, která záměrně mění výstupy (nový scénář, metrika),
spusť `menza golden` (viz kap. 4) a v odevzdané zprávě aktualizuj odkazy na výsledky.

### Scénář — 1 místo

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

*Varianta B: celá rodina scénářů v kódu.* Jedna funkce s dekorátorem v `menza/experiments.py`:

```python
@scenario_builder
def _my_family(config, base):
    return [replace(base, name=f"my_{x}", family="my_family", cashiers=x,
                    compare=("staggered_c3", f"my_{x}")) for x in (2, 4)]
```

Pořadí registrace určuje pořadí řádků ve výstupech. Pozor: grafy a oddíly zprávy (`menza/plots.py`, `outputs.py`)
znají jen dosavadní rodiny; nová rodina se objeví v úplné tabulce `VYSLEDKY.md` a ve všech CSV, ne v grafech.

### Rozdělení — 1 místo

V `menza/distributions.py` jedna funkce s dekorátorem; `Distribution`, validace a načítání JSON se nemění:

```python
@distribution("triangular", valid=lambda p: len(p) == 3 and p[0] <= p[1] <= p[2], upper_bound=max)
def _triangular(p, rng, size):
    return rng.triangular(*p, size=size)
```

V konfiguraci pak `{"kind": "triangular", "parameters": [0.5, 1.0, 2.0]}`. `upper_bound` je nutné pro vlny
(zpoždění a rozptyl musí mít konečnou horní mez). Přidej řádek do tabulky v [PARAMETRY.md](PARAMETRY.md).

### Metrika — 1 místo

V `menza/metrics.py` jedna funkce s dekorátorem; dostane `RunView` (záznamy, kohortu, okno pozorování):

```python
@metric("served_per_cashier", unit="osob", label="Obsloužení na pokladnu", paired=True)
def _served_per_cashier(v):
    return len(v.cohort) / max(1, v.scenario.cashiers + v.scenario.self_checkouts)
```

Metrika se objeví v `opakovani.csv`, v souhrnu s intervaly spolehlivosti (`aggregate=True`, výchozí) a v párových
porovnáních (`paired=True`). Nové metriky se řadí na konec sloupců; pořadí starších je pevně dané v `SUMMARY_ORDER`
a `PAIRED_ORDER` (kvůli bitově shodným CSV). Metriky s dynamickými názvy (podle počtu jídel) řeší `@metric_group`.

### Uzel obsluhy nebo další stupeň — recept (více míst, vědomě bez frameworku)

Obecný „graf uzlů“ projekt nemá (důvod: ARCHITEKTURA.md, kap. 7). Nový stupeň, např. odkládání tácu za pokladnou:

1. `menza/config.py`: parametry (`ServiceNetwork`: doba, kapacita) a jejich validace; `load_config` je převezme automaticky.
2. `menza/inputs.py`: doba obsluhy do `CustomerInput` a jeho generování s **novým číslem proudu** v `random_stream(seed, …, klíč)`.
   Nikdy nepřečíslovávej stávající proudy, jinak se změní všechny výsledky.
3. `menza/model.py`: zdroj v `CanteenModel.__init__`, zastávka v `network_customer` (u pultů přes `self.visit(...)`
   s novou pozicí ve `LineSlot`, za pokladnou obyčejné `with resource.request()`), pole ve `CustomerRecord`.
4. `menza/metrics.py`: využití a čekání nového stupně (`@metric`).
5. `menza/contract.py` a `viz/`: jen pokud se má stupeň animovat — rozšiř kontrakt (zvyš `SCHEMA_VERSION`) a `viz/build.py`.

### Vizualizační pohled — 2 místa

- *Nový pohled v existující stránce:* HTML v `viz/src/menza-3d-template.html`, logika v `viz/src/app/` a `viz/src/scene/space.ts`, styl v `viz/src/styles/`; data čti jen z kontraktu (typy v `viz/src/types.ts`).
- *Nová samostatná stránka:* šablona `viz/src/<název>-template.html` + několik řádků v `viz/build.py` (`main`).
  Chybí-li ti pole, přidej je do kontraktu (`menza/contract.py`, kap. 3 v ARCHITEKTURA.md); **neimportuj `menza` ve `viz/`**.

Po změně spusť `menza viz` a `menza test` (sestaví JS/CSS, typová kontrola `tsc`, JS testy); změna se projeví i v golden hashích HTML (`menza golden`).
Při změně vzhledu porovnej snímky před a po (`viz/tools/qa_views.cjs`, `SEL='#menza-spatial'`): refaktoring musí dát byte shodné PNG.

### Reálná data — 0 míst v jádru

Dnes se importují **doby obsluhy**; rozvrh, příchody a fronty zůstávají v konfiguraci ručně (jejich mapování na model poptávky vyžaduje
rozhodnutí, viz [data/README.md](../data/README.md)).

1. Zkopíruj `data/obsluha_sablona.csv` jako `data/obsluha.csv` a vyplň řádky měření. Sloupce:
   `datum, anonymni_id, typ_zdroje, zacatek_obsluhy, konec_obsluhy, doba_sekundy, poznamka`.
   `typ_zdroje` ∈ `tray_1`, `food_1`…`food_5` (sdružují se do `line_time`), `salad`, `drink`, `regular`, `self`.
2. `menza import-data data/obsluha.csv` zvaliduje soubor (hlavička, známý typ, `doba_sekundy` v intervalu (0; 1800],
   duplicity) a zapíše `configs/kalibrovana.json`. Typ s alespoň 20 pozorováními se stane `empirical` rozdělením (v minutách)
   s `provenance.status = "measured"` (zdroj, n); ostatní zůstávají ilustrační s poznámkou.
3. `data_status` se **nepíše ručně**: import ho nastaví na „ČÁSTEČNĚ NAMĚŘENO …“ (poptávka zůstává odhad) a konfigurace odmítne
   `data_status` začínající „NAMĚŘEN…“, pokud nejsou naměřené všechny doby obsluhy.
4. `menza run --config configs/kalibrovana.json --output vysledky_kalibrovane` (a `menza viz --config … --output …`).
   Původ parametrů se vypíše na začátek `VYSLEDKY.md`.
5. Do `data/` ukládej původní měření (nikdy nevymýšlej řádky), do `data/README.md` způsob sběru a licenci/zdroj.

## 3. Generované soubory — ručně se neupravují

| Soubor/složka | Čím se regeneruje |
|---|---|
| `vysledky/*` (CSV, JSON, PNG/SVG, `VYSLEDKY.md`, `OVERENI.md`, `prubehy.json`) | `menza build` |
| `viz/dist/*` | `menza viz` |
| `viz/.build/*` (mezivýstup bundleru) | `node viz/bundle.mjs`, volá ho `menza viz` i `menza test`; nepatří do odevzdání |
| `viz/src/pudorys-fragment.html` | `.venv/bin/python viz/tools/prepare_floorplan.py`, potom `menza viz` |
| `data/podklady/okoli_x.npz`, `okoli_x_zabaged.json`, `okoli_x.json` | `.venv/bin/python viz/tools/stahni_okoli.py` (jednorázově, vyžaduje síť; potom `menza viz`, `menza golden`) |
| `tests/golden/golden.json` | `menza golden` (jen po záměrné změně výsledků) |
| `vysledky_zkusebni/`, `viz/qa/`, `.mplconfig/`, `__pycache__/` | zahazovat; nejsou součástí odevzdání |

## 4. Kontrolní seznam před odevzdáním

- [ ] `menza build` doběhl s **30 opakováními** (`konfigurace.json`: `replications: 30`) a `vysledky/` je čerstvé.
- [ ] `menza check` je zelený: Python testy, JS testy a **golden shoda** (2 i 30 opakování). Pokud jsi výsledky měnil záměrně,
      `menza golden` a v popisu změny uveď proč (scénář, metrika, nová data).
- [ ] `vysledky/reprodukovatelnost.json` odpovídá aktuálnímu kódu (hash se píše při každém `run`).
- [ ] Ve zprávě (`docs/DOKUMENTACE.md`) nejsou opsaná čísla výsledků: `grep -nE "[0-9],[0-9]+ ?min" docs/DOKUMENTACE.md` nevrací
      výsledky simulace. Čísla se berou z `VYSLEDKY.md` s datem běhu.
- [ ] Nic ilustračního není prezentováno jako naměřené: `data_status` v hlavičce `VYSLEDKY.md`, grafů a vizualizace odpovídá
      `provenance`; slovo „naměřeno“ jen u dat, která mají záznam v `data/`.
- [ ] Žádné ručně upravené generované soubory (kap. 3); porovnání s předchozím stavem (např. `vysledky/` před a po) nese jen záměrné změny.

## 5. Práce s AI

- **Do promptu dej:** cíl jednou větou, vrstvu (např. „jen `menza/metrics.py`“), omezení „výstupy se nesmí změnit, golden musí
  projít“ (nebo naopak „změna je záměrná, přegeneruj golden“), odkaz na [ARCHITEKTURA.md](ARCHITEKTURA.md) a [AGENTS.md](../AGENTS.md).
- **Nejdřív návrh** (bez zápisu souborů) žádej, když se změna týká modelu (`model.py`, `inputs.py`), datového kontraktu,
  mazání nebo přesouvání souborů, nebo když zadání nejde splnit v 1–2 místech. Drobné úpravy podle receptů výše lze zadat rovnou.
- **Ověř výsledek:** `menza check` (ne jen „AI říká, že testy prošly“), diff `tests/golden/golden.json` a `vysledky/` (co se změnilo
  a proč), v dokumentaci hledej čísla bez zdroje. Modelové předpoklady (L-lišta, zákaz předbíhání) jsou odhady uživatele — AI je nesmí
  měnit bez výslovného zadání.
- **Pro AI platí stejná pravidla jako pro lidi:** generované soubory se neupravují, ilustrační data se neprezentují jako naměřená.
