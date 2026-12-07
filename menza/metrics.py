"""Metriky jednoho běhu (registr) a intervaly spolehlivosti nad opakováními.

Nová metrika = jedna funkce s dekorátorem `@metric(...)` v sekci 2; zařadí se do řádku
`opakovani.csv`, do agregace (`aggregate=True`) i do párových porovnání (`paired=True`).
Pořadí sloupců v CSV určuje pořadí registrace; starší pořadí je pro bitovou shodu výstupů
pevně dané v `SUMMARY_ORDER` a `PAIRED_ORDER`, nové metriky se připojují na konec.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import cached_property
from typing import Callable, Iterable

import numpy as np
from scipy.stats import t

from .config import Scenario, SimulationConfig
from .model import CustomerRecord


# --- 1. Pomocné výpočty z intervalů --------------------------------------------

def occupied_time(intervals: Iterable[tuple[float, float]], start: float, end: float) -> float:
    return math.fsum(max(0.0, min(b, end) - max(a, start)) for a, b in intervals)


def maximum_queue(intervals: Iterable[tuple[float, float]]) -> int:
    """Počet pozitivně čekajících osob. Stejný čas sloučíme před měřením maxima."""
    changes: dict[float, int] = {}
    for start, end in intervals:
        if end > start:
            changes[start] = changes.get(start, 0) + 1
            changes[end] = changes.get(end, 0) - 1
    current = maximum = 0
    for at in sorted(changes):
        current += changes[at]
        maximum = max(maximum, current)
    assert current == 0
    return maximum


@dataclass
class RunView:
    """Co vidí funkce metriky: záznamy jednoho běhu a okno pozorování."""
    records: list[CustomerRecord]
    config: SimulationConfig
    scenario: Scenario
    cohort_start: float      # příchozí od tohoto času se počítají do čekání
    start: float             # začátek okna pro využití (nejméně 0)
    end: float
    duration: float

    @cached_property
    def served(self) -> list[CustomerRecord]:
        return [r for r in self.records if r.status == "served"]

    @cached_property
    def cohort(self) -> list[CustomerRecord]:
        return [r for r in self.served if r.arrival >= self.cohort_start]

    @cached_property
    def arrivals(self) -> list[CustomerRecord]:
        return [r for r in self.records if r.arrival >= self.cohort_start]

    @cached_property
    def network_records(self) -> list[CustomerRecord]:
        return [r for r in self.served if r.food_start is not None]

    @cached_property
    def stage_intervals(self) -> dict[str, tuple[list, list]]:
        """Pro každý stupeň (čekání, obsluha) jako seznamy intervalů."""
        n = self.network_records
        return {
            "tray": ([(r.arrival, r.line_start) for r in n], [(r.line_start, r.tray_end) for r in n]),
            "food": ([(r.tray_end, r.food_start) for r in n], [(r.food_start, r.food_end) for r in n]),
            "salad": ([(r.food_end, r.salad_start) for r in n if r.salad_start is not None],
                      [(r.salad_start, r.salad_end) for r in n if r.salad_start is not None]),
            "drink": ([(r.salad_end if r.salad_end is not None else r.food_end, r.drink_start)
                       for r in n if r.drink_start is not None],
                      [(r.drink_start, r.drink_end) for r in n if r.drink_start is not None]),
        }

    @cached_property
    def capacities(self) -> dict[str, int]:
        network = self.config.service_network
        return {"tray": self.scenario.tray_stations, "food": self.scenario.line_places,
                "salad": network.salad_places if network else 1, "drink": network.drink_places if network else 1}

    def mean_of(self, attribute: str) -> float:
        return float(np.mean([getattr(r, attribute) for r in self.cohort])) if self.cohort else math.nan


# --- 2. Registr metrik -----------------------------------------------------------

@dataclass(frozen=True)
class MetricSpec:
    name: str
    function: Callable[[RunView], float]
    unit: str            # "min", "osob", "podíl"
    label: str           # česky, pro popisky
    aggregate: bool      # souhrn přes opakování (souhrn.csv, intervaly spolehlivosti)
    paired: bool         # párová porovnání scénářů se stejným seedem


@dataclass(frozen=True)
class MetricGroup:
    """Metriky s dynamickými názvy (podle počtu jídel, pokladen); funkce vrací `dict`."""
    function: Callable[[RunView], dict[str, float]]
    owns: Callable[[str], bool]   # patří klíč výstupu této skupině?
    aggregate: bool


METRICS: dict[str, MetricSpec] = {}
GROUPS: list[MetricGroup] = []
ENTRIES: list[MetricSpec | MetricGroup] = []   # pořadí registrace = pořadí sloupců


def metric(name: str, *, unit: str, label: str, aggregate: bool = True, paired: bool = False):
    def register(function):
        if name in METRICS:
            raise ValueError(f"Metrika {name} je zaregistrovaná dvakrát.")
        METRICS[name] = MetricSpec(name, function, unit, label, aggregate, paired)
        ENTRIES.append(METRICS[name])
        return function
    return register


def metric_group(*, owns: Callable[[str], bool], aggregate: bool = False):
    def register(function):
        GROUPS.append(MetricGroup(function, owns, aggregate))
        ENTRIES.append(GROUPS[-1])
        return function
    return register


# Pořadí sloupců původního výstupu (bitová shoda s dřívějšími CSV). Nové metriky se připojí za ně.
SUMMARY_ORDER = ("arrivals", "served", "balked", "balk_fraction", "mean_wait", "p95_wait",
                 "mean_line_wait", "mean_checkout_wait", "max_line_queue", "max_checkout_queue",
                 "line_utilization", "regular_utilization", "self_utilization", "checkout_utilization",
                 "drain_time", "in_system_at_close",
                 "mean_tray_wait", "mean_food_wait", "mean_salad_wait", "mean_drink_wait", "mean_exit_wait",
                 "max_tray_queue", "max_food_queue", "max_salad_queue", "max_drink_queue",
                 "tray_utilization", "food_utilization", "salad_utilization", "drink_utilization")
PAIRED_ORDER = ("mean_wait", "balked", "served", "mean_line_wait", "mean_checkout_wait",
                "mean_tray_wait", "mean_food_wait", "mean_salad_wait", "mean_drink_wait", "mean_exit_wait")


def _in_legacy_order(legacy: tuple[str, ...], selected: list[str]) -> list[str]:
    return [n for n in legacy if n in selected] + [n for n in selected if n not in legacy]


def aggregated_names() -> list[str]:
    """Metriky pro souhrn.csv: nejdřív pevné pořadí, pak nově zaregistrované."""
    return _in_legacy_order(SUMMARY_ORDER, [n for n, s in METRICS.items() if s.aggregate])


def aggregated_extra_names(row: dict) -> list[str]:
    """Dynamické klíče (např. jednotlivá jídla) ze skupin s `aggregate=True`, v pořadí řádku."""
    return [key for key in row if any(g.aggregate and g.owns(key) for g in GROUPS)]


def paired_names() -> list[str]:
    return _in_legacy_order(PAIRED_ORDER, [n for n, s in METRICS.items() if s.paired])


# --- 3. Definice metrik (pořadí = pořadí sloupců v opakovani.csv) -----------------

@metric("arrivals", unit="osob", label="Příchozí")
def _arrivals(v): return len(v.arrivals)


@metric("served", unit="osob", label="Obsloužení", paired=True)
def _served(v): return len(v.cohort)


@metric("balked", unit="osob", label="Odmítnutí", paired=True)
def _balked(v): return sum(r.status == "balked" for r in v.arrivals)


@metric("balk_fraction", unit="podíl", label="Podíl odmítnutých")
def _balk_fraction(v):
    arrivals = len(v.arrivals)
    return sum(r.status == "balked" for r in v.arrivals) / arrivals if arrivals else math.nan


@metric("mean_line_wait", unit="min", label="Čekání v lince", paired=True)
def _mean_line_wait(v): return v.mean_of("line_wait")


@metric("mean_checkout_wait", unit="min", label="Čekání na pokladnu", paired=True)
def _mean_checkout_wait(v): return v.mean_of("checkout_wait")


@metric("mean_wait", unit="min", label="Průměrné čekání", paired=True)
def _mean_wait(v): return v.mean_of("total_wait")


@metric("p95_wait", unit="min", label="Percentil čekání")
def _p95_wait(v):
    return (float(np.percentile([r.total_wait for r in v.cohort], v.config.percentile))
            if v.cohort else math.nan)


@metric("max_line_queue", unit="osob", label="Nejdelší fronta u linky")
def _max_line_queue(v): return maximum_queue((r.arrival, r.line_start) for r in v.served)


@metric("max_checkout_queue", unit="osob", label="Nejdelší fronta u pokladen")
def _max_checkout_queue(v): return maximum_queue((r.line_end, r.checkout_start) for r in v.served)


@metric("line_utilization", unit="podíl", label="Využití linky")
def _line_utilization(v):
    busy = occupied_time(((r.food_start, r.food_end) if r.food_start is not None else
                          (r.line_start, r.line_end) for r in v.served), v.start, v.end)
    return busy / (v.scenario.line_places * v.duration)


@metric("drain_time", unit="min", label="Vyprázdnění po zavření")
def _drain_time(v): return max(0.0, max((r.departure for r in v.served), default=v.end) - v.end)


@metric("in_system_at_close", unit="osob", label="V systému při zavření")
def _in_system_at_close(v): return sum(r.arrival < v.end and r.departure > v.end for r in v.served)


for _stage, _label in (("tray", "u táců"), ("food", "u jídla"), ("salad", "u salátu"),
                       ("drink", "u pití"), ("exit", "na výstup z linky")):
    metric(f"mean_{_stage}_wait", unit="min", label=f"Čekání {_label}", paired=True)(
        lambda v, _s=_stage: v.mean_of(f"{_s}_wait"))


# Pro každý stupeň: nejdelší fronta a využití (pořadí tray, food, salad, drink).
for _stage, _label in (("tray", "táců"), ("food", "jídla"), ("salad", "salátu"), ("drink", "pití")):
    metric(f"max_{_stage}_queue", unit="osob", label=f"Nejdelší fronta {_label}")(
        lambda v, _s=_stage: maximum_queue(v.stage_intervals[_s][0]))
    metric(f"{_stage}_utilization", unit="podíl", label=f"Využití {_label}")(
        lambda v, _s=_stage: occupied_time(v.stage_intervals[_s][1], v.start, v.end)
        / (v.capacities[_s] * v.duration))


@metric_group(owns=lambda key: (key.startswith("food_") and key[5:6].isdigit())
              or key in {"salad_visits", "drink_visits"}, aggregate=True)
def _per_food(v):
    network = v.config.service_network
    out: dict[str, float] = {}
    if network:
        for index in range(len(network.food_names)):
            members = [r for r in v.network_records if r.food_index == index]
            out[f"food_{index + 1}_max_queue"] = maximum_queue((r.tray_end, r.food_start) for r in members)
            out[f"food_{index + 1}_utilization"] = occupied_time(
                ((r.food_start, r.food_end) for r in members), v.start, v.end
            ) / (v.duration * v.scenario.line_places / len(network.food_names))
        out["salad_visits"] = sum(r.salad_start is not None for r in v.cohort)
        out["drink_visits"] = sum(r.drink_start is not None for r in v.cohort)
    return out


def _kind_utilization(v: RunView, kind: str, count: int) -> float:
    busy = occupied_time(((r.checkout_start, r.departure) for r in v.served if r.checkout_kind == kind),
                         v.start, v.end)
    return busy / (count * v.duration) if count else math.nan


@metric("regular_utilization", unit="podíl", label="Využití běžných pokladen")
def _regular_utilization(v): return _kind_utilization(v, "regular", v.scenario.cashiers)


@metric("self_utilization", unit="podíl", label="Využití samoobsluhy")
def _self_utilization(v): return _kind_utilization(v, "self", v.scenario.self_checkouts)


@metric("checkout_utilization", unit="podíl", label="Využití pokladen")
def _checkout_utilization(v):
    busy = occupied_time(((r.checkout_start, r.departure) for r in v.served), v.start, v.end)
    return busy / ((v.scenario.cashiers + v.scenario.self_checkouts) * v.duration)


@metric_group(owns=lambda key: key.startswith("util_"))
def _per_checkout(v):
    ids = [f"cashier_{i + 1}" for i in range(v.scenario.cashiers)]
    ids += [f"self_{i + 1}" for i in range(v.scenario.self_checkouts)]
    return {f"util_{checkout_id}": occupied_time(
        ((r.checkout_start, r.departure) for r in v.served if r.checkout_id == checkout_id),
        v.start, v.end) / v.duration for checkout_id in ids}


# --- 4. Souhrn jednoho běhu a intervaly spolehlivosti ----------------------------

def summarize_run(records: list[CustomerRecord], config: SimulationConfig, scenario: Scenario,
                  observation_start: float | None = None) -> dict[str, float]:
    # Čekání zahrnuje předotevírací frontu, využití má jmenovatel pouze v době
    # dostupné obsluhy. Explicitní observation_start slouží také warm-up M/M/c.
    cohort_start = config.arrival_start if observation_start is None else observation_start
    start = max(0.0, cohort_start)
    end, duration = config.horizon, config.horizon - start
    if duration <= 0:
        raise ValueError("Pozorovací okno musí mít kladnou délku.")
    view = RunView(records, config, scenario, cohort_start, start, end, duration)
    metrics: dict[str, float] = {}
    for entry in ENTRIES:
        if isinstance(entry, MetricSpec):
            metrics[entry.name] = entry.function(view)
        else:
            metrics.update(entry.function(view))
    assert metrics["arrivals"] == metrics["served"] + metrics["balked"]
    assert all(-1e-12 <= value <= 1 + 1e-12 for key, value in metrics.items()
               if ("utilization" in key or key.startswith("util_")) and math.isfinite(value))
    return metrics


def confidence_interval(values: Iterable[float], confidence: float = 0.95) -> dict[str, float]:
    samples = np.asarray(list(values), dtype=float)
    samples = samples[np.isfinite(samples)]
    n = len(samples)
    if not n:
        return {"n": 0, "mean": math.nan, "low": math.nan, "high": math.nan}
    mean = float(np.mean(samples))
    half = float(t.ppf((1 + confidence) / 2, n - 1) * np.std(samples, ddof=1) / math.sqrt(n)) if n > 1 else math.nan
    return {"n": n, "mean": mean, "low": mean - half, "high": mean + half}
