"""Konfigurace, její validace a definice experimentálního scénáře.

Nezná model ani soubory kromě JSON.

Jak číst tento soubor (od shora dolů):
  1. Části konfigurace   malé balíčky údajů (vlna, poptávka, síť výdeje, otevírací doba)
  2. SimulationConfig    celá konfigurace + její kontrola (`validate`)
  3. Načtení a přepisy   z JSON do objektů, přepisy pro jednu variantu
  4. Scenario            jedna zkoušená varianta (kolik pokladen, pultů a podobně)
"""
from __future__ import annotations

import copy
import json
import math
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

from .distributions import Distribution


# === 1. Části konfigurace ===

@dataclass(frozen=True)
class Wave:
    """Jedna vlna příchodů po skončení výuky."""
    end_minute: float              # kdy výuka končí [min od otevření; záporné = před]
    mean_size: float | None        # střední počet lidí (None = z populačního modelu)
    attendance_probability: float  # šance, že vlna proběhne (jen scénář random_waves)


@dataclass(frozen=True)
class PopulationDemand:
    """Ověřená populace studií + výslovně odhadované podíly návštěvnosti.

    Počty studií nejsou unikátní osoby. Korekce souběžných studií, přítomnost
    v kampusu i volba X se musí kalibrovat; výroční zpráva je neurčuje.
    Vlny a průběžní studenti tvoří disjunktní podíly stejné očekávané poptávky.
    """
    full_time_studies: dict[str, int]  # prezenční studia podle fakulty (doloženo)
    source_year: int
    source_url: str
    people_per_study: float            # osob na jedno studium (odhad)
    campus_presence: float             # podíl studentů, kteří jsou v kampusu (odhad)
    canteen_share: float               # podíl z nich, kdo volí menzu X (odhad)
    wave_shares: tuple[float, ...]     # podíl návštěv v jednotlivých vlnách po výuce
    continuous_share: float            # podíl návštěv průběžně během dne
    external_rate_per_minute: float    # zaměstnanci a jiní [osob za minutu]
    day_factors: dict[str, float]      # úprava intenzity podle provozního dne
    assumption_note: str

    def expected_students(self, day: str) -> float:
        """Očekávaný počet návštěv za den (např. 6 687 × 35 % × 25 % ≈ 585)."""
        total_studies = sum(self.full_time_studies.values())

        return (total_studies * self.people_per_study * self.campus_presence
                * self.canteen_share * self.day_factors[day])


@dataclass(frozen=True)
class BackgroundPeriod:
    """Průběžné příchody (mimo vlny) s konstantní intenzitou do daného času."""
    end_minute: float
    rate_per_minute: float


@dataclass(frozen=True)
class ServiceNetwork:
    """Samostatné tácy, nezaměnitelná jídla a volitelné samoobslužné zastávky."""
    food_names: tuple[str, ...]
    food_probabilities: tuple[float, ...]  # pravděpodobnost výběru jídla, součet 1
    tray_time: Distribution                # doba odběru tácu [min]
    salad_time: Distribution
    drink_time: Distribution
    salad_probability: float               # podíl lidí, kteří si berou salát
    drink_probability: float
    salad_places: int                      # kolik lidí naráz u salátu / pití
    drink_places: int
    tray_options: tuple[int, ...]          # zkoušené počty míst na odběr táců
    assumption_note: str


@dataclass(frozen=True)
class OpeningPeriod:
    """Otevírací doba jednoho provozního dne (minuty od půlnoci)."""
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
    """Nastavení kontroly proti vzorci M/M/c (viz validation.py)."""
    servers: tuple[int, ...] = (1, 2, 4)  # počty pokladen
    utilization: float = 0.7              # zatížení pokladen
    service_mean: float = 0.5             # střední doba platby [min]
    warmup: float = 500.0                 # rozjezd, který se zahodí [min]
    duration: float = 5000.0              # délka měření [min]
    replications: int = 30
    seed: int = 87531
    relative_tolerance: float = 0.05      # přípustná relativní odchylka od vzorce
    standard_error_multiplier: float = 4.0


# Parametry, které lze nahradit měřením (viz data_import.py).
# „Naměřená“ data smí tvrdit jen kompletní sada.
MEASURABLE_PARAMETERS = (
    "line_time", "payment_time", "self_payment_time",
    "service_network.tray_time", "service_network.salad_time",
    "service_network.drink_time",
)


