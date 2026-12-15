"""Zápis CSV/JSON a automatická zpráva VYSLEDKY.md.

Tady se nic nepočítá: hotové výsledky z `experiments.py` se jen uloží do souborů.
Zpráva `VYSLEDKY.md` se skládá z oddílů; každý oddíl je jedna funkce, která vrací
seznam řádků textu.

Jak číst tento soubor (od shora dolů):
  1. Soubory            hash zdrojů, zápis JSON a CSV, zápis tabulek experimentu
  2. Pomocné funkce     původ parametrů a formát intervalu v tabulkách
  3. Zpráva             `write_report` skládá oddíly `_..._lines` v pořadí zprávy
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from dataclasses import asdict
from pathlib import Path

from .config import SimulationConfig, clock_time


PACKAGE_DIR = Path(__file__).resolve().parent


# === 1. Soubory ===

def source_sha256() -> str:
    """Hash všech zdrojů balíčku (seřazené názvy + obsah), ať je vidět každá změna."""
    digest = hashlib.sha256()
    for path in sorted(PACKAGE_DIR.glob("*.py")):
        digest.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")

    return digest.hexdigest()


def write_json(path: Path, value) -> None:
    """Zapíše hodnotu jako čitelný JSON (česky, bez NaN)."""
    text = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)
    path.write_text(text + "\n", encoding="utf-8")


def _csv_value(value):
    """Nekonečno a NaN se v tabulce zapíšou jako prázdná buňka."""
    if isinstance(value, float) and not math.isfinite(value):
        return ""

    return value


def write_csv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    """Zapíše řádky do CSV; sloupce jsou ve stejném pořadí, v jakém se poprvé objeví."""
    if rows:
        fields = list(dict.fromkeys(key for row in rows for key in row))
    else:
        fields = fields or []

    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: _csv_value(value) for key, value in row.items()})


def write_experiment_results(results, output: Path) -> None:
    """Zapíše tabulky experimentu (`results` je `experiments.ExperimentResults`)."""
    write_csv(output / "opakovani.csv", results.rows)
    write_csv(output / "souhrn.csv", results.summaries)
    write_csv(output / "parova_porovnani.csv", results.comparisons)
    write_csv(output / "priklad_stravnici.csv",
              results.example_records, results.example_fields)
    write_json(output / "scenare.json",
               [asdict(scenario) for scenario in results.scenarios])


# === 2. Pomocné funkce pro zprávu ===

def provenance_lines(config: SimulationConfig) -> list[str]:
    """Původ parametrů; do zprávy jde jen tehdy, když existuje (výchozí ho nemá)."""
    if not config.provenance:
        return []

    lines = ["Původ parametrů:", ""]
    for name, item in sorted(config.provenance.items()):
        if item["status"] == "measured":
            detail = f"naměřeno, n={item['n']}, zdroj {item['source']}"
        else:
            detail = f"ilustrační ({item.get('note', '')})"
        lines.append(f"- `{name}`: {detail}")

    return [*lines, ""]


def format_interval(row: dict, metric: str, scale: float = 1.0) -> str:
    """Buňka tabulky: `průměr [dolní; horní]`, nebo pomlčka bez definovaného průměru."""
    mean, low, high = (row[f"{metric}_{part}"] * scale
                       for part in ("mean", "low", "high"))
    if not math.isfinite(mean):
        return "—"

    return f"{mean:.2f} [{low:.2f}; {high:.2f}]"


def _table_row(cells: list[str]) -> str:
    """Řádek markdownové tabulky."""
    return "| " + " | ".join(cells) + " |"


# Složky čekání v pořadí cesty strávníka: (klíč metriky, název v tabulce a grafu).
WAIT_STAGES = [("tray", "Tácy"), ("food", "Jídlo"), ("salad", "Salát"),
                ("drink", "Pití"), ("exit", "Výstup z linky"), ("checkout", "Pokladna")]


# === 3. Zpráva VYSLEDKY.md ===

def write_report(
    summaries: list[dict], comparisons: list[dict],
    config: SimulationConfig, output: Path,
) -> None:
    """Složí zprávu `VYSLEDKY.md` z oddílů v pořadí, v jakém se čtou."""
    by_name = {row["scenario"]: row for row in summaries}

    text = _header_lines(config)
    text += _population_lines(config)
    text += _target_lines(summaries, config)

    base = by_name[f"staggered_c{config.cashiers}"]
    if config.service_network:
        text += _tray_lines(summaries, config, base)
        text += _rail_lines(summaries, config, base)
    text += _baseline_lines(config, base)
    text += _comparison_lines(comparisons, config, by_name)
    text += _wave_effect_lines(comparisons)
    text += _all_variants_lines(summaries, config)
    text += _footer_lines()

    (output / "VYSLEDKY.md").write_text("\n".join(text), encoding="utf-8")


def _header_lines(config: SimulationConfig) -> list[str]:
    """Nadpis, stav dat, popis pokusu a podmíněný závěr."""
    period = config.opening_period
    opened = period.open_minute

    return [
        "# Výsledky simulace menzy", "",
        f"**{config.data_status}.**",
        "Výsledky níže vznikly spuštěním přiloženého modelu. "
        "Nejsou převzaté z ilustrační tabulky zadání.", "",
        *provenance_lines(config),
        f"Každá varianta: {config.replications} opakování; "
        f"seedy {config.seed} až {config.seed + config.replications - 1}.",
        f"Den: {period.label}; otevřeno {clock_time(opened)}–"
        f"{clock_time(period.close_minute)}. Experiment sleduje příchody "
        f"{clock_time(opened + config.arrival_start)}–"
        f"{clock_time(opened + config.horizon)}.",
        "Čekání je součet všech front na tácy, zvolené jídlo, případný salát "
        "a pití a pokladnu, pouze u obsloužených. "
        "Doby obsluhy se do něj nezapočítávají.",
        "Zahrnuje i čekání před otevřením; výdej a platba nesmí začít před časem 0. "
        "Při odmítání před otevřením se do prahu počítají všichni čekající.",
        f"Využití se vztahuje k oknu [0, {config.horizon:g}) min, "
        "čekání a maxima front zahrnují i vyprázdnění.", "",
        "## Podmíněný závěr", "",
        "Doporučení je platné pouze pro zadané předpoklady. "
        "Pro skutečnou menzu je nutné nahradit ilustrační vstupy měřením.",
        "Za konzervativní splnění cíle považujeme horní mez intervalu "
        "průměrného čekání pod limitem.",
        "Bez zadaného přijatelného podílu odmítnutých jde pouze o doporučení "
        "podle čekání.", "",
    ]


def _population_lines(config: SimulationConfig) -> list[str]:
    """Odkud se vzala poptávka (jen když je zadaný populační model)."""
    demand = config.population_demand
    if not demand:
        return []

    studies = sum(demand.full_time_studies.values())
    wave_sizes = ", ".join(f"{n:.2f}" for n in config.wave_means)
    background_rate = config.background_periods[0].rate_per_minute

    return [
        f"Populační podklad: {studies} prezenčních studií "
        f"AF/LDF/PEF, rok {demand.source_year}. Nejde o počet unikátních osob.",
        demand.assumption_note,
        f"Očekávané velikosti vln před výběrem časového okna: {wave_sizes}. "
        f"Průběžné příchody: {background_rate:.3f} osoby/min.",
        "Podklady a přesné rozlišení dat a odhadů: "
        "[Návštěvnost MENDELU](../data/NAVSTEVNOST_MENDELU.md).", "",
    ]


def _target_lines(summaries: list[dict], config: SimulationConfig) -> list[str]:
    """Nejmenší počet pokladen, který splní cílové čekání (pro obě rozložení výuky)."""
    lines = []

    for pattern, label in (("staggered", "Rozložená výuka"),
                           ("simultaneous", "Výuka naráz")):
        subset = sorted(
            (r for r in summaries
             if r["family"] == "cashiers" and r["wave_pattern"] == pattern),
            key=lambda r: r["cashiers"])

        for target in (config.target_wait, config.strict_target_wait):
            # Konzervativně: platí horní mez intervalu a všechna opakování.
            eligible = [r for r in subset if r["mean_wait_n"] == config.replications
                        and r["mean_wait_high"] <= target]
            if not eligible:
                lines.append(f"- {label}, cíl {target:g} min: žádná z testovaných "
                             "kapacit nesplnila konzervativní kritérium.")
                continue

            row = eligible[0]
            lines.append(
                f"- {label}, cíl {target:g} min: nejmenší vyhovující počet "
                f"pokladen je **{row['cashiers']}** z testovaných variant; "
                f"čekání {format_interval(row, 'mean_wait')} min, "
                f"odmítnuto {format_interval(row, 'balk_fraction', 100)} %.")

    return lines


def _tray_lines(
    summaries: list[dict], config: SimulationConfig, base: dict,
) -> list[str]:
    """Tácy a jednotlivá jídla: kde se čeká nejvíc a jak působí počet míst na tácy."""
    largest = max(WAIT_STAGES, key=lambda p: base[f"mean_{p[0]}_wait_mean"])

    lines = [
        "", "### Tácy a jednotlivá jídla", "",
        config.service_network.assumption_note, "",
        f"Největší složka průměrného čekání ve výchozím běhu: **{largest[1]}**. "
        "Procento navštěvujících doplňky je pravděpodobnost, takže nemusí "
        "v každém běhu vyjít přesně 1/2 a 1/3.",
        "Čekání u doplňků se průměruje přes všechny obsloužené "
        "(při vynechání je nula). Součet složek proto odpovídá celkovému čekání.", "",
        "| Varianta | Tácy [min] | Jídlo [min] | Salát [min] | Pití [min] "
        "| Výstup [min] | Pokladna [min] | Celkem [min] | Odmítnuto [%] |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summaries:
        if row["family"] == "tray_capacity":
            cells = [row["scenario"],
                     *[format_interval(row, f"mean_{stage}_wait")
                       for stage, _ in WAIT_STAGES],
                     format_interval(row, "mean_wait"),
                     format_interval(row, "balk_fraction", 100)]
            lines.append(_table_row(cells))

    lines += [
        "", "Při více místech na tácy se nemění celkový práh odmítnutí. "
        "Rozdělení front samo o sobě nesmí násobit počet přijatých lidí před "
        "otevřením. Rychlejší vstup může přesunout čekání ke zvolenému jídlu; "
        "model jeho frontu nezaměňuje s ostatními jídly.", "",
        "![Čekání podle počtu míst na tácy](tacy_a_stanoviste.png)", "",
        "![Využití stanovišť](vyuziti_stanovist.png)", "",
    ]

    return lines


def _rail_lines(
    summaries: list[dict], config: SimulationConfig, base: dict,
) -> list[str]:
    """L-linka s omezenou kapacitou a řazení bez předbíhání."""
    rail_rows = [base, *[r for r in summaries if r["family"] == "rail_capacity"]]

    lines = [
        "### L-linka s omezenou kapacitou a řazení bez předbíhání", "",
        "Po převzetí tácu zůstává osoba v L-liště, dokud neopustí linku za "
        "posledním pultem. Před tácy čeká venku (schody). "
        f"Výchozí kapacita je {config.rail_capacity} osob "
        "(odhad uživatele „20–25“, neměřeno), "
        "u pultů nikdo nepředběhne toho před sebou. Varianta `independent_windows` "
        "ruší jen předbíhací pravidlo a slouží jako srovnání s dřívějším modelem "
        "nezávislých oken.", "",
        "| Varianta | Kapacita linky | Bez předbíhání | Před tácy [min] "
        "| U pultů [min] | Výstup [min] | Pokladna [min] | Celkem [min] "
        "| Odmítnuto [%] |",
        "|---|---:|:---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rail_rows:
        capacity = row["rail_capacity"]
        if capacity in ("", None):
            capacity = "bez limitu"
        counters = ("food", "salad", "drink")
        counters_wait = sum(row[f"mean_{s}_wait_mean"] for s in counters)
        cells = [row["scenario"], str(capacity),
                 "ano" if str(row["pass_through"]) == "True" else "ne",
                 format_interval(row, "mean_tray_wait"), f"{counters_wait:.2f}",
                 format_interval(row, "mean_exit_wait"),
                 format_interval(row, "mean_checkout_wait"),
                 format_interval(row, "mean_wait"),
                 format_interval(row, "balk_fraction", 100)]
        lines.append(_table_row(cells))

    lines += [
        "", "Kapacita linky určuje, kde se čeká (před tácy nebo u pultů); "
        "o celkovém čekání rozhoduje sloupec Celkem. "
        "Sloupec „U pultů“ je součet čekání na jídlo, salát a pití "
        "(bez intervalu).", "",
    ]

    return lines


def _baseline_lines(config: SimulationConfig, base: dict) -> list[str]:
    """Kde vzniká čekání ve výchozí variantě a úvod k citlivosti."""
    line_wait = base["mean_line_wait_mean"]
    checkout_wait = base["mean_checkout_wait_mean"]
    larger_part = "před linkou" if line_wait >= checkout_wait else "před pokladnou"

    return [
        "", f"Ve výchozí variantě (počet pokladen {config.cashiers}, "
        f"{config.line_places} míst u linky) "
        f"připadá na čekání před linkou {line_wait:.2f} min a před pokladnou "
        f"{checkout_wait:.2f} min. "
        f"Větší část čekání vzniká {larger_part}.",
        "Úzké místo posuzujte i změnou kapacity v tabulce; průměrné využití "
        "za celé okno může skrýt krátkou špičku.", "",
        "### Kapacita, samoobsluha a citlivost", "",
        "Změny vůči výchozí variantě, případně vůči stejnému počtu běžných pokladen. "
        "U odmítání se mění složení obsloužené skupiny; pokles průměrného "
        "čekání proto nemusí znamenat lepší službu.", "",
    ]


def _comparison_lines(
    comparisons: list[dict], config: SimulationConfig, by_name: dict,
) -> list[str]:
    """Změna průměrného čekání oproti výchozí variantě (a samoobsluha)."""
    lines = []

    for row in comparisons:
        a, b = row["scenario_a"], row["scenario_b"]
        relevant = a == f"staggered_c{config.cashiers}" or b.startswith("self_")
        is_wait = row["metric"] == "mean_wait"
        if is_wait and relevant and not b.startswith("simultaneous"):
            target = by_name[b]
            lines.append(
                f"- `{b}` oproti `{a}`: změna čekání {row['mean']:+.2f} "
                f"[{row['low']:+.2f}; {row['high']:+.2f}] min; "
                f"odmítnuto {target['balk_fraction_mean']:.2%} příchozích.")

    return lines


def _wave_effect_lines(comparisons: list[dict]) -> list[str]:
    """Párový účinek rozložení výuky oproti výuce naráz."""
    lines = [
        "", "### Párové účinky rozložení výuky", "",
        "Rozdíl = rozložená výuka − výuka naráz. "
        "Záporná hodnota znamená kratší čekání po rozložení.", "",
    ]
    for row in comparisons:
        is_wait = row["metric"] == "mean_wait"
        if is_wait and row["scenario_a"].startswith("simultaneous"):
            lines.append(
                f"- `{row['scenario_a']}` → `{row['scenario_b']}`: "
                f"**{row['mean']:.2f} min** [{row['low']:.2f}; {row['high']:.2f}].")

    return lines


def _all_variants_lines(
    summaries: list[dict], config: SimulationConfig,
) -> list[str]:
    """Tabulka všech variant."""
    lines = [
        "", "## Všechny varianty", "",
        f"Každá buňka obsahuje průměr přes opakování "
        f"[{config.confidence:.0%} interval spolehlivosti]. "
        f"P{config.percentile:g} je průměr percentilů jednotlivých opakování, "
        "nikoli percentil sloučených osob.",
        "Interval vyjadřuje simulační nejistotu při pevných parametrech, nikoli "
        "nejistotu odhadu parametrů z měření. "
        "Studentovy intervaly nejsou ořezané na fyzikální meze. "
        "Prázdná metrika znamená, že nebyla definována.", "",
        f"| Varianta | Čekání [min] | P{config.percentile:g} [min] "
        "| Max. fronta tácy | Max. fronta pokladny | Využití jídel [%] "
        "| Využití pokladen [%] | Odmítnutí [osoby] |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summaries:
        cells = [row["scenario"],
                 format_interval(row, "mean_wait"),
                 format_interval(row, "p95_wait"),
                 format_interval(row, "max_line_queue"),
                 format_interval(row, "max_checkout_queue"),
                 format_interval(row, "line_utilization", 100),
                 format_interval(row, "checkout_utilization", 100),
                 format_interval(row, "balked")]
        lines.append(_table_row(cells))

    return lines


def _footer_lines() -> list[str]:
    """Odkazy na grafy a seznam omezení modelu (stálý text)."""
    return [
        "", "## Grafy", "", "![Čekání a odmítání](cekani_podle_pokladen.png)", "",
        "![Vlny proti souběhu](vlny_vs_naraz.png)", "",
        "![Využití zdrojů](vyuziti_zdroju.png)", "",
        "## Podklady a omezení", "",
        "- Podrobná data: `souhrn.csv`, `opakovani.csv`, `parova_porovnani.csv` "
        "a `scenare.json`.",
        "- `priklad_stravnici.csv` obsahuje auditní stopu prvního opakování "
        "výchozí varianty.",
        "- Rozdíl čekání při odmítání porovnává různé skupiny obsloužených. "
        "Pro čistý vliv rozvrhu slouží scénáře `no_balk`.",
        "- Linka je jeden proud: u pultů nikdo nepředběhne toho před sebou "
        "(`pass_through`) a v L-liště je nejvýše `rail_capacity` osob s tácem; "
        "místo se uvolní, až osoba opustí linku; fronta k pokladnám je samostatná. "
        "Obě pravidla jsou odhady, ne měření. Model nepočítá doplňování táců "
        "ani možnost obejít stojícího. Volba jídla se po příchodu nemění.",
        "- `line_places` je celková současná kapacita u pěti jídel, rozdělená "
        "rovnoměrně mezi okna. Varianty 10 a 15 míst jsou hypotetické rozšíření "
        "každého jídla na 2 či 3 osoby současně.",
        "- `max_line_queue` je ve variantě se stanovišti součet front na tácy; "
        "`mean_line_wait` zahrnuje všechny fronty před pokladnou. Čekání před "
        "tácy zahrnuje i čekání na místo v L-liště. `exit` je čekání hotového "
        "strávníka, dokud ho předchozí osoba nepustí z linky. Podrobné veličiny "
        "jsou v CSV pod názvy `tray`, `food`, `salad`, `drink`, `exit`.",
        "- Samoobslužnou pokladnu může použít každý; poruchy, asistence "
        "a výpadky se nemodelují.",
        "- Systém je prázdný na začátku příchodového okna, při otevření už může "
        "být fronta. Hlavní experiment se nezahřívá.",
        "- Náhodné počty skupin se testují scénářem `random_waves`; hlavní "
        "porovnání podmiňuje účast všech plánovaných skupin.",
        "- Citlivostní scénáře mění vždy jeden faktor; nejde o úplný faktorový "
        "experiment ani záruku pro souběh nepříznivých změn.", "",
    ]
