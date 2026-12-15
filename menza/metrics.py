"""Metriky jednoho simulovaného dne a intervaly spolehlivosti přes opakování.

`summarize_run` z deníků strávníků (`CustomerRecord`) spočítá všechny metriky jednoho
dne; pořadí klíčů ve vráceném slovníku je pořadí sloupců v `opakovani.csv`.
Nová metrika = nový klíč v jedné z funkcí `_..._metrics` níže, a má-li se objevit
v souhrnu či párovém porovnání, také v `SUMMARY_METRICS` / `PAIRED_METRICS`
(nové názvy vždy na konec, ať se nemění pořadí sloupců starších výstupů).

Jak číst tento soubor (od shora dolů):
  1. Pomocné výpočty   obsazený čas a nejdelší fronta z intervalů
  2. Metriky dne       `summarize_run` a jeho části
  3. Statistika        které metriky se shrnují, interval spolehlivosti
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable

import numpy as np
from scipy.stats import t

from .config import Scenario, SimulationConfig
from .model import CustomerRecord


# === 1. Pomocné výpočty z intervalů ===

def occupied_time(
    intervals: Iterable[tuple[float, float]], start: float, end: float,
) -> float:
    """Součet částí intervalů, které padají do okna `start`–`end`."""
    return math.fsum(max(0.0, min(b, end) - max(a, start)) for a, b in intervals)


def maximum_queue(intervals: Iterable[tuple[float, float]]) -> int:
    """Nejvíc lidí, kteří čekali zároveň. Stejný čas sloučíme před měřením maxima."""
    # Každý interval přidá na začátku jednoho čekajícího a na konci ho ubere.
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


# === 2. Metriky jednoho dne ===

@dataclass
class Day:
    """Záznamy jednoho běhu rozdělené do skupin a okno, ve kterém se měří využití."""
    config: SimulationConfig
    scenario: Scenario
    served: list[CustomerRecord]    # prošli celou menzou
    arrivals: list[CustomerRecord]  # přišli v pozorovaném okně, i odmítnutí
    cohort: list[CustomerRecord]    # obsloužení z pozorovaného okna; z nich čekání
    start: float                    # okno pro využití (nejdřív od otevření)
    end: float
    duration: float

    def mean(self, attribute: str) -> float:
        """Průměr vlastnosti záznamu přes kohortu; bez obsloužených NaN."""
        if not self.cohort:
            return math.nan
        return float(np.mean([getattr(r, attribute) for r in self.cohort]))

    def busy(self, intervals: Iterable[tuple[float, float]]) -> float:
        """Obsazený čas v okně měření."""
        return occupied_time(intervals, self.start, self.end)


def summarize_run(
    records: list[CustomerRecord], config: SimulationConfig, scenario: Scenario,
    observation_start: float | None = None,
) -> dict[str, float]:
    """Všechny metriky jednoho dne (pořadí klíčů = sloupce CSV)."""
    # Čekání zahrnuje i frontu před otevřením, využití se měří až od otevření.
    # Explicitní `observation_start` slouží jako zahřívání u ověření M/M/c.
    cohort_start = config.arrival_start
    if observation_start is not None:
        cohort_start = observation_start
    start, end = max(0.0, cohort_start), config.horizon
    if end - start <= 0:
        raise ValueError("Pozorovací okno musí mít kladnou délku.")

    served = [r for r in records if r.status == "served"]
    day = Day(
        config, scenario, served,
        arrivals=[r for r in records if r.arrival >= cohort_start],
        cohort=[r for r in served if r.arrival >= cohort_start],
        start=start, end=end, duration=end - start)

    metrics = {**_basic_metrics(day), **_stage_metrics(day),
               **_per_food_metrics(day), **_checkout_metrics(day)}

    # Jistič proti chybě v modelu: počty sedí a využití leží v <0; 1>.
    assert metrics["arrivals"] == metrics["served"] + metrics["balked"]
    assert all(-1e-12 <= value <= 1 + 1e-12 for key, value in metrics.items()
               if ("utilization" in key or key.startswith("util_"))
               and math.isfinite(value))

    return metrics


def _basic_metrics(day: Day) -> dict[str, float]:
    """Počty, celkové čekání, fronty a využití linky, doběh po zavření."""
    balked = sum(r.status == "balked" for r in day.arrivals)
    waits = [r.total_wait for r in day.cohort]
    # U sítě výdeje se obsazenost linky počítá u jídla, jinak podle celé linky.
    line_busy = day.busy((r.food_start, r.food_end) if r.food_start is not None
                         else (r.line_start, r.line_end) for r in day.served)
    latest = max((r.departure for r in day.served), default=day.end)

    return {
        "arrivals": len(day.arrivals),
        "served": len(day.cohort),
        "balked": balked,
        "balk_fraction": balked / len(day.arrivals) if day.arrivals else math.nan,
        "mean_line_wait": day.mean("line_wait"),
        "mean_checkout_wait": day.mean("checkout_wait"),
        "mean_wait": day.mean("total_wait"),
        "p95_wait": (float(np.percentile(waits, day.config.percentile))
                     if waits else math.nan),
        "max_line_queue": maximum_queue((r.arrival, r.line_start) for r in day.served),
        "max_checkout_queue": maximum_queue(
            (r.line_end, r.checkout_start) for r in day.served),
        "line_utilization": line_busy / (day.scenario.line_places * day.duration),
        "drain_time": max(0.0, latest - day.end),
        "in_system_at_close": sum(r.arrival < day.end and r.departure > day.end
                                  for r in day.served),
    }


def _stage_metrics(day: Day) -> dict[str, float]:
    """Pro každý stupeň výdeje: průměrné čekání, nejdelší fronta a využití."""
    metrics = {f"mean_{stage}_wait": day.mean(f"{stage}_wait")
               for stage in ("tray", "food", "salad", "drink", "exit")}

    # Intervaly (čekání, obsluha) jen u těch, kdo prošli sítí výdeje.
    network = [r for r in day.served if r.food_start is not None]
    salad = [r for r in network if r.salad_start is not None]
    drink = [r for r in network if r.drink_start is not None]
    intervals = {
        "tray": ([(r.arrival, r.line_start) for r in network],
                 [(r.line_start, r.tray_end) for r in network]),
        "food": ([(r.tray_end, r.food_start) for r in network],
                 [(r.food_start, r.food_end) for r in network]),
        "salad": ([(r.food_end, r.salad_start) for r in salad],
                  [(r.salad_start, r.salad_end) for r in salad]),
        # K pití se jde ze salátu, a když si ho dotyčný nevzal, od jídla.
        "drink": ([(r.salad_end if r.salad_end is not None else r.food_end,
                    r.drink_start) for r in drink],
                  [(r.drink_start, r.drink_end) for r in drink]),
    }
    service = day.config.service_network
    capacity = {
        "tray": day.scenario.tray_stations, "food": day.scenario.line_places,
        "salad": service.salad_places if service else 1,
        "drink": service.drink_places if service else 1,
    }

    for stage, (waiting, serving) in intervals.items():
        metrics[f"max_{stage}_queue"] = maximum_queue(waiting)
        metrics[f"{stage}_utilization"] = (
            day.busy(serving) / (capacity[stage] * day.duration))

    return metrics


def _per_food_metrics(day: Day) -> dict[str, float]:
    """Fronta a využití u každého jídla zvlášť a počty návštěv salátu a pití."""
    service = day.config.service_network
    if not service:
        return {}

    # Místa u pultů se rovnoměrně dělí mezi jídla.
    food_count = len(service.food_names)
    capacity = day.duration * day.scenario.line_places / food_count
    network = [r for r in day.served if r.food_start is not None]

    metrics: dict[str, float] = {}
    for index in range(food_count):
        members = [r for r in network if r.food_index == index]
        metrics[f"food_{index + 1}_max_queue"] = maximum_queue(
            (r.tray_end, r.food_start) for r in members)
        metrics[f"food_{index + 1}_utilization"] = (
            day.busy((r.food_start, r.food_end) for r in members) / capacity)

    metrics["salad_visits"] = sum(r.salad_start is not None for r in day.cohort)
    metrics["drink_visits"] = sum(r.drink_start is not None for r in day.cohort)

    return metrics


def _checkout_metrics(day: Day) -> dict[str, float]:
    """Využití běžných a samoobslužných pokladen, všech dohromady a každé zvlášť."""
    cashiers, self_checkouts = day.scenario.cashiers, day.scenario.self_checkouts

    def busy_where(condition) -> float:
        return day.busy((r.checkout_start, r.departure)
                        for r in day.served if condition(r))

    regular = busy_where(lambda r: r.checkout_kind == "regular")
    self_service = busy_where(lambda r: r.checkout_kind == "self")
    metrics = {
        "regular_utilization": (regular / (cashiers * day.duration)
                                if cashiers else math.nan),
        "self_utilization": (self_service / (self_checkouts * day.duration)
                             if self_checkouts else math.nan),
        "checkout_utilization": (busy_where(lambda r: True)
                                 / ((cashiers + self_checkouts) * day.duration)),
    }

    ids = [f"cashier_{i + 1}" for i in range(cashiers)]
    ids += [f"self_{i + 1}" for i in range(self_checkouts)]
    for checkout_id in ids:
        busy = busy_where(lambda r: r.checkout_id == checkout_id)
        metrics[f"util_{checkout_id}"] = busy / day.duration

    return metrics


# === 3. Souhrn přes opakování ===

# Metriky v souhrnu (souhrn.csv) a v párových porovnáních, v pořadí sloupců.
SUMMARY_METRICS = (
    "arrivals", "served", "balked", "balk_fraction", "mean_wait", "p95_wait",
    "mean_line_wait", "mean_checkout_wait", "max_line_queue", "max_checkout_queue",
    "line_utilization", "regular_utilization", "self_utilization",
    "checkout_utilization", "drain_time", "in_system_at_close",
    "mean_tray_wait", "mean_food_wait", "mean_salad_wait", "mean_drink_wait",
    "mean_exit_wait", "max_tray_queue", "max_food_queue", "max_salad_queue",
    "max_drink_queue", "tray_utilization", "food_utilization", "salad_utilization",
    "drink_utilization",
)
PAIRED_METRICS = (
    "mean_wait", "balked", "served", "mean_line_wait", "mean_checkout_wait",
    "mean_tray_wait", "mean_food_wait", "mean_salad_wait", "mean_drink_wait",
    "mean_exit_wait",
)


def summary_columns(row: dict) -> list[str]:
    """Metriky, které se shrnují přes opakování: pevné, počet vln a po jídlech."""
    per_food = [key for key in row
                if (key.startswith("food_") and key[5:6].isdigit())
                or key in ("salad_visits", "drink_visits")]

    return [*SUMMARY_METRICS, "active_waves", *per_food]


def confidence_interval(
    values: Iterable[float], confidence: float = 0.95,
) -> dict[str, float]:
    """Průměr a t-interval spolehlivosti; nekonečné a chybějící hodnoty se vynechají."""
    samples = np.asarray(list(values), dtype=float)
    samples = samples[np.isfinite(samples)]
    n = len(samples)
    if not n:
        return {"n": 0, "mean": math.nan, "low": math.nan, "high": math.nan}

    mean = float(np.mean(samples))
    half = math.nan
    if n > 1:
        # Pořadí násobení a dělení je pevné kvůli bitové shodě výsledků.
        spread = t.ppf((1 + confidence) / 2, n - 1) * np.std(samples, ddof=1)
        half = float(spread / math.sqrt(n))

    return {"n": n, "mean": mean, "low": mean - half, "high": mean + half}