@dataclass(frozen=True)
class ScenarioSpec:
    """Scénář zadaný daty v konfiguraci (`custom_scenarios`), bez úpravy kódu.

    `changes` přepisují pole `Scenario` (např. cashiers, balk_limit),
    `config_overrides` přepisují pole konfigurace (hluboké sloučení slovníků,
    seznamy se nahrazují). `compare_to` je název srovnávací varianty; páruje se
    (compare_to, name), záporný rozdíl čekání = zlepšení.
    """
    name: str
    family: str
    compare_to: str | None = None
    changes: dict = field(default_factory=dict)
    config_overrides: dict = field(default_factory=dict)


# === 2. Celá konfigurace ===

def _uniform(low: float, high: float):
    """Výchozí hodnota pole: rovnoměrné rozdělení od `low` do `high`."""
    return field(default_factory=lambda: Distribution("uniform", (low, high)))


@dataclass(frozen=True)
class SimulationConfig:
    """Všechny vstupy simulace. Výchozí hodnoty přepisuje `konfigurace.json`."""
    data_status: str = "ILUSTRAČNÍ PARAMETRY — nejsou naměřená data"
    operating_day: str = "mon_thu"
    opening_hours: tuple[OpeningPeriod, ...] = field(default_factory=lambda: (
        OpeningPeriod("mon_thu", "Po–Čt", 660, 900),
        OpeningPeriod("friday", "Pá", 660, 810),
    ))
    opening_hours_source: str = (
        "https://skm.mendelu.cz/stravovani/stravovaci-zarizeni/"
        "28003-vydejna-jidel-v-arealu-univerzity-objekt-x")
    opening_hours_checked: str = "2026-11-10"
    horizon: float = 120.0                 # délka okna příchodů [min od otevření]
    arrival_start: float = 0.0             # Kdy příchody začínají [min od otevření; záporné = před otevřením].
    population_demand: PopulationDemand | None = None
    service_network: ServiceNetwork | None = None
    tray_stations: int = 1                 # počet míst na odběr táců
    replications: int = 30                 # kolikrát se každá varianta opakuje (dnů)
    seed: int = 20261110                   # opakování i používá seed + i
    confidence: float = 0.95               # hladina spolehlivosti intervalů
    percentile: float = 95.0               # percentil čekání (P95)
    target_wait: float = 5.0               # cílové průměrné čekání [min]
    strict_target_wait: float = 3.0
    line_places: int = 12                  # míst u pultů celkem (dělí se mezi jídla)
    cashiers: int = 3                       
    balk_limit: int | None = 80            # Kolik lidí čeká venku, než další odejde (None = nikdy).
    rail_capacity: int | None = 22         # Odhad uživatele: u pultů se vejde zhruba 20–25 lidí s tácem (L-lišta); neměřeno.
    pass_through: bool = True              # zákaz předbíhání u pultů
    line_time: Distribution = _uniform(0.8, 1.6)
    payment_time: Distribution = _uniform(0.3, 0.6)
    self_payment_time: Distribution = _uniform(0.3, 0.7)
    wave_delay: Distribution = _uniform(1.0, 4.0)   # Zpoždění celé vlny po konci výuky a rozptyl příchodu jednotlivce [min].
    individual_spread: Distribution = _uniform(0.0, 6.0)
    waves: tuple[Wave, ...] = field(default_factory=lambda: (
        Wave(15.0, 120.0, 0.85),
        Wave(45.0, 120.0, 0.85),
        Wave(75.0, 120.0, 0.85),
    ))
    simultaneous_minute: float = 15.0      # kdy končí výuka ve variantě „naráz“
    background: tuple[BackgroundPeriod, ...] = field(default_factory=lambda: (
        BackgroundPeriod(120.0, 1.2),
    ))
    # Zkoušené varianty (viz experiments.py).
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
    # Původ parametrů, např. {"payment_time": {"status": "measured", "n": 27}}.
    # Chybějící parametr = ilustrační.
    provenance: dict = field(default_factory=dict)

    # --- Odvozené hodnoty ---

    @property
    def opening_period(self) -> OpeningPeriod:
        """Otevírací doba zvoleného provozního dne."""
        return next(p for p in self.opening_hours if p.key == self.operating_day)

    @property
    def wave_means(self) -> tuple[float, ...]:
        """Střední velikosti vln: z populačního modelu, nebo přímo ze zadání vln."""
        if self.population_demand is None:
            return tuple(w.mean_size for w in self.waves)

        demand = self.population_demand
        expected = demand.expected_students(self.operating_day)

        return tuple(expected * share for share in demand.wave_shares)

    @property
    def background_periods(self) -> tuple[BackgroundPeriod, ...]:
        """Průběžné příchody: z populačního modelu (zbylý podíl + zaměstnanci)."""
        if self.population_demand is None:
            return self.background

        demand = self.population_demand
        expected = demand.expected_students(self.operating_day)
        longest_day = max(period.duration for period in self.opening_hours)
        rate = (expected * demand.continuous_share / longest_day
                + demand.external_rate_per_minute)

        return (BackgroundPeriod(self.horizon, rate),)

    def for_day(self, key: str, *, full_day: bool = False) -> SimulationConfig:
        """Zvolí provozní den. Celodenní přehrávání prodlouží poslední intenzitu
        pozadí; jde výslovně o ilustrační předpoklad, ne o měření odpoledne.
        Časy výukových vln se neposouvají ani nenásobí.
        """
        period = next((p for p in self.opening_hours if p.key == key), None)
        if period is None:
            raise ValueError(f"Neznámý provozní den: {key}")

        if full_day:
            horizon = float(period.duration)
        else:
            horizon = min(self.horizon, period.duration)

        # Intenzity pozadí se ořežou na nový horizont (a po jeho dosažení končí).
        background = []
        for item in self.background:
            background.append(replace(item, end_minute=min(item.end_minute, horizon)))
            if item.end_minute >= horizon:
                break

        # Kdyby pozadí končilo dřív, prodlouží se poslední intenzita až do horizontu.
        if background and background[-1].end_minute < horizon:
            background[-1] = replace(background[-1], end_minute=horizon)

        result = replace(self, operating_day=key, horizon=horizon,
                         background=tuple(background))
        result.validate()

        return result

    # --- Kontrola ---

    def validate(self) -> None:
        """Zkontroluje konfiguraci; při chybě vyhodí `ValueError` s popisem.

        Pořadí kontrol je pevné: ohlásí se první nalezená chyba.
        """
        self._check_opening_hours()
        self._check_time_distributions()
        self._check_service_network()
        self._check_basic_numbers()
        self._check_capacities_and_limits()
        self._check_factors()
        self._check_population_demand()
        self._check_waves()
        self._check_shifted_waves()
        self._check_background()
        self._check_custom_scenarios()
        self._check_provenance()

        if _validation_settings_are_invalid(self.validation):
            raise ValueError("Neplatná konfigurace ověření M/M/c.")

    def _check_opening_hours(self) -> None:
        """Otevírací doby jsou platné a příchody se vejdou do otevírací doby."""
        message = "Neplatná otevírací doba nebo neznámý provozní den."
        hours = self.opening_hours

        if not hours:
            raise ValueError(message)

        keys = {period.key for period in hours}
        if len(keys) != len(hours):
            raise ValueError(message)
        if self.operating_day not in keys:
            raise ValueError(message)
        if any(not _is_valid_period(period) for period in hours):
            raise ValueError(message)

        if self.horizon > self.opening_period.duration:
            raise ValueError("Okno příchodů nesmí přesahovat zavírací dobu zvoleného dne.")

        open_minute = self.opening_period.open_minute
        if (not math.isfinite(self.arrival_start)
                or not -open_minute <= self.arrival_start <= 0):
            raise ValueError("Začátek příchodů musí být mezi půlnocí a otevřením.")

    def _check_time_distributions(self) -> None:
        """Rozdělení dob obsluhy a příchodů mají platné parametry."""
        distributions = (self.line_time, self.payment_time, self.self_payment_time,
                         self.wave_delay, self.individual_spread)
        for distribution in distributions:
            distribution.validate()

    def _check_service_network(self) -> None:
        """Síť výdeje: rozdělení dob, pravděpodobnosti jídel, počty míst."""
        network = self.service_network
        if network is None:
            return

        for distribution in (network.tray_time, network.salad_time, network.drink_time):
            distribution.validate()

        if self._service_network_is_invalid(network):
            raise ValueError(
                "Neplatná síť výdeje; místa u jídel musí být násobkem počtu různých jídel.")

    def _service_network_is_invalid(self, network: ServiceNetwork) -> bool:
        """Platí aspoň jedna podmínka neplatné sítě? Kontroluje se v pevném pořadí."""
        food_count = len(network.food_names)
        probabilities = (*network.food_probabilities, network.salad_probability,
                         network.drink_probability)

        # Jídla: aspoň jedno, jména jsou různá, ke každému je pravděpodobnost.
        if food_count == 0:
            return True
        if len(set(network.food_names)) != food_count:
            return True
        if len(network.food_probabilities) != food_count:
            return True

        # Pravděpodobnosti jsou v <0; 1> a pravděpodobnosti jídel dávají dohromady 1.
        if any(not math.isfinite(p) or not 0 <= p <= 1 for p in probabilities):
            return True
        if not math.isclose(sum(network.food_probabilities), 1, abs_tol=1e-10):
            return True

        # Počty míst jsou kladná celá čísla; počet míst na tácy je mezi možnostmi.
        places = (self.tray_stations, network.salad_places, network.drink_places,
                  *network.tray_options)
        if any(not isinstance(c, int) or c < 1 for c in places):
            return True
        if not network.tray_options or self.tray_stations not in network.tray_options:
            return True

        # Místa u pultů se musí rovnoměrně rozdělit mezi jídla.
        if any(c % food_count for c in (self.line_places, *self.line_options)):
            return True

        return False

    def _check_basic_numbers(self) -> None:
        """Horizont, cílová čekání, počet opakování, seed, hladina spolehlivosti."""
        for value in (self.horizon, self.target_wait, self.strict_target_wait):
            if not math.isfinite(value) or value <= 0:
                raise ValueError("Horizont a cílové čekání musí být kladné a konečné.")

        if self.replications < 2 or not isinstance(self.replications, int):
            raise ValueError("Pro intervaly spolehlivosti jsou potřeba alespoň 2 opakování.")
        if not isinstance(self.seed, int) or self.seed < 0:
            raise ValueError("Seed musí být nezáporné celé číslo.")
        if not 0 < self.confidence < 1 or not 0 < self.percentile < 100:
            raise ValueError("Neplatná hladina spolehlivosti nebo percentil.")

    def _check_capacities_and_limits(self) -> None:
        """Kapacity, počty pokladen, L-lišta, zákaz předbíhání a práh odmítnutí."""
        capacities = (self.line_places, self.cashiers, *self.cashier_options,
                      *self.illustration_cashiers, *self.line_options,
                      *self.self_checkout_options)
        if any(not isinstance(x, int) or x < 1 for x in capacities):
            raise ValueError("Kapacity musí být kladná celá čísla.")

        if (not self.cashier_options
                or not set(self.illustration_cashiers) <= set(self.cashier_options)):
            raise ValueError("Ilustrační počty pokladen musí být mezi cashier_options.")
        if self.cashiers not in self.cashier_options:
            raise ValueError("Základní počet pokladen musí být mezi cashier_options.")

        for limit in (self.rail_capacity, *self.rail_options):
            if limit is not None and (
                    not isinstance(limit, int) or isinstance(limit, bool) or limit < 1):
                raise ValueError("Kapacita L-linky musí být kladné celé číslo nebo null.")

        if not isinstance(self.pass_through, bool):
            raise ValueError("pass_through musí být true/false.")

        for limit in (self.balk_limit, *self.balk_options):
            if limit is not None and (not isinstance(limit, int) or limit < 0):
                raise ValueError("Práh odmítnutí musí být nezáporné celé číslo nebo null.")

    def _check_factors(self) -> None:
        """Násobitele variant jsou kladné a čas „naráz“ je konečný."""
        factors = (*self.payment_multipliers, *self.demand_multipliers,
                   *self.line_time_multipliers)
        if any(not math.isfinite(x) or x <= 0 for x in factors):
            raise ValueError("Násobitele musí být kladné a konečné.")

        if not math.isfinite(self.simultaneous_minute):
            raise ValueError("Čas současného konce výuky musí být konečný.")

    def _check_population_demand(self) -> None:
        """Populační model: podíly dávají 1 a intenzity nejsou zadané dvakrát."""
        demand = self.population_demand
        if demand is None:
            return

        if self._population_demand_is_invalid(demand):
            raise ValueError(
                "Neplatný populační model nebo duplicitní zadání intenzit příchodů.")

    def _population_demand_is_invalid(self, demand: PopulationDemand) -> bool:
        """Platí aspoň jedna podmínka neplatného populačního modelu? Pevné pořadí."""
        shares = (*demand.wave_shares, demand.continuous_share)
        probabilities = (demand.people_per_study, demand.campus_presence,
                         demand.canteen_share, *shares)

        # Počty studií: aspoň jedna fakulta, počty jsou celá nezáporná čísla.
        if not demand.full_time_studies:
            return True
        study_counts = demand.full_time_studies.values()
        if any(not isinstance(n, int) or n < 0 for n in study_counts):
            return True

        # Podíly: v <0; 1>, podíl pro každou vlnu a dohromady 1.
        if any(not math.isfinite(p) or not 0 <= p <= 1 for p in probabilities):
            return True
        if len(demand.wave_shares) != len(self.waves):
            return True
        if not math.isclose(sum(shares), 1, abs_tol=1e-10):
            return True

        # Faktory dnů: pro každý provozní den, v <0; 1>.
        if set(demand.day_factors) != {p.key for p in self.opening_hours}:
            return True
        day_factors = demand.day_factors.values()
        if any(not math.isfinite(p) or not 0 <= p <= 1 for p in day_factors):
            return True

        # Zaměstnanci a jiní: konečná nezáporná intenzita.
        rate = demand.external_rate_per_minute
        if not math.isfinite(rate) or rate < 0:
            return True

        # Intenzity se nesmí zadat dvakrát (populačním modelem i přímo).
        if self.background:
            return True

        return any(w.mean_size is not None for w in self.waves)

    def _check_waves(self) -> None:
        """Každá vlna má konečné parametry, platný čas a (bez populace) velikost."""
        demand = self.population_demand
        invalid = "Neplatné parametry vlny."

        for wave in self.waves:
            numbers = (wave.end_minute, wave.attendance_probability)
            if not all(math.isfinite(x) for x in numbers):
                raise ValueError("Parametry vln musí být konečné.")

            if wave.end_minute < -self.opening_period.open_minute:
                raise ValueError(invalid)
            if not 0 <= wave.attendance_probability <= 1:
                raise ValueError(invalid)
            if demand is None and _has_invalid_mean_size(wave):
                raise ValueError(invalid)

    def _check_shifted_waves(self) -> None:
        """Výběr kohorty se provádí podle původního rozvrhu. Při experimentu „naráz“
        se přesunou stejní lidé, včetně stejné doby obsluhy; musí se vejít do okna.
        """
        if not self.waves:
            return

        delay, spread = self.wave_delay, self.individual_spread
        earliest = (self.simultaneous_minute + min(delay.parameters)
                    + min(spread.parameters))
        latest = self.simultaneous_minute + delay.upper_bound() + spread.upper_bound()
        if earliest < self.arrival_start or latest > self.horizon:
            raise ValueError("Přesunuté vlny se musí vejít do příchodového okna.")

    def _check_background(self) -> None:
        """Intervaly pozadí rostou, končí v horizontu a mají nezápornou intenzitu."""
        start = 0.0
        for period in self.background:
            end = period.end_minute
            if not math.isfinite(end) or not start < end <= self.horizon:
                raise ValueError("Intervaly pozadí musí růst v rámci horizontu.")
            if not math.isfinite(period.rate_per_minute) or period.rate_per_minute < 0:
                raise ValueError("Intenzita pozadí musí být konečná a nezáporná.")
            start = period.end_minute

        if self.background and start != self.horizon:
            raise ValueError("Poslední interval pozadí musí končit v horizontu simulace.")

    def _check_custom_scenarios(self) -> None:
        """Vlastní scénáře mají jméno, rodinu a jen existující pole `Scenario`."""
        ignored = {"name", "family", "compare", "config_overrides"}
        allowed_fields = set(Scenario.__dataclass_fields__) - ignored

        for spec in self.custom_scenarios:
            message = f"Neplatný vlastní scénář: {spec.name!r}."

            if not spec.name or not spec.family:
                raise ValueError(message)
            if not set(spec.changes) <= allowed_fields:
                raise ValueError(message)
            if not isinstance(spec.config_overrides, dict):
                raise ValueError(message)

    def _check_provenance(self) -> None:
        """Původ parametrů: stav je measured / illustrative; „naměřeno“ doložit."""
        known_states = {"measured", "illustrative"}
        items = self.provenance.values()
        if any(item.get("status") not in known_states for item in items):
            raise ValueError("Původ parametru musí mít stav measured nebo illustrative.")

        claims_measured = self.data_status.upper().startswith("NAMĚŘEN")
        if claims_measured and any(
                self.provenance.get(name, {}).get("status") != "measured"
                for name in MEASURABLE_PARAMETERS):
            raise ValueError(
                "data_status tvrdí, že data jsou naměřená, "
                "ale provenance to u všech dob obsluhy nedokládá.")


