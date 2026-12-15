"""Náhodné vstupy: konfigurace + scénář + seed -> seznam strávníků.

Tady se jen rozhodne, kdo přijde, kdy a jak dlouho mu co potrvá; samotnou obsluhu
řeší až `model.py`. Díky tomu dostanou všechny scénáře ve stejném dni stejné lidi
(společná náhodná čísla).

Jak číst tento soubor (od shora dolů):
  1. CustomerInput      jeden strávník (kdy přijde, jak dlouho co potrvá)
  2. random_stream      oddělené proudy náhodných čísel
  3. generate_inputs    hlavní funkce: vlny po výuce + průběžné příchody
  4. Pomocné funkce     vytvoření skupiny lidí a příchody pozadí
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import Scenario, SimulationConfig


# === 1. Strávník ===

@dataclass(frozen=True)
class CustomerInput:
    """Jeden strávník: kdy přijde a jak dlouho ho co zdrží (zatím bez obsluhy)."""
    customer_id: str
    source: str                        # odkud přišel: "wave0", "background0", ...
    arrival: float                     # příchod [min od otevření]
    line_duration: float               # doba u pultů celkem
    payment_duration: float            # platba u pokladny
    self_payment_duration: float       # platba u samoobslužné pokladny
    food_index: int = 0                # které jídlo si vybral
    takes_salad: bool = False
    takes_drink: bool = False
    tray_duration: float = 0.0
    salad_duration: float = 0.0
    drink_duration: float = 0.0


# === 2. Náhodné proudy ===

def random_stream(seed: int, *keys: int) -> np.random.Generator:
    """Oddělené proudy: odmítnutí ani jiný počet pokladen neposouvají RNG."""
    return np.random.default_rng(np.random.SeedSequence([seed, *keys]))


# === 3. Hlavní funkce ===

def generate_inputs(
    config: SimulationConfig, scenario: Scenario, seed: int,
) -> tuple[list[CustomerInput], int]:
    """Všichni strávníci jednoho dne seřazení podle příchodu + počet aktivních vln."""
    # Ověření platí i pro přímé volání mimo CLI: po zavření nesmí vznikat vstupy.
    config.validate()

    customers: list[CustomerInput] = []
    active_waves = 0

    # Vlny: lidé, kteří přijdou po skončení výuky.
    for index, (wave, mean_size) in enumerate(zip(config.waves, config.wave_means)):
        attendance_draw = random_stream(seed, 1, index, 0).random()
        attends = attendance_draw < wave.attendance_probability
        if scenario.random_waves and not attends:
            continue

        size = int(random_stream(seed, 1, index, 1).poisson(
            mean_size * scenario.demand_factor))
        delay = config.wave_delay.sample(random_stream(seed, 1, index, 2), 1)[0]
        spread = config.individual_spread.sample(random_stream(seed, 1, index, 3), size)

        # Scénář „naráz“ posune konec výuky na společný čas, ale kdo se do okna
        # příchodů vejde, se vybírá podle původního rozvrhu.
        nominal = wave.end_minute
        if scenario.wave_pattern != "staggered":
            nominal = config.simultaneous_minute
        original = wave.end_minute + delay + spread

        eligible = (original >= config.arrival_start) & (original < config.horizon)
        active_waves += int(np.any(eligible))

        # Skupinu vytvoříme celou a filtrujeme až potom, aby identita osoby zůstala
        # stabilní při změně horizontu (špička / celá otevírací doba).
        group = _make_group(config, scenario, seed, f"wave{index}",
                            nominal + delay + spread, (1, index))
        customers.extend(c for c, keep in zip(group, eligible) if keep)

    # Průběžní strávníci: příchody během dne mimo vlny.
    start = 0.0
    for index, period in enumerate(config.background_periods):
        rate = period.rate_per_minute * scenario.demand_factor
        arrivals = _background_arrivals(
            random_stream(seed, 2, index, 0), rate, start, period.end_minute)
        customers.extend(_make_group(config, scenario, seed, f"background{index}",
                                     np.asarray(arrivals), (2, index)))
        start = period.end_minute

    customers.sort(key=lambda customer: (customer.arrival, customer.customer_id))

    return customers, active_waves


# === 4. Pomocné funkce ===

def _make_group(
    config: SimulationConfig, scenario: Scenario, seed: int,
    source: str, arrivals: np.ndarray, keys: tuple[int, int],
) -> list[CustomerInput]:
    """Strávníci jedné skupiny s dobami obsluhy; každá veličina má svůj RNG proud."""
    count = len(arrivals)
    network = config.service_network

    # Doby u pultů a plateb; platí pro všechny, bez ohledu na síť výdeje.
    line = (config.line_time.sample(random_stream(seed, *keys, 10), count)
            * scenario.line_factor)
    regular = (config.payment_time.sample(random_stream(seed, *keys, 11), count)
               * scenario.payment_factor)
    self_service = (
        config.self_payment_time.sample(random_stream(seed, *keys, 12), count)
        * scenario.payment_factor)

    # Síť výdeje: jídlo, salát, pití a doby u nich. Bez sítě jsou samé nuly.
    if network:
        food = random_stream(seed, *keys, 20).choice(
            len(network.food_names), count, p=network.food_probabilities)
        salad_draws = random_stream(seed, *keys, 21).random(count)
        drink_draws = random_stream(seed, *keys, 22).random(count)
        salads = salad_draws < network.salad_probability
        drinks = drink_draws < network.drink_probability
        tray = network.tray_time.sample(random_stream(seed, *keys, 23), count)
        salad = network.salad_time.sample(random_stream(seed, *keys, 24), count)
        drink = network.drink_time.sample(random_stream(seed, *keys, 25), count)
    else:
        food = np.zeros(count, int)
        salads = np.zeros(count, bool)
        drinks = np.zeros(count, bool)
        tray = np.zeros(count)
        salad = np.zeros(count)
        drink = np.zeros(count)

    return [
        CustomerInput(
            customer_id=f"{source}_{i:06d}", source=source, arrival=float(at),
            line_duration=float(line[i]), payment_duration=float(regular[i]),
            self_payment_duration=float(self_service[i]), food_index=int(food[i]),
            takes_salad=bool(salads[i]), takes_drink=bool(drinks[i]),
            tray_duration=float(tray[i]), salad_duration=float(salad[i]),
            drink_duration=float(drink[i]))
        for i, at in enumerate(arrivals)
    ]


def _background_arrivals(
    rng: np.random.Generator, rate: float, start: float, end: float,
) -> list[float]:
    """Příchody s konstantní intenzitou (exponenciální mezery) mezi `start` a `end`."""
    arrivals: list[float] = []
    if rate <= 0:
        return arrivals

    at = start
    while True:
        at += float(rng.exponential(1 / rate))
        if at >= end:
            return arrivals
        arrivals.append(at)
