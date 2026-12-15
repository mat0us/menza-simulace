# Simulace samoobslužné menzy

Semestrální projekt MS: síť obslužných stanovišť, vlnové příchody po výuce,
odmítání před tácy a porovnání kapacity výdeje a pokladen pomocí SimPy.
Tok: **tác → jedno z pěti různých jídel → volitelně salát → volitelně pití → pokladna**.

**Počty prezenčních studií AF, LDF a PEF jsou doložené statistikami MENDELU 2025.
Podíly přítomnosti v areálu a volby X, doby obsluhy i odmítání jsou pracovní odhady.
Konce bloků a fronta od 10:55 vycházejí ze zkušenosti uživatele. Kompletní rozvrh
ani sčítání návštěv zatím nemáme.** [Podklady a výpočty](data/NAVSTEVNOST_MENDELU.md).
Výsledky vznikají vlastní simulací; doporučení pro skutečný provoz vyžaduje kalibraci.

## Rychlý start

Python 3.11+ (ověřeno na 3.13); přesné verze knihoven jsou v `requirements-lock.txt`.

```bash
python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m menza build    # simulace (30 opakování) + ověření M/M/c + průběhy pro vizualizaci
.venv/bin/python -m menza check    # testy včetně shody výstupů s golden hashi
.venv/bin/python -m menza submission   # zip jen se simulací do odevzdani/
```

**Vizualizace** (3D přehrávání průběhů) je samostatná složka `viz/` a do odevzdání simulace nepatří;
se simulací sdílí jen soubor `vysledky/prubehy.json`. Sestavení: `cd viz && npm ci` (jednou),
pak `.venv/bin/python viz/build.py`; testy `.venv/bin/python viz/check.py`. Podrobnosti: `viz/README.md`.

Vše ostatní (jednotlivé kroky, recepty „jak přidat…“, kontrolní seznam před odevzdáním):
**[docs/PRACOVNI_POSTUP.md](docs/PRACOVNI_POSTUP.md)**.

## Kam co patří

| Dokument | Obsah |
|---|---|
| [docs/PRACOVNI_POSTUP.md](docs/PRACOVNI_POSTUP.md) | Příkazy, recepty, pravidla pro generované soubory, kontrolní seznam, práce s AI |
| [docs/ARCHITEKTURA.md](docs/ARCHITEKTURA.md) | Struktura, vrstvy a pravidla závislostí, datový kontrakt, rozhodnutí a jejich důvody |
| [docs/STYL_KODU.md](docs/STYL_KODU.md) | Pravidla stylu kódu (čitelnost) a jak se ověřuje, že přepis nemění výsledky |
| [docs/PARAMETRY.md](docs/PARAMETRY.md) | Význam klíčů `konfigurace.json` a sloupců výstupů, interpretace výsledků |
| [docs/DOKUMENTACE.md](docs/DOKUMENTACE.md) | Text zprávy: popis systému, metodika, experimenty, ověření, omezení |
| `viz/README.md` | Samostatná 3D vizualizace: pohledy, přesnost, soubory (mimo odevzdání simulace) |
| [data/README.md](data/README.md) | Plán měření, formát CSV a původ podkladů |
| [vysledky/VYSLEDKY.md](vysledky/VYSLEDKY.md) | Generovaný závěr a tabulka všech variant (neupravuje se ručně) |
| `AGENTS.md` | Stručná pravidla pro AI agenty (mimo odevzdání) |
| `docs/historie/` | Zadání, plány a archiv — není zdroj pravdy (mimo odevzdání) |