def _is_valid_period(period: OpeningPeriod) -> bool:
    """Minuty jsou celá čísla a platí 0 <= otevření < zavření <= 1440."""
    minutes = (period.open_minute, period.close_minute)
    if not all(isinstance(minute, int) for minute in minutes):
        return False

    return 0 <= period.open_minute < period.close_minute <= 1440


def _has_invalid_mean_size(wave: Wave) -> bool:
    """Střední velikost vlny chybí, není konečná, nebo je záporná."""
    if wave.mean_size is None:
        return True

    return not math.isfinite(wave.mean_size) or wave.mean_size < 0


def _validation_settings_are_invalid(settings: ValidationConfig) -> bool:
    """Platí aspoň jedna podmínka neplatného nastavení M/M/c? Pevné pořadí."""
    numbers = (settings.utilization, settings.service_mean, settings.warmup,
               settings.duration, settings.relative_tolerance,
               settings.standard_error_multiplier)

    if not all(math.isfinite(x) for x in numbers):
        return True

    # Pokladny, zatížení a doba platby.
    if not settings.servers:
        return True
    if any(not isinstance(c, int) or c < 1 for c in settings.servers):
        return True
    if not 0 < settings.utilization < 1 or settings.service_mean <= 0:
        return True

    # Délky běhu a počet opakování.
    if settings.warmup < 0 or settings.duration <= 0:
        return True
    if not isinstance(settings.replications, int) or settings.replications < 2:
        return True

    # Tolerance a seed.
    if settings.relative_tolerance <= 0 or settings.standard_error_multiplier <= 0:
        return True

    return not isinstance(settings.seed, int) or settings.seed < 0


