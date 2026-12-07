"""Experimentální plán (registr stavitelů scénářů), běh opakování, agregace a párová porovnání.

Nový scénář: buď záznam `custom_scenarios` v konfiguraci (bez kódu), nebo jedna funkce
s dekorátorem `@scenario_builder` níže; porovnání se pak určí polem `Scenario.compare`.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from typing import Callable

from .config import Scenario, SimulationConfig, apply_overrides
from .inputs import generate_inputs
from .metrics import aggregated_extra_names, aggregated_names, confidence_interval, paired_names, summarize_run
from .model import CanteenModel, CustomerRecord

# --- 1. Registr stavitelů scénářů --------------------------------------------------

Builder = Callable[[SimulationConfig, Scenario], list[Scenario]]
SCENARIO_BUILDERS: list[Builder] = []   # pořadí registrace = pořadí scénářů ve výstupech


def scenario_builder(function: Builder) -> Builder:
    """Zaregistruje funkci `(config, základní_scénář) -> [Scenario]`; pořadí určuje řazení řádků v CSV."""
    SCENARIO_BUILDERS.append(function)
    return function


def _baseline(config: SimulationConfig) -> str:
    return f"staggered_c{config.cashiers}"


@scenario_builder
def _cashiers_and_waves(config, base):
    out: list[Scenario] = []
    ordered = sorted(config.cashier_options)
    previous = dict(zip(ordered[1:], ordered))   # řetěz porovnání: c(k) proti nejbližší nižší variantě
    for pattern in ("staggered", "simultaneous"):
        for cashiers in config.cashier_options:
            name = f"{pattern}_c{cashiers}"
            if pattern == "simultaneous":
                compare = (name, f"staggered_c{cashiers}")
            else:
                compare = (f"staggered_c{previous[cashiers]}", name) if cashiers in previous else None
            out.append(replace(base, name=name, family="cashiers", wave_pattern=pattern,
                               cashiers=cashiers, compare=compare))
        for cashiers in config.illustration_cashiers:
            name = f"{pattern}_no_balk_c{cashiers}"
            compare = (name, f"staggered_no_balk_c{cashiers}") if pattern == "simultaneous" else None
            out.append(replace(base, name=name, family="waves_no_balk", wave_pattern=pattern,
                               cashiers=cashiers, balk_limit=None, compare=compare))
    return out


@scenario_builder
def _line_capacity(config, base):
    return [replace(base, name=f"line_{places}", family="line_capacity", line_places=places,
                    compare=(_baseline(config), f"line_{places}")) for places in config.line_options]


@scenario_builder
def _self_checkout(config, base):
    return [replace(base, name=f"self_c{cashiers}_s{count}", family="self_checkout", cashiers=cashiers,
                    self_checkouts=count, compare=(f"staggered_c{cashiers}", f"self_c{cashiers}_s{count}"))
            for cashiers in config.illustration_cashiers for count in config.self_checkout_options]


@scenario_builder
def _payment_time(config, base):
    return [replace(base, name=f"payment_x{factor:g}_c{cashiers}", family="payment_time", cashiers=cashiers,
                    payment_factor=factor, compare=(f"staggered_c{cashiers}", f"payment_x{factor:g}_c{cashiers}"))
            for factor in config.payment_multipliers for cashiers in config.cashier_options]


@scenario_builder
def _demand_and_line_time(config, base):
    out = [replace(base, name=f"demand_x{factor:g}", family="demand", demand_factor=factor,
                   compare=(_baseline(config), f"demand_x{factor:g}")) for factor in config.demand_multipliers]
    out += [replace(base, name=f"line_time_x{factor:g}", family="line_time", line_factor=factor,
                    compare=(_baseline(config), f"line_time_x{factor:g}")) for factor in config.line_time_multipliers]
    return out


@scenario_builder
def _balking(config, base):
    out = [replace(base, name=f"balk_{limit}", family="balking", balk_limit=limit,
                   compare=(_baseline(config), f"balk_{limit}")) for limit in config.balk_options]
    out.append(replace(base, name="random_waves", family="random_waves", random_waves=True,
                       compare=(_baseline(config), "random_waves")))
    return out


@scenario_builder
def _rail_capacity(config, base):
    if not config.service_network:
        return []
    out = []
    for rail in config.rail_options:
        name = f"rail_{rail if rail is not None else 'none'}"
        out.append(replace(base, name=name, family="rail_capacity", rail_capacity=rail,
                           compare=(_baseline(config), name)))
    out.append(replace(base, name="independent_windows", family="rail_capacity", pass_through=False,
                       compare=(_baseline(config), "independent_windows")))
    return out


@scenario_builder
def _tray_capacity(config, base):
    if not config.service_network:
        return []
    out = []
    for trays in config.service_network.tray_options:
        for cashiers in config.illustration_cashiers:
            for balk in (True, False):
                suffix = "" if balk else "_no_balk"
                name = f"trays_{trays}_c{cashiers}{suffix}"
                compare = (f"trays_{config.tray_stations}_c{cashiers}{suffix}", name) if trays != config.tray_stations else None
                out.append(replace(base, name=name, family="tray_capacity", tray_stations=trays, cashiers=cashiers,
                                   balk_limit=config.balk_limit if balk else None, compare=compare))
    return out


@scenario_builder
def _custom_scenarios(config, base):
    """Scénáře zadané daty v konfiguraci (`custom_scenarios`)."""
    out = []
    for spec in config.custom_scenarios:
        compare = (spec.compare_to, spec.name) if spec.compare_to else None
        out.append(replace(base, name=spec.name, family=spec.family, compare=compare,
                           config_overrides=spec.config_overrides, **spec.changes))
    return out


def build_scenarios(config: SimulationConfig) -> list[Scenario]:
    base = Scenario("", "", config.cashiers, config.line_places, config.balk_limit,
                    tray_stations=config.tray_stations, rail_capacity=config.rail_capacity,
                    pass_through=config.pass_through)
    scenarios = [scenario for builder in SCENARIO_BUILDERS for scenario in builder(config, base)]
    names = {scenario.name for scenario in scenarios}
    if len(names) != len(scenarios):
        raise ValueError("Experimentální volby obsahují duplicity.")
    for scenario in scenarios:
        if scenario.compare and not set(scenario.compare) <= names:
            raise ValueError(f"Scénář {scenario.name}: porovnání odkazuje na neexistující scénář {scenario.compare}.")
    return scenarios


# --- 2. Agregace a párová porovnání -----------------------------------------------------

def aggregate(rows: list[dict], config: SimulationConfig) -> list[dict]:
    summaries = []
    for scenario in dict.fromkeys(row["scenario"] for row in rows):
        selected = [row for row in rows if row["scenario"] == scenario]
        summary = {key: selected[0][key] for key in ("scenario", "family", "wave_pattern", "cashiers", "line_places", "self_checkouts", "tray_stations", "rail_capacity", "pass_through")}
        for metric in (*aggregated_names(), "active_waves", *aggregated_extra_names(selected[0])):
            for statistic, value in confidence_interval((r[metric] for r in selected), config.confidence).items():
                summary[f"{metric}_{statistic}"] = value
        summaries.append(summary)
    return summaries


def paired_comparisons(rows: list[dict], scenarios: list[Scenario], config: SimulationConfig) -> list[dict]:
    """Rozdíly B - A se stejným seedem; záporné čekání znamená zlepšení."""
    lookup = {(r["scenario"], r["replication"]): r for r in rows}
    output = []
    for a, b in (scenario.compare for scenario in scenarios if scenario.compare):
        for metric in paired_names():
            diffs = [lookup[(b, i)][metric] - lookup[(a, i)][metric] for i in range(config.replications)]
            output.append({"scenario_a": a, "scenario_b": b, "metric": metric,
                           **confidence_interval(diffs, config.confidence)})
    return output


# --- 3. Běh experimentu --------------------------------------------------------------

@dataclass(frozen=True)
class ExperimentResults:
    """Výsledky celého experimentu jako obyčejná data; zápis souborů řeší `outputs`."""
    scenarios: list[Scenario]
    rows: list[dict]
    summaries: list[dict]
    comparisons: list[dict]
    example_records: list[dict]
    example_fields: list[str]


def run_experiments(config: SimulationConfig, progress: Callable[[str], None] = lambda text: print(text, flush=True)) -> ExperimentResults:
    scenarios = build_scenarios(config)
    rows: list[dict] = []
    example_records: list[dict] = []
    for scenario in scenarios:
        local = apply_overrides(config, scenario.config_overrides)   # bez přepisů je to tatáž konfigurace
        for replication in range(config.replications):
            seed = config.seed + replication
            entries, active_waves = generate_inputs(local, scenario, seed)
            records = CanteenModel(scenario, local.arrival_start, local.service_network).run(entries, local.horizon)
            row = {"scenario": scenario.name, "family": scenario.family, "wave_pattern": scenario.wave_pattern,
                   "cashiers": scenario.cashiers, "line_places": scenario.line_places,
                   "self_checkouts": scenario.self_checkouts, "tray_stations": scenario.tray_stations,
                   "rail_capacity": "" if scenario.rail_capacity is None else scenario.rail_capacity,
                   "pass_through": scenario.pass_through, "replication": replication,
                   "seed": seed, "active_waves": active_waves,
                   **summarize_run(records, local, scenario)}
            rows.append(row)
            if replication == 0 and scenario.name == _baseline(config):
                example_records = [asdict(record) for record in records]
        progress(f"Dokončeno: {scenario.name} ({config.replications} opakování)")
    summaries = aggregate(rows, config)
    comparisons = paired_comparisons(rows, scenarios, config)
    return ExperimentResults(scenarios, rows, summaries, comparisons, example_records,
                             list(CustomerRecord.__dataclass_fields__))
