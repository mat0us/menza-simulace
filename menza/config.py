"""Konfigurace, její validace a definice experimentálního scénáře. Nezná model ani soubory kromě JSON."""
from __future__ import annotations

import copy
import json
import math
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

from .distributions import Distribution


@dataclass(frozen=True)
class Wave:
    end_minute: float
    mean_size: float | None
    attendance_probability: float


@dataclass(frozen=True)
class PopulationDemand:
    """Ověřená populace studií + výslovně odhadované podíly návštěvnosti.

    Počty studií nejsou unikátní osoby. Korekce souběžných studií, přítomnost
    v kampusu i volba X se musí kalibrovat; výroční zpráva je neurčuje.
    Vlny a průběžní studenti tvoří disjunktní podíly stejné očekávané poptávky.
    """
    full_time_studies: dict[str, int]
    source_year: int
    source_url: str
    people_per_study: float
    campus_presence: float
    canteen_share: float
    wave_shares: tuple[float, ...]
    continuous_share: float
    external_rate_per_minute: float
    day_factors: dict[str, float]
    assumption_note: str

    def expected_students(self, day: str) -> float:
        return (sum(self.full_time_studies.values()) * self.people_per_study
                * self.campus_presence * self.canteen_share * self.day_factors[day])


@dataclass(frozen=True)
class BackgroundPeriod:
    end_minute: float
    rate_per_minute: float


@dataclass(frozen=True)
class ServiceNetwork:
    """Samostatné tácy, nezaměnitelná jídla a volitelné samoobslužné zastávky."""
    food_names: tuple[str, ...]
    food_probabilities: tuple[float, ...]
    tray_time: Distribution
    salad_time: Distribution
    drink_time: Distribution
    salad_probability: float
    drink_probability: float
    salad_places: int
    drink_places: int
    tray_options: tuple[int, ...]
    assumption_note: str


@dataclass(frozen=True)
class OpeningPeriod:
    key: str
    label: str
    open_minute: int
    close_minute: int

    @property
    def duration(self) -> int:
        return self.close_minute - self.open_minute


def clock_time(minute: float) -> str:
    """Minuty od půlnoci na civilní čas; čas modelu je relativní k otevření."""
    minute = math.floor(minute)
    return f"{minute // 60:02d}:{minute % 60:02d}"


@dataclass(frozen=True)
class ValidationConfig:
    servers: tuple[int, ...] = (1, 2, 4)
    utilization: float = 0.7
    service_mean: float = 0.5
    warmup: float = 500.0
    duration: float = 5000.0
    replications: int = 30
    seed: int = 87531
    relative_tolerance: float = 0.05
    standard_error_multiplier: float = 4.0


# Parametry, které lze nahradit měřením (viz data_import.py); „naměřená“ data smí tvrdit jen kompletní sada.
MEASURABLE_PARAMETERS = ("line_time", "payment_time", "self_payment_time", "service_network.tray_time",
                         "service_network.salad_time", "service_network.drink_time")


@dataclass(frozen=True)
class ScenarioSpec:
    """Scénář zadaný daty v konfiguraci (`custom_scenarios`), bez úpravy kódu.

    `changes` přepisují pole `Scenario` (např. cashiers, balk_limit), `config_overrides` přepisují
    pole konfigurace (hluboké sloučení slovníků, seznamy se nahrazují). `compare_to` je název
    srovnávací varianty; páruje se (compare_to, name), záporný rozdíl čekání = zlepšení.
    """
    name: str
    family: str
    compare_to: str | None = None
    changes: dict = field(default_factory=dict)
    config_overrides: dict = field(default_factory=dict)