# === 3. Načtení a přepisy ===

def _distribution_from_dict(item: dict) -> Distribution:
    """`{"kind": "uniform", "parameters": [0.4, 0.8]}` -> `Distribution`."""
    return Distribution(item["kind"], tuple(item["parameters"]))


def config_from_dict(raw: dict) -> SimulationConfig:
    """Slovník (JSON nebo `asdict`) -> konfigurace; bez validace. Vstup se nemění."""
    raw = copy.deepcopy(raw)

    for key in ("line_time", "payment_time", "self_payment_time",
                "wave_delay", "individual_spread"):
        if key in raw:
            raw[key] = _distribution_from_dict(raw[key])

    if "waves" in raw:
        raw["waves"] = tuple(Wave(**wave) for wave in raw["waves"])
    if "background" in raw:
        periods = raw["background"]
        raw["background"] = tuple(BackgroundPeriod(**p) for p in periods)
    if "opening_hours" in raw:
        periods = raw["opening_hours"]
        raw["opening_hours"] = tuple(OpeningPeriod(**p) for p in periods)

    if raw.get("population_demand") is not None:
        demand = raw["population_demand"]
        demand["wave_shares"] = tuple(demand["wave_shares"])
        raw["population_demand"] = PopulationDemand(**demand)

    if raw.get("service_network") is not None:
        network = raw["service_network"]
        for key in ("tray_time", "salad_time", "drink_time"):
            network[key] = _distribution_from_dict(network[key])
        for key in ("food_names", "food_probabilities", "tray_options"):
            network[key] = tuple(network[key])
        raw["service_network"] = ServiceNetwork(**network)

    if "validation" in raw:
        raw["validation"] = ValidationConfig(**raw["validation"])
    if "custom_scenarios" in raw:
        specs = raw["custom_scenarios"]
        raw["custom_scenarios"] = tuple(ScenarioSpec(**spec) for spec in specs)

    return SimulationConfig(**raw)


