"""Náhodné vstupy oddělené od průběhu obsluhy: konfigurace + scénář + seed -> seznam strávníků."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import Scenario, SimulationConfig


@dataclass(frozen=True)
class CustomerInput:
    customer_id: str
    source: str
    arrival: float
    line_duration: float
    payment_duration: float
    self_payment_duration: float
    food_index: int = 0
    takes_salad: bool = False
    takes_drink: bool = False
    tray_duration: float = 0.0
    salad_duration: float = 0.0
    drink_duration: float = 0.0


def random_stream(seed: int, *keys: int) -> np.random.Generator:
    """Oddělené proudy: odmítnutí ani jiný počet pokladen neposouvají RNG."""
    return np.random.default_rng(np.random.SeedSequence([seed, *keys]))


def generate_inputs(config: SimulationConfig, scenario: Scenario, seed: int) -> tuple[list[CustomerInput], int]:
    # Ověření platí i pro přímé volání mimo CLI: po zavření nesmí vznikat vstupy.
    config.validate()
    customers: list[CustomerInput] = []
    active_waves = 0

    def add_group(source: str, arrivals: np.ndarray, keys: tuple[int, int]) -> None:
        n = len(arrivals)
        line = config.line_time.sample(random_stream(seed, *keys, 10), n) * scenario.line_factor
        regular = config.payment_time.sample(random_stream(seed, *keys, 11), n) * scenario.payment_factor
        self_service = config.self_payment_time.sample(random_stream(seed, *keys, 12), n) * scenario.payment_factor
        network = config.service_network
        food = random_stream(seed, *keys, 20).choice(len(network.food_names), n, p=network.food_probabilities) if network else np.zeros(n, int)
        salads = random_stream(seed, *keys, 21).random(n) < network.salad_probability if network else np.zeros(n, bool)
        drinks = random_stream(seed, *keys, 22).random(n) < network.drink_probability if network else np.zeros(n, bool)
        tray = network.tray_time.sample(random_stream(seed, *keys, 23), n) if network else np.zeros(n)
        salad = network.salad_time.sample(random_stream(seed, *keys, 24), n) if network else np.zeros(n)
        drink = network.drink_time.sample(random_stream(seed, *keys, 25), n) if network else np.zeros(n)
        customers.extend(CustomerInput(f"{source}_{i:06d}", source, float(at), float(line[i]), float(regular[i]),
                         float(self_service[i]), int(food[i]), bool(salads[i]), bool(drinks[i]),
                         float(tray[i]), float(salad[i]), float(drink[i])) for i, at in enumerate(arrivals))

    for index, (wave, mean_size) in enumerate(zip(config.waves, config.wave_means)):
        attends = random_stream(seed, 1, index, 0).random() < wave.attendance_probability
        if scenario.random_waves and not attends:
            continue
        n = int(random_stream(seed, 1, index, 1).poisson(mean_size * scenario.demand_factor))
        delay = config.wave_delay.sample(random_stream(seed, 1, index, 2), 1)[0]
        spread = config.individual_spread.sample(random_stream(seed, 1, index, 3), n)
        nominal = wave.end_minute if scenario.wave_pattern == "staggered" else config.simultaneous_minute
        original = wave.end_minute + delay + spread
        eligible = (original >= config.arrival_start) & (original < config.horizon)
        active_waves += int(np.any(eligible))
        # Vytvoříme i doby obsluhy před filtrováním, aby identita osoby zůstala
        # stabilní při změně horizontu (špička / celá otevírací doba).
        first = len(customers)
        add_group(f"wave{index}", nominal + delay + spread, (1, index))
        customers[first:] = [entry for entry, keep in zip(customers[first:], eligible) if keep]

    start = 0.0
    for index, period in enumerate(config.background_periods):
        rng = random_stream(seed, 2, index, 0)
        rate = period.rate_per_minute * scenario.demand_factor
        arrivals: list[float] = []
        at = start
        if rate > 0:
            while True:
                at += float(rng.exponential(1 / rate))
                if at >= period.end_minute:
                    break
                arrivals.append(at)
        add_group(f"background{index}", np.asarray(arrivals), (2, index))
        start = period.end_minute
    customers.sort(key=lambda customer: (customer.arrival, customer.customer_id))
    return customers, active_waves