@dataclass(frozen=True)
class SimulationConfig:
    data_status: str = "ILUSTRAČNÍ PARAMETRY — nejsou naměřená data"
    operating_day: str = "mon_thu"
    opening_hours: tuple[OpeningPeriod, ...] = field(default_factory=lambda: (
        OpeningPeriod("mon_thu", "Po–Čt", 660, 900), OpeningPeriod("friday", "Pá", 660, 810)))
    opening_hours_source: str = "https://skm.mendelu.cz/stravovani/stravovaci-zarizeni/28003-vydejna-jidel-v-arealu-univerzity-objekt-x"
    opening_hours_checked: str = "2026-11-10"
    horizon: float = 120.0
    arrival_start: float = 0.0
    population_demand: PopulationDemand | None = None
    service_network: ServiceNetwork | None = None
    tray_stations: int = 1
    replications: int = 30
    seed: int = 20261110
    confidence: float = 0.95
    percentile: float = 95.0
    target_wait: float = 5.0
    strict_target_wait: float = 3.0
    line_places: int = 12
    cashiers: int = 3
    balk_limit: int | None = 80
    # Odhad uživatele: u pultů se vejde zhruba 20–25 lidí s tácem (L-lišta); neměřeno.
    rail_capacity: int | None = 22
    pass_through: bool = True
    line_time: Distribution = field(default_factory=lambda: Distribution("uniform", (0.8, 1.6)))
    payment_time: Distribution = field(default_factory=lambda: Distribution("uniform", (0.3, 0.6)))
    self_payment_time: Distribution = field(default_factory=lambda: Distribution("uniform", (0.3, 0.7)))
    wave_delay: Distribution = field(default_factory=lambda: Distribution("uniform", (1.0, 4.0)))
    individual_spread: Distribution = field(default_factory=lambda: Distribution("uniform", (0.0, 6.0)))
    waves: tuple[Wave, ...] = field(default_factory=lambda: (
        Wave(15.0, 120.0, 0.85), Wave(45.0, 120.0, 0.85), Wave(75.0, 120.0, 0.85)))
    simultaneous_minute: float = 15.0
    background: tuple[BackgroundPeriod, ...] = field(default_factory=lambda: (BackgroundPeriod(120.0, 1.2),))
    cashier_options: tuple[int, ...] = (1, 2, 3, 4, 5)
    illustration_cashiers: tuple[int, ...] = (2, 3, 4)
    line_options: tuple[int, ...] = (6, 8, 12, 16)
    self_checkout_options: tuple[int, ...] = (1,)
    payment_multipliers: tuple[float, ...] = (2.0,)
    demand_multipliers: tuple[float, ...] = (0.8, 1.2)
    line_time_multipliers: tuple[float, ...] = (0.75, 1.25)
    balk_options: tuple[int | None, ...] = (20, 40, 80, None)
    rail_options: tuple[int | None, ...] = (15, 30, None)
    validation: ValidationConfig = field(default_factory=ValidationConfig)
    custom_scenarios: tuple[ScenarioSpec, ...] = ()
    # Původ parametrů: {"payment_time": {"status": "measured", "source": "...", "n": 27}}; chybějící = ilustrační.
    provenance: dict = field(default_factory=dict)

    @property
    def opening_period(self) -> OpeningPeriod:
        return next(period for period in self.opening_hours if period.key == self.operating_day)

    @property
    def wave_means(self) -> tuple[float, ...]:
        if self.population_demand is None:
            return tuple(w.mean_size for w in self.waves)
        demand = self.population_demand
        return tuple(demand.expected_students(self.operating_day) * share for share in demand.wave_shares)

    @property
    def background_periods(self) -> tuple[BackgroundPeriod, ...]:
        if self.population_demand is None:
            return self.background
        demand = self.population_demand
        rate = (demand.expected_students(self.operating_day) * demand.continuous_share
                / max(p.duration for p in self.opening_hours) + demand.external_rate_per_minute)
        return (BackgroundPeriod(self.horizon, rate),)

    def for_day(self, key: str, *, full_day: bool = False) -> SimulationConfig:
        """Zvolí provozní den. Celodenní přehrávání prodlouží poslední intenzitu
        pozadí; jde výslovně o ilustrační předpoklad, ne o měření odpoledne.
        Časy výukových vln se neposouvají ani nenásobí.
        """
        period = next((period for period in self.opening_hours if period.key == key), None)
        if period is None:
            raise ValueError(f"Neznámý provozní den: {key}")
        horizon = float(period.duration) if full_day else min(self.horizon, period.duration)
        background = []
        for item in self.background:
            background.append(replace(item, end_minute=min(item.end_minute, horizon)))
            if item.end_minute >= horizon:
                break
        if background and background[-1].end_minute < horizon:
            background[-1] = replace(background[-1], end_minute=horizon)
        result = replace(self, operating_day=key, horizon=horizon, background=tuple(background))
        result.validate()
        return result

    def validate(self) -> None:
        if (not self.opening_hours or len({p.key for p in self.opening_hours}) != len(self.opening_hours)
                or self.operating_day not in {p.key for p in self.opening_hours}
                or any(not isinstance(p.open_minute, int) or not isinstance(p.close_minute, int)
                       or not 0 <= p.open_minute < p.close_minute <= 1440 for p in self.opening_hours)):
            raise ValueError("Neplatná otevírací doba nebo neznámý provozní den.")
        if self.horizon > self.opening_period.duration:
            raise ValueError("Okno příchodů nesmí přesahovat zavírací dobu zvoleného dne.")
        if not math.isfinite(self.arrival_start) or not -self.opening_period.open_minute <= self.arrival_start <= 0:
            raise ValueError("Začátek příchodů musí být mezi půlnocí a otevřením.")
        for distribution in (self.line_time, self.payment_time, self.self_payment_time,
                             self.wave_delay, self.individual_spread):
            distribution.validate()
        network = self.service_network
        if network is not None:
            for distribution in (network.tray_time, network.salad_time, network.drink_time):
                distribution.validate()
            n = len(network.food_names)
            probabilities = (*network.food_probabilities, network.salad_probability, network.drink_probability)
            if (n == 0 or len(set(network.food_names)) != n or len(network.food_probabilities) != n
                    or any(not math.isfinite(p) or not 0 <= p <= 1 for p in probabilities)
                    or not math.isclose(sum(network.food_probabilities), 1, abs_tol=1e-10)
                    or any(not isinstance(c, int) or c < 1 for c in
                           (self.tray_stations, network.salad_places, network.drink_places, *network.tray_options))
                    or not network.tray_options or self.tray_stations not in network.tray_options
                    or any(c % n for c in (self.line_places, *self.line_options))):
                raise ValueError("Neplatná síť výdeje; místa u jídel musí být násobkem počtu různých jídel.")
        for value in (self.horizon, self.target_wait, self.strict_target_wait):
            if not math.isfinite(value) or value <= 0:
                raise ValueError("Horizont a cílové čekání musí být kladné a konečné.")
        if self.replications < 2 or not isinstance(self.replications, int):
            raise ValueError("Pro intervaly spolehlivosti jsou potřeba alespoň 2 opakování.")
        if not isinstance(self.seed, int) or self.seed < 0:
            raise ValueError("Seed musí být nezáporné celé číslo.")
        if not 0 < self.confidence < 1 or not 0 < self.percentile < 100:
            raise ValueError("Neplatná hladina spolehlivosti nebo percentil.")
        capacities = (self.line_places, self.cashiers, *self.cashier_options,
                      *self.illustration_cashiers, *self.line_options, *self.self_checkout_options)
        if any(not isinstance(x, int) or x < 1 for x in capacities):
            raise ValueError("Kapacity musí být kladná celá čísla.")
        if not self.cashier_options or not set(self.illustration_cashiers) <= set(self.cashier_options):
            raise ValueError("Ilustrační počty pokladen musí být mezi cashier_options.")
        if self.cashiers not in self.cashier_options:
            raise ValueError("Základní počet pokladen musí být mezi cashier_options.")
        for limit in (self.rail_capacity, *self.rail_options):
            if limit is not None and (not isinstance(limit, int) or isinstance(limit, bool) or limit < 1):
                raise ValueError("Kapacita L-linky musí být kladné celé číslo nebo null.")
        if not isinstance(self.pass_through, bool):
            raise ValueError("pass_through musí být true/false.")
        for limit in (self.balk_limit, *self.balk_options):
            if limit is not None and (not isinstance(limit, int) or limit < 0):
                raise ValueError("Práh odmítnutí musí být nezáporné celé číslo nebo null.")
        factors = (*self.payment_multipliers, *self.demand_multipliers, *self.line_time_multipliers)
        if any(not math.isfinite(x) or x <= 0 for x in factors):
            raise ValueError("Násobitele musí být kladné a konečné.")
        if not math.isfinite(self.simultaneous_minute):
            raise ValueError("Čas současného konce výuky musí být konečný.")
        demand = self.population_demand
        if demand is not None:
            shares = (*demand.wave_shares, demand.continuous_share)
            probabilities = (demand.people_per_study, demand.campus_presence, demand.canteen_share, *shares)
            if (not demand.full_time_studies
                    or any(not isinstance(n, int) or n < 0 for n in demand.full_time_studies.values())
                    or any(not math.isfinite(p) or not 0 <= p <= 1 for p in probabilities)
                    or len(demand.wave_shares) != len(self.waves)
                    or not math.isclose(sum(shares), 1, abs_tol=1e-10)
                    or set(demand.day_factors) != {p.key for p in self.opening_hours}
                    or any(not math.isfinite(p) or not 0 <= p <= 1 for p in demand.day_factors.values())
                    or not math.isfinite(demand.external_rate_per_minute) or demand.external_rate_per_minute < 0
                    or self.background or any(w.mean_size is not None for w in self.waves)):
                raise ValueError("Neplatný populační model nebo duplicitní zadání intenzit příchodů.")
        for wave in self.waves:
            if not all(math.isfinite(x) for x in (wave.end_minute, wave.attendance_probability)):
                raise ValueError("Parametry vln musí být konečné.")
            if (wave.end_minute < -self.opening_period.open_minute
                    or not 0 <= wave.attendance_probability <= 1
                    or (demand is None and (wave.mean_size is None or not math.isfinite(wave.mean_size)
                                          or wave.mean_size < 0))):
                raise ValueError("Neplatné parametry vlny.")
        # Výběr kohorty se provádí podle původního rozvrhu. Při experimentu
        # „naráz“ se přesunou stejní lidé, včetně stejné doby obsluhy.
        if self.waves:
            earliest = self.simultaneous_minute + min(self.wave_delay.parameters) + min(self.individual_spread.parameters)
            latest = self.simultaneous_minute + self.wave_delay.upper_bound() + self.individual_spread.upper_bound()
            if earliest < self.arrival_start or latest > self.horizon:
                raise ValueError("Přesunuté vlny se musí vejít do příchodového okna.")
        start = 0.0
        for period in self.background:
            if not math.isfinite(period.end_minute) or not start < period.end_minute <= self.horizon:
                raise ValueError("Intervaly pozadí musí růst v rámci horizontu.")
            if not math.isfinite(period.rate_per_minute) or period.rate_per_minute < 0:
                raise ValueError("Intenzita pozadí musí být konečná a nezáporná.")
            start = period.end_minute
        if self.background and start != self.horizon:
            raise ValueError("Poslední interval pozadí musí končit v horizontu simulace.")
        scenario_fields = set(Scenario.__dataclass_fields__) - {"name", "family", "compare", "config_overrides"}
        for spec in self.custom_scenarios:
            if (not spec.name or not spec.family or not set(spec.changes) <= scenario_fields
                    or not isinstance(spec.config_overrides, dict)):
                raise ValueError(f"Neplatný vlastní scénář: {spec.name!r}.")
        if any(item.get("status") not in {"measured", "illustrative"} for item in self.provenance.values()):
            raise ValueError("Původ parametru musí mít stav measured nebo illustrative.")
        if self.data_status.upper().startswith("NAMĚŘEN") and any(
                self.provenance.get(name, {}).get("status") != "measured" for name in MEASURABLE_PARAMETERS):
            raise ValueError("data_status tvrdí, že data jsou naměřená, ale provenance to u všech dob obsluhy nedokládá.")
        v = self.validation
        if (not all(math.isfinite(x) for x in (v.utilization, v.service_mean, v.warmup, v.duration,
                                               v.relative_tolerance, v.standard_error_multiplier))
                or not v.servers or any(not isinstance(c, int) or c < 1 for c in v.servers)
                or not 0 < v.utilization < 1 or v.service_mean <= 0
                or v.warmup < 0 or v.duration <= 0 or not isinstance(v.replications, int) or v.replications < 2
                or v.relative_tolerance <= 0 or v.standard_error_multiplier <= 0
                or not isinstance(v.seed, int) or v.seed < 0):
            raise ValueError("Neplatná konfigurace ověření M/M/c.")


