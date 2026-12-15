"""Experimentální plán, běh opakování, agregace a párová porovnání.

Každá funkce `_...` v sekci 1 vrátí jednu rodinu variant menzy (počty pokladen,
kapacity linky, poptávka a podobně). Každá varianta se simuluje v několika
opakováních (dnech) a výsledky se shrnou do intervalů spolehlivosti.

Nový scénář: záznam `custom_scenarios` v konfiguraci (bez kódu), nebo nová funkce
přidaná do `FAMILIES`; párové porovnání určuje pole `Scenario.compare`.

Jak číst tento soubor (od shora dolů):
  1. Rodiny scénářů      jedna funkce = jedna rodina, `build_scenarios`
  2. Agregace            souhrn opakování a párové rozdíly B - A
  3. Běh experimentu     `run_experiments`: všechny scénáře × všechna opakování
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from typing import Callable

from .config import Scenario, SimulationConfig, apply_overrides
from .inputs import generate_inputs
from .metrics import (
    PAIRED_METRICS, confidence_interval, summarize_run, summary_columns,
)
from .model import CanteenModel, CustomerRecord


# === 1. Rodiny scénářů ===

def _baseline(config: SimulationConfig) -> str:
    """Jméno základní varianty, se kterou se srovnává většina ostatních."""
    return f"staggered_c{config.cashiers}"


def _versus_baseline(
    config: SimulationConfig, base: Scenario, name: str, family: str, **changes,
) -> Scenario:
    """Scénář `name`, který se párově porovnává se základní variantou."""
    return replace(base, name=name, family=family,
                   compare=(_baseline(config), name), **changes)


def _cashiers_and_waves(config, base):
    """Počty pokladen při rozložené výuce i při výuce končící naráz."""
    scenarios: list[Scenario] = []

    # Řetěz porovnání: c(k) se srovnává s nejbližší nižší variantou.
    ordered = sorted(config.cashier_options)
    nearest_lower = dict(zip(ordered[1:], ordered))

    for pattern in ("staggered", "simultaneous"):
        for cashiers in config.cashier_options:
            name = f"{pattern}_c{cashiers}"
            if pattern == "simultaneous":
                compare = (name, f"staggered_c{cashiers}")
            elif cashiers in nearest_lower:
                compare = (f"staggered_c{nearest_lower[cashiers]}", name)
            else:
                compare = None
            scenarios.append(replace(
                base, name=name, family="cashiers", wave_pattern=pattern,
                cashiers=cashiers, compare=compare))

        for cashiers in config.illustration_cashiers:
            name = f"{pattern}_no_balk_c{cashiers}"
            compare = None
            if pattern == "simultaneous":
                compare = (name, f"staggered_no_balk_c{cashiers}")
            scenarios.append(replace(
                base, name=name, family="waves_no_balk", wave_pattern=pattern,
                cashiers=cashiers, balk_limit=None, compare=compare))

    return scenarios


def _line_capacity(config, base):
    """Kolik míst u pultů (`line_places`)."""
    return [
        _versus_baseline(config, base, f"line_{places}", "line_capacity",
                         line_places=places)
        for places in config.line_options
    ]


def _self_checkout(config, base):
    """Samoobslužné pokladny navíc k obsluhovaným."""
    scenarios = []
    for cashiers in config.illustration_cashiers:
        for count in config.self_checkout_options:
            name = f"self_c{cashiers}_s{count}"
            scenarios.append(replace(
                base, name=name, family="self_checkout", cashiers=cashiers,
                self_checkouts=count, compare=(f"staggered_c{cashiers}", name)))

    return scenarios


def _payment_time(config, base):
    """Pomalejší platba (násobek doby platby) při různých počtech pokladen."""
    scenarios = []
    for factor in config.payment_multipliers:
        for cashiers in config.cashier_options:
            name = f"payment_x{factor:g}_c{cashiers}"
            scenarios.append(replace(
                base, name=name, family="payment_time", cashiers=cashiers,
                payment_factor=factor, compare=(f"staggered_c{cashiers}", name)))

    return scenarios


def _demand_and_line_time(config, base):
    """Víc či méně lidí a rychlejší či pomalejší výdej u pultů."""
    scenarios = [
        _versus_baseline(config, base, f"demand_x{factor:g}", "demand",
                         demand_factor=factor)
        for factor in config.demand_multipliers
    ]
    scenarios += [
        _versus_baseline(config, base, f"line_time_x{factor:g}", "line_time",
                         line_factor=factor)
        for factor in config.line_time_multipliers
    ]

    return scenarios


def _balking(config, base):
    """Odmítání při různém prahu a náhodně vynechávané vlny."""
    scenarios = [
        _versus_baseline(config, base, f"balk_{limit}", "balking", balk_limit=limit)
        for limit in config.balk_options
    ]
    scenarios.append(_versus_baseline(
        config, base, "random_waves", "random_waves", random_waves=True))

    return scenarios


def _rail_capacity(config, base):
    """Kapacita L-lišty a varianta, kde se u pultů smí předbíhat."""
    if not config.service_network:
        return []

    scenarios = []
    for rail in config.rail_options:
        name = f"rail_{rail if rail is not None else 'none'}"
        scenarios.append(_versus_baseline(
            config, base, name, "rail_capacity", rail_capacity=rail))

    scenarios.append(_versus_baseline(
        config, base, "independent_windows", "rail_capacity", pass_through=False))

    return scenarios


def _tray_capacity(config, base):
    """Počet míst na odběr táců při různých počtech pokladen, s odmítáním i bez."""
    if not config.service_network:
        return []

    scenarios = []
    for trays in config.service_network.tray_options:
        for cashiers in config.illustration_cashiers:
            for with_balk in (True, False):
                suffix = "" if with_balk else "_no_balk"
                name = f"trays_{trays}_c{cashiers}{suffix}"

                # Základ srovnání je výchozí počet míst na tácy se stejným nastavením.
                compare = None
                if trays != config.tray_stations:
                    default_name = f"trays_{config.tray_stations}_c{cashiers}{suffix}"
                    compare = (default_name, name)

                scenarios.append(replace(
                    base, name=name, family="tray_capacity", tray_stations=trays,
                    cashiers=cashiers, compare=compare,
                    balk_limit=config.balk_limit if with_balk else None))

    return scenarios


def _custom_scenarios(config, base):
    """Scénáře zadané daty v konfiguraci (`custom_scenarios`)."""
    scenarios = []
    for spec in config.custom_scenarios:
        compare = (spec.compare_to, spec.name) if spec.compare_to else None
        scenarios.append(replace(
            base, name=spec.name, family=spec.family, compare=compare,
            config_overrides=spec.config_overrides, **spec.changes))

    return scenarios


# Pořadí rodin = pořadí scénářů ve výstupech.
FAMILIES = (
    _cashiers_and_waves, _line_capacity, _self_checkout, _payment_time,
    _demand_and_line_time, _balking, _rail_capacity, _tray_capacity,
    _custom_scenarios,
)


def build_scenarios(config: SimulationConfig) -> list[Scenario]:
    """Všechny scénáře experimentu (v pořadí rodin) a kontrola jejich jmen."""
    base = Scenario(
        "", "", config.cashiers, config.line_places, config.balk_limit,
        tray_stations=config.tray_stations, rail_capacity=config.rail_capacity,
        pass_through=config.pass_through)
    scenarios = [scenario for family in FAMILIES for scenario in family(config, base)]

    names = {scenario.name for scenario in scenarios}
    if len(names) != len(scenarios):
        raise ValueError("Experimentální volby obsahují duplicity.")

    for scenario in scenarios:
        if scenario.compare and not set(scenario.compare) <= names:
            raise ValueError(
                f"Scénář {scenario.name}: porovnání odkazuje na neexistující scénář "
                f"{scenario.compare}.")

    return scenarios


# === 2. Agregace a párová porovnání ===

# Sloupce popisující scénář; převezmou se z prvního řádku scénáře beze změny.
_SCENARIO_COLUMNS = (
    "scenario", "family", "wave_pattern", "cashiers", "line_places",
    "self_checkouts", "tray_stations", "rail_capacity", "pass_through",
)


def aggregate(rows: list[dict], config: SimulationConfig) -> list[dict]:
    """Za každý scénář průměr a interval spolehlivosti každé metriky přes opakování."""
    summaries = []

    for scenario in dict.fromkeys(row["scenario"] for row in rows):
        selected = [row for row in rows if row["scenario"] == scenario]
        summary = {key: selected[0][key] for key in _SCENARIO_COLUMNS}

        for metric in summary_columns(selected[0]):
            interval = confidence_interval(
                [row[metric] for row in selected], config.confidence)
            for statistic, value in interval.items():
                summary[f"{metric}_{statistic}"] = value

        summaries.append(summary)

    return summaries


def paired_comparisons(
    rows: list[dict], scenarios: list[Scenario], config: SimulationConfig,
) -> list[dict]:
    """Rozdíly B - A se stejným seedem; záporné čekání znamená zlepšení."""
    lookup = {(row["scenario"], row["replication"]): row for row in rows}
    output = []

    for a, b in (scenario.compare for scenario in scenarios if scenario.compare):
        for metric in PAIRED_METRICS:
            diffs = [lookup[(b, i)][metric] - lookup[(a, i)][metric]
                     for i in range(config.replications)]
            output.append({"scenario_a": a, "scenario_b": b, "metric": metric,
                           **confidence_interval(diffs, config.confidence)})

    return output


# === 3. Běh experimentu ===

@dataclass(frozen=True)
class ExperimentResults:
    """Výsledky celého experimentu jako obyčejná data; zápis souborů řeší `outputs`."""
    scenarios: list[Scenario]
    rows: list[dict]               # jeden řádek = jeden scénář v jednom opakování
    summaries: list[dict]          # jeden řádek = jeden scénář (průměry, intervaly)
    comparisons: list[dict]        # párové rozdíly B - A
    example_records: list[dict]    # deník strávníků jednoho ukázkového dne
    example_fields: list[str]      # názvy sloupců tohoto deníku


def _print_progress(text: str) -> None:
    print(text, flush=True)


def _result_row(
    scenario: Scenario, replication: int, seed: int, active_waves: int,
    records: list[CustomerRecord], local: SimulationConfig,
) -> dict:
    """Jeden řádek tabulky: popis scénáře, číslo opakování a všechny metriky dne."""
    rail = "" if scenario.rail_capacity is None else scenario.rail_capacity

    return {
        "scenario": scenario.name, "family": scenario.family,
        "wave_pattern": scenario.wave_pattern, "cashiers": scenario.cashiers,
        "line_places": scenario.line_places,
        "self_checkouts": scenario.self_checkouts,
        "tray_stations": scenario.tray_stations, "rail_capacity": rail,
        "pass_through": scenario.pass_through, "replication": replication,
        "seed": seed, "active_waves": active_waves,
        **summarize_run(records, local, scenario),
    }


def run_experiments(
    config: SimulationConfig,
    progress: Callable[[str], None] = _print_progress,
) -> ExperimentResults:
    """Odsimuluje všechny scénáře × opakování a spočítá souhrny i párová porovnání."""
    scenarios = build_scenarios(config)
    rows: list[dict] = []
    example_records: list[dict] = []

    for scenario in scenarios:
        # Bez přepisů je to tatáž konfigurace.
        local = apply_overrides(config, scenario.config_overrides)

        for replication in range(config.replications):
            seed = config.seed + replication
            entries, active_waves = generate_inputs(local, scenario, seed)
            model = CanteenModel(scenario, local.arrival_start, local.service_network)
            records = model.run(entries, local.horizon)

            rows.append(_result_row(
                scenario, replication, seed, active_waves, records, local))

            # Jako ukázkový den se uloží první opakování základní varianty.
            if replication == 0 and scenario.name == _baseline(config):
                example_records = [asdict(record) for record in records]

        progress(f"Dokončeno: {scenario.name} ({config.replications} opakování)")

    return ExperimentResults(
        scenarios, rows, aggregate(rows, config),
        paired_comparisons(rows, scenarios, config),
        example_records, list(CustomerRecord.__dataclass_fields__))
