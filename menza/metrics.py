"""Metriky jednoho běhu (registr) a intervaly spolehlivosti nad opakováními.

Každá metrika je malá funkce, která z deníku jednoho dne (`RunView`) vrátí jedno číslo:
kolik lidí přišlo, jak dlouho čekali, jak byla vytížená pokladna a podobně.

Nová metrika = jedna funkce s dekorátorem `@metric(...)` v sekci 3; zařadí se do řádku
`opakovani.csv`, do agregace (`aggregate=True`) i do párových porovnání (`paired=True`).
Pořadí sloupců v CSV určuje pořadí registrace; starší pořadí je pro bitovou shodu
výstupů pevně dané v `SUMMARY_ORDER` a `PAIRED_ORDER`, nové metriky se připojují
na konec.

Jak číst tento soubor (od shora dolů):
  1. Pomocné výpočty   obsazený čas, nejdelší fronta, `RunView` (pohled na jeden den)
  2. Registr metrik    dekorátory `@metric` a `@metric_group`, pořadí sloupců
  3. Definice metrik   jednotlivé metriky (pořadí = pořadí sloupců v opakovani.csv)
  4. Souhrn běhu       `summarize_run` a `confidence_interval`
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
        """Strávníci, kteří prošli celou menzou."""
        return [r for r in self.records if r.status == "served"]

    @cached_property
    def cohort(self) -> list[CustomerRecord]:
        """Obsloužení, kteří přišli v pozorovaném okně; z nich se počítá čekání."""
        return [r for r in self.served if r.arrival >= self.cohort_start]

    @cached_property
    def arrivals(self) -> list[CustomerRecord]:
        """Všichni, kdo přišli v pozorovaném okně, i odmítnutí."""
        return [r for r in self.records if r.arrival >= self.cohort_start]

    @cached_property
    def network_records(self) -> list[CustomerRecord]:
        """Obsloužení, kteří prošli sítí výdeje; bez sítě je seznam prázdný."""
        return [r for r in self.served if r.food_start is not None]

    @cached_property
    def stage_intervals(self) -> dict[str, tuple[list, list]]:
        """Pro každý stupeň výdeje dvojice seznamů intervalů: (čekání, obsluha)."""
        records = self.network_records
        with_salad = [r for r in records if r.salad_start is not None]
        with_drink = [r for r in records if r.drink_start is not None]

        return {
            "tray": ([(r.arrival, r.line_start) for r in records],
                     [(r.line_start, r.tray_end) for r in records]),
            "food": ([(r.tray_end, r.food_start) for r in records],
                     [(r.food_start, r.food_end) for r in records]),
            "salad": ([(r.food_end, r.salad_start) for r in with_salad],
                      [(r.salad_start, r.salad_end) for r in with_salad]),
            # K pití se jde ze salátu, a když si ho dotyčný nevzal, od jídla.
            "drink": ([(r.salad_end if r.salad_end is not None else r.food_end,
                        r.drink_start) for r in with_drink],
                      [(r.drink_start, r.drink_end) for r in with_drink]),
        }

    @cached_property
    def capacities(self) -> dict[str, int]:
        """Kolik lidí se vejde naráz do jednotlivých stupňů výdeje."""
        network = self.config.service_network

        return {
            "tray": self.scenario.tray_stations,
            "food": self.scenario.line_places,
            "salad": network.salad_places if network else 1,
            "drink": network.drink_places if network else 1,
        }

    def mean_of(self, attribute: str) -> float:
        """Průměr vlastnosti záznamu přes `cohort`; bez obsloužených je to NaN."""
        if not self.cohort:
            return math.nan

        return float(np.mean([getattr(r, attribute) for r in self.cohort]))


# === 2. Registr metrik ===

@dataclass(frozen=True)
class MetricSpec:
    """Jedna zaregistrovaná metrika: funkce a popis pro tabulky a grafy."""
    name: str
    function: Callable[[RunView], float]
    unit: str            # "min", "osob", "podíl"
    label: str           # česky, pro popisky
    aggregate: bool      # souhrn přes opakování (souhrn.csv, intervaly spolehlivosti)
    paired: bool         # párová porovnání scénářů se stejným seedem


@dataclass(frozen=True)
class MetricGroup:
    """Metriky s dynamickými názvy (podle jídel, pokladen); funkce vrací `dict`."""
    function: Callable[[RunView], dict[str, float]]
    owns: Callable[[str], bool]   # patří klíč výstupu této skupině?
    aggregate: bool


METRICS: dict[str, MetricSpec] = {}
GROUPS: list[MetricGroup] = []

# Pořadí registrace = pořadí sloupců.
ENTRIES: list[MetricSpec | MetricGroup] = []


def metric(
    name: str, *, unit: str, label: str, aggregate: bool = True, paired: bool = False,
):
    """Dekorátor: zaregistruje funkci `(RunView) -> číslo` jako metriku `name`."""
    def register(function):
        if name in METRICS:
            raise ValueError(f"Metrika {name} je zaregistrovaná dvakrát.")
        METRICS[name] = MetricSpec(name, function, unit, label, aggregate, paired)
        ENTRIES.append(METRICS[name])

        return function

    return register


def metric_group(*, owns: Callable[[str], bool], aggregate: bool = False):
    """Dekorátor: zaregistruje funkci `(RunView) -> dict` s dynamickými názvy."""
    def register(function):
        GROUPS.append(MetricGroup(function, owns, aggregate))
        ENTRIES.append(GROUPS[-1])

        return function

    return register


# Pořadí sloupců původního výstupu (bitová shoda s dřívějšími CSV).
# Nové metriky se připojí za ně.
SUMMARY_ORDER = (
    "arrivals", "served", "balked", "balk_fraction", "mean_wait", "p95_wait",
    "mean_line_wait", "mean_checkout_wait", "max_line_queue", "max_checkout_queue",
    "line_utilization", "regular_utilization", "self_utilization",
    "checkout_utilization", "drain_time", "in_system_at_close",
    "mean_tray_wait", "mean_food_wait", "mean_salad_wait", "mean_drink_wait",
    "mean_exit_wait", "max_tray_queue", "max_food_queue", "max_salad_queue",
    "max_drink_queue", "tray_utilization", "food_utilization", "salad_utilization",
    "drink_utilization",
)
PAIRED_ORDER = (
    "mean_wait", "balked", "served", "mean_line_wait", "mean_checkout_wait",
    "mean_tray_wait", "mean_food_wait", "mean_salad_wait", "mean_drink_wait",
    "mean_exit_wait",
)


def _in_legacy_order(legacy: tuple[str, ...], selected: list[str]) -> list[str]:
    """Nejdřív názvy ve starém pevném pořadí, za nimi ostatní v pořadí registrace."""
    return ([n for n in legacy if n in selected]
            + [n for n in selected if n not in legacy])


def aggregated_names() -> list[str]:
    """Metriky pro souhrn.csv: nejdřív pevné pořadí, pak nově zaregistrované."""
    names = [n for n, spec in METRICS.items() if spec.aggregate]

    return _in_legacy_order(SUMMARY_ORDER, names)


def aggregated_extra_names(row: dict) -> list[str]:
    """Dynamické klíče (např. jednotlivá jídla) ze skupin s `aggregate=True`."""
    return [key for key in row
            if any(g.aggregate and g.owns(key) for g in GROUPS)]


def paired_names() -> list[str]:
    """Metriky pro párová porovnání: nejdřív pevné pořadí, pak nově zaregistrované."""
    names = [n for n, spec in METRICS.items() if spec.paired]

    return _in_legacy_order(PAIRED_ORDER, names)


# === 3. Definice metrik (pořadí = pořadí sloupců v opakovani.csv) ===

@metric("arrivals", unit="osob", label="Příchozí")
def _arrivals(view):
    return len(view.arrivals)


@metric("served", unit="osob", label="Obsloužení", paired=True)
def _served(view):
    return len(view.cohort)


@metric("balked", unit="osob", label="Odmítnutí", paired=True)
def _balked(view):
    return sum(r.status == "balked" for r in view.arrivals)


@metric("balk_fraction", unit="podíl", label="Podíl odmítnutých")
def _balk_fraction(view):
    arrivals = len(view.arrivals)
    if not arrivals:
        return math.nan

    return sum(r.status == "balked" for r in view.arrivals) / arrivals


@metric("mean_line_wait", unit="min", label="Čekání v lince", paired=True)
def _mean_line_wait(view):
    return view.mean_of("line_wait")


@metric("mean_checkout_wait", unit="min", label="Čekání na pokladnu", paired=True)
def _mean_checkout_wait(view):
    return view.mean_of("checkout_wait")


@metric("mean_wait", unit="min", label="Průměrné čekání", paired=True)
def _mean_wait(view):
    return view.mean_of("total_wait")


@metric("p95_wait", unit="min", label="Percentil čekání")
def _p95_wait(view):
    if not view.cohort:
        return math.nan

    waits = [r.total_wait for r in view.cohort]

    return float(np.percentile(waits, view.config.percentile))


@metric("max_line_queue", unit="osob", label="Nejdelší fronta u linky")
def _max_line_queue(view):
    return maximum_queue((r.arrival, r.line_start) for r in view.served)


@metric("max_checkout_queue", unit="osob", label="Nejdelší fronta u pokladen")
def _max_checkout_queue(view):
    return maximum_queue((r.line_end, r.checkout_start) for r in view.served)


@metric("line_utilization", unit="podíl", label="Využití linky")
def _line_utilization(view):
    # U sítě výdeje se obsazenost počítá u jídla, jinak podle celé linky.
    intervals = ((r.food_start, r.food_end) if r.food_start is not None
                 else (r.line_start, r.line_end) for r in view.served)
    busy = occupied_time(intervals, view.start, view.end)

    return busy / (view.scenario.line_places * view.duration)


@metric("drain_time", unit="min", label="Vyprázdnění po zavření")
def _drain_time(view):
    latest = max((r.departure for r in view.served), default=view.end)

    return max(0.0, latest - view.end)


@metric("in_system_at_close", unit="osob", label="V systému při zavření")
def _in_system_at_close(view):
    return sum(r.arrival < view.end and r.departure > view.end for r in view.served)


def _mean_wait_in(stage: str) -> Callable[[RunView], float]:
    """Metrika: průměrné čekání ve stupni `stage` (funkce vázaná na jeden stupeň)."""
    def compute(view):
        return view.mean_of(f"{stage}_wait")

    return compute


def _max_queue_in(stage: str) -> Callable[[RunView], int]:
    """Metrika: nejdelší fronta před stupněm `stage`."""
    def compute(view):
        return maximum_queue(view.stage_intervals[stage][0])

    return compute


def _utilization_of(stage: str) -> Callable[[RunView], float]:
    """Metrika: využití stupně `stage` (obsazený čas dělený kapacitou × délkou okna)."""
    def compute(view):
        busy = occupied_time(view.stage_intervals[stage][1], view.start, view.end)

        return busy / (view.capacities[stage] * view.duration)

    return compute


_WAIT_STAGES = (("tray", "u táců"), ("food", "u jídla"), ("salad", "u salátu"),
                ("drink", "u pití"), ("exit", "na výstup z linky"))
for _stage, _label in _WAIT_STAGES:
    metric(f"mean_{_stage}_wait", unit="min", label=f"Čekání {_label}",
           paired=True)(_mean_wait_in(_stage))


# Pro každý stupeň: nejdelší fronta a využití (pořadí tray, food, salad, drink).
_QUEUE_STAGES = (("tray", "táců"), ("food", "jídla"), ("salad", "salátu"),
                 ("drink", "pití"))
for _stage, _label in _QUEUE_STAGES:
    metric(f"max_{_stage}_queue", unit="osob",
           label=f"Nejdelší fronta {_label}")(_max_queue_in(_stage))
    metric(f"{_stage}_utilization", unit="podíl",
           label=f"Využití {_label}")(_utilization_of(_stage))


def _is_per_food_key(key: str) -> bool:
    """Patří klíč mezi metriky po jídlech (`food_3_utilization`, `salad_visits`)?"""
    is_numbered_food = key.startswith("food_") and key[5:6].isdigit()

    return is_numbered_food or key in {"salad_visits", "drink_visits"}


@metric_group(owns=_is_per_food_key, aggregate=True)
def _per_food(view):
    network = view.config.service_network
    metrics: dict[str, float] = {}
    if not network:
        return metrics

    # Místa u pultů se rovnoměrně dělí mezi jídla.
    food_count = len(network.food_names)
    capacity = view.duration * view.scenario.line_places / food_count

    for index in range(food_count):
        members = [r for r in view.network_records if r.food_index == index]
        busy = occupied_time(
            ((r.food_start, r.food_end) for r in members), view.start, view.end)
        metrics[f"food_{index + 1}_max_queue"] = maximum_queue(
            (r.tray_end, r.food_start) for r in members)
        metrics[f"food_{index + 1}_utilization"] = busy / capacity

    metrics["salad_visits"] = sum(r.salad_start is not None for r in view.cohort)
    metrics["drink_visits"] = sum(r.drink_start is not None for r in view.cohort)

    return metrics


def _kind_utilization(view: RunView, kind: str, count: int) -> float:
    """Využití pokladen jednoho druhu (`regular` / `self`); bez nich NaN."""
    intervals = ((r.checkout_start, r.departure)
                 for r in view.served if r.checkout_kind == kind)
    busy = occupied_time(intervals, view.start, view.end)

    return busy / (count * view.duration) if count else math.nan


@metric("regular_utilization", unit="podíl", label="Využití běžných pokladen")
def _regular_utilization(view):
    return _kind_utilization(view, "regular", view.scenario.cashiers)


@metric("self_utilization", unit="podíl", label="Využití samoobsluhy")
def _self_utilization(view):
    return _kind_utilization(view, "self", view.scenario.self_checkouts)


@metric("checkout_utilization", unit="podíl", label="Využití pokladen")
def _checkout_utilization(view):
    intervals = ((r.checkout_start, r.departure) for r in view.served)
    busy = occupied_time(intervals, view.start, view.end)
    checkouts = view.scenario.cashiers + view.scenario.self_checkouts

    return busy / (checkouts * view.duration)


def _is_per_checkout_key(key: str) -> bool:
    """Patří klíč mezi využití jednotlivých pokladen (`util_cashier_1`)?"""
    return key.startswith("util_")


@metric_group(owns=_is_per_checkout_key)
def _per_checkout(view):
    ids = [f"cashier_{i + 1}" for i in range(view.scenario.cashiers)]
    ids += [f"self_{i + 1}" for i in range(view.scenario.self_checkouts)]

    utilization: dict[str, float] = {}
    for checkout_id in ids:
        intervals = ((r.checkout_start, r.departure)
                     for r in view.served if r.checkout_id == checkout_id)
        busy = occupied_time(intervals, view.start, view.end)
        utilization[f"util_{checkout_id}"] = busy / view.duration

    return utilization


# === 4. Souhrn jednoho běhu a intervaly spolehlivosti ===

def summarize_run(
    records: list[CustomerRecord], config: SimulationConfig, scenario: Scenario,
    observation_start: float | None = None,
) -> dict[str, float]:
    """Všechny zaregistrované metriky jednoho dne (pořadí = sloupce CSV)."""
    # Čekání zahrnuje předotevírací frontu, využití má jmenovatel pouze v době
    # dostupné obsluhy. Explicitní observation_start slouží také warm-up M/M/c.
    cohort_start = observation_start
    if cohort_start is None:
        cohort_start = config.arrival_start
    start = max(0.0, cohort_start)
    end = config.horizon
    duration = end - start
    if duration <= 0:
        raise ValueError("Pozorovací okno musí mít kladnou délku.")

    view = RunView(records, config, scenario, cohort_start, start, end, duration)
    metrics: dict[str, float] = {}
    for entry in ENTRIES:
        if isinstance(entry, MetricSpec):
            metrics[entry.name] = entry.function(view)
        else:
            metrics.update(entry.function(view))

    _check_consistency(metrics)

    return metrics


def _is_utilization(key: str) -> bool:
    return "utilization" in key or key.startswith("util_")


def _check_consistency(metrics: dict[str, float]) -> None:
    """Jistič proti chybě v modelu: počty sedí a využití leží v <0; 1>."""
    assert metrics["arrivals"] == metrics["served"] + metrics["balked"]
    assert all(-1e-12 <= value <= 1 + 1e-12 for key, value in metrics.items()
               if _is_utilization(key) and math.isfinite(value))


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