def config_from_dict(raw: dict) -> SimulationConfig:
    """Slovník (JSON nebo `asdict`) -> konfigurace; bez validace. Vstup se nemění."""
    raw = copy.deepcopy(raw)
    for key in ("line_time", "payment_time", "self_payment_time", "wave_delay", "individual_spread"):
        if key in raw:
            raw[key] = Distribution(raw[key]["kind"], tuple(raw[key]["parameters"]))
    if "waves" in raw:
        raw["waves"] = tuple(Wave(**wave) for wave in raw["waves"])
    if "background" in raw:
        raw["background"] = tuple(BackgroundPeriod(**period) for period in raw["background"])
    if "opening_hours" in raw:
        raw["opening_hours"] = tuple(OpeningPeriod(**period) for period in raw["opening_hours"])
    if raw.get("population_demand") is not None:
        raw["population_demand"]["wave_shares"] = tuple(raw["population_demand"]["wave_shares"])
        raw["population_demand"] = PopulationDemand(**raw["population_demand"])
    if raw.get("service_network") is not None:
        network = raw["service_network"]
        for key in ("tray_time", "salad_time", "drink_time"):
            network[key] = Distribution(network[key]["kind"], tuple(network[key]["parameters"]))
        for key in ("food_names", "food_probabilities", "tray_options"):
            network[key] = tuple(network[key])
        raw["service_network"] = ServiceNetwork(**network)
    if "validation" in raw:
        raw["validation"] = ValidationConfig(**raw["validation"])
    if "custom_scenarios" in raw:
        raw["custom_scenarios"] = tuple(ScenarioSpec(**spec) for spec in raw["custom_scenarios"])
    return SimulationConfig(**raw)