def load_config(path: Path | None) -> SimulationConfig:
    """Načte konfiguraci z JSON (nebo výchozí, když `path` je None) a zkontroluje ji."""
    if path is None:
        config = SimulationConfig()
    else:
        config = config_from_dict(json.loads(path.read_text(encoding="utf-8")))
    config.validate()

    return config


def _deep_merge(base: dict, changes: dict) -> dict:
    """Sloučí slovníky do hloubky; ostatní hodnoty ze `changes` nahradí původní."""
    merged = dict(base)

    for key, value in changes.items():
        both_dicts = isinstance(value, dict) and isinstance(merged.get(key), dict)
        merged[key] = _deep_merge(merged[key], value) if both_dicts else value

    return merged


def apply_overrides(config: SimulationConfig, overrides: dict) -> SimulationConfig:
    """Konfigurace s přepisy scénáře (např. 5 vln místo 3); znovu se validuje."""
    if not overrides:
        return config

    if {"replications", "seed", "custom_scenarios"} & set(overrides):
        raise ValueError(
            "Přepisy scénáře nesmí měnit replications, seed ani custom_scenarios.")

    try:
        result = config_from_dict(_deep_merge(asdict(config), overrides))
    except TypeError as error:
        raise ValueError(f"Neplatné přepisy konfigurace: {error}") from error

    result.validate()

    return result