def load_config(path: Path | None) -> SimulationConfig:
    config = SimulationConfig() if path is None else config_from_dict(json.loads(path.read_text(encoding="utf-8")))
    config.validate()
    return config


def _deep_merge(base: dict, changes: dict) -> dict:
    merged = dict(base)
    for key, value in changes.items():
        merged[key] = _deep_merge(merged[key], value) if isinstance(value, dict) and isinstance(merged.get(key), dict) else value
    return merged


def apply_overrides(config: SimulationConfig, overrides: dict) -> SimulationConfig:
    """Konfigurace upravená přepisy scénáře (např. 5 vln místo 3); výsledek se znovu validuje."""
    if not overrides:
        return config
    if {"replications", "seed", "custom_scenarios"} & set(overrides):
        raise ValueError("Přepisy scénáře nesmí měnit replications, seed ani custom_scenarios.")
    try:
        result = config_from_dict(_deep_merge(asdict(config), overrides))
    except TypeError as error:
        raise ValueError(f"Neplatné přepisy konfigurace: {error}") from error
    result.validate()
    return result


@dataclass(frozen=True)
class Scenario:
    name: str
    family: str
    cashiers: int
    line_places: int
    balk_limit: int | None
    wave_pattern: str = "staggered"
    self_checkouts: int = 0
    demand_factor: float = 1.0
    payment_factor: float = 1.0
    line_factor: float = 1.0
    random_waves: bool = False
    tray_stations: int = 1
    rail_capacity: int | None = None
    pass_through: bool = False
    # Dvojice (A, B) názvů scénářů pro párové porovnání B - A; None = scénář se nepáruje.
    compare: tuple[str, str] | None = None
    # Přepisy konfigurace jen pro tento scénář (viz ScenarioSpec); prázdné = beze změny.
    config_overrides: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.rail_capacity is not None and (not isinstance(self.rail_capacity, int) or self.rail_capacity < 1):
            raise ValueError("Kapacita L-linky scénáře musí být kladná nebo null.")
        if (any(not isinstance(n, int) for n in (self.cashiers, self.self_checkouts, self.line_places))
                or self.cashiers < 0 or self.self_checkouts < 0 or self.cashiers + self.self_checkouts < 1
                or self.line_places < 1):
            raise ValueError("Scénář vyžaduje kladnou kapacitu linky a alespoň jednu pokladnu.")
        if self.balk_limit is not None and (not isinstance(self.balk_limit, int) or self.balk_limit < 0):
            raise ValueError("Neplatný práh odmítnutí scénáře.")
        if self.wave_pattern not in {"staggered", "simultaneous"}:
            raise ValueError("Neznámý způsob rozložení vln.")
        if any(not math.isfinite(x) or x <= 0 for x in (self.demand_factor, self.payment_factor, self.line_factor)):
            raise ValueError("Násobitele scénáře musí být kladné a konečné.")
        if not isinstance(self.tray_stations, int) or self.tray_stations < 1:
            raise ValueError("Počet samostatných míst na tácy musí být kladné celé číslo.")