# === 4. Scénář ===

@dataclass(frozen=True)
class Scenario:
    """Jedna zkoušená varianta menzy (kolik pokladen, pultů, jak se chovají lidé)."""
    name: str
    family: str
    cashiers: int
    line_places: int
    balk_limit: int | None
    # "staggered" = rozložená výuka, "simultaneous" = všichni naráz.
    wave_pattern: str = "staggered"
    self_checkouts: int = 0
    demand_factor: float = 1.0           # násobek počtu příchozích
    payment_factor: float = 1.0          # násobek doby platby
    line_factor: float = 1.0             # násobek doby u pultu
    random_waves: bool = False           # vlny se náhodně vynechávají
    tray_stations: int = 1
    rail_capacity: int | None = None
    pass_through: bool = False
    # Dvojice (A, B) pro párové porovnání B - A; None = scénář se nepáruje.
    compare: tuple[str, str] | None = None
    # Přepisy konfigurace jen pro tento scénář (viz ScenarioSpec); prázdné = beze změny.
    config_overrides: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Zkontroluje scénář hned po vytvoření, ať neexistují neplatné varianty."""
        rail = self.rail_capacity
        if rail is not None and (not isinstance(rail, int) or rail < 1):
            raise ValueError("Kapacita L-linky scénáře musí být kladná nebo null.")

        capacity_message = (
            "Scénář vyžaduje kladnou kapacitu linky a alespoň jednu pokladnu.")
        counts = (self.cashiers, self.self_checkouts, self.line_places)
        if any(not isinstance(n, int) for n in counts):
            raise ValueError(capacity_message)

        no_cashier = self.cashiers + self.self_checkouts < 1
        any_negative = self.cashiers < 0 or self.self_checkouts < 0
        if any_negative or no_cashier or self.line_places < 1:
            raise ValueError(capacity_message)

        limit = self.balk_limit
        if limit is not None and (not isinstance(limit, int) or limit < 0):
            raise ValueError("Neplatný práh odmítnutí scénáře.")

        if self.wave_pattern not in {"staggered", "simultaneous"}:
            raise ValueError("Neznámý způsob rozložení vln.")

        factors = (self.demand_factor, self.payment_factor, self.line_factor)
        if any(not math.isfinite(x) or x <= 0 for x in factors):
            raise ValueError("Násobitele scénáře musí být kladné a konečné.")

        if not isinstance(self.tray_stations, int) or self.tray_stations < 1:
            raise ValueError(
                "Počet samostatných míst na tácy musí být kladné celé číslo.")
