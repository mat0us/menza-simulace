"""Rozdělení pravděpodobnosti (čas v minutách) a jejich registr.

Doba obsluhy není u každého stejná; losuje se z rozdělení zadaného v konfiguraci
jako `{"kind": "uniform", "parameters": [0.4, 0.8]}`. Tady je seznam podporovaných
druhů a to, jak se z nich losuje.

Nové rozdělení = jedna funkce s dekorátorem `@distribution(...)` níže; `Distribution`,
validace konfigurace i načítání JSON se nemění (viz docs/PRACOVNI_POSTUP.md).

Jak číst tento soubor (od shora dolů):
  1. Registr           `DistributionSpec` a dekorátor `@distribution`
  2. Druhy rozdělení   konstantní, rovnoměrné, exponenciální, lognormální, empirické
  3. Distribution      hodnota, kterou drží konfigurace: druh + parametry
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

import numpy as np


# === 1. Registr ===

@dataclass(frozen=True)
class DistributionSpec:
    """Jak se druh rozdělení losuje, kontroluje a omezuje shora."""
    sample: Callable[[tuple[float, ...], np.random.Generator, int], np.ndarray]
    valid: Callable[[tuple[float, ...]], bool]   # kontrola počtu a vztahů parametrů
    upper_bound: Callable[[tuple[float, ...]], float]


DISTRIBUTIONS: dict[str, DistributionSpec] = {}


def _unbounded(parameters: tuple[float, ...]) -> float:
    """Horní mez rozdělení bez omezení shora."""
    return math.inf


def distribution(
    name: str, *, valid: Callable[[tuple[float, ...]], bool],
    upper_bound: Callable[[tuple[float, ...]], float] = _unbounded,
):
    """Zaregistruje funkci `sample(parameters, rng, size)` pod názvem `name`."""
    def register(sample):
        DISTRIBUTIONS[name] = DistributionSpec(sample, valid, upper_bound)

        return sample

    return register


# === 2. Druhy rozdělení ===

@distribution("constant", valid=lambda p: len(p) == 1, upper_bound=max)
def _constant(parameters, rng, size):
    return np.full(size, parameters[0], dtype=float)


@distribution("uniform", valid=lambda p: len(p) == 2 and p[0] <= p[-1], upper_bound=max)
def _uniform(parameters, rng, size):
    return rng.uniform(*parameters, size=size)


@distribution("exponential", valid=lambda p: len(p) == 1 and p[0] > 0)
def _exponential(parameters, rng, size):
    return rng.exponential(parameters[0], size=size)


@distribution("lognormal", valid=lambda p: len(p) == 2 and p[0] > 0 and p[-1] > 0)
def _lognormal(parameters, rng, size):
    # Parametry: aritmetický průměr a variační koeficient.
    mean, variation = parameters[0], parameters[1]
    sigma = math.sqrt(math.log1p(variation ** 2))

    return rng.lognormal(math.log(mean) - sigma**2 / 2, sigma, size)


@distribution("empirical", valid=lambda p: len(p) >= 1, upper_bound=max)
def _empirical(parameters, rng, size):
    # Parametry: jednotlivé pozorované hodnoty.
    return rng.choice(parameters, size=size)


# === 3. Distribution ===

@dataclass(frozen=True)
class Distribution:
    """Rozdělení zadané druhem (`kind`) a parametry; jejich význam určuje registr."""

    kind: str
    parameters: tuple[float, ...]

    def validate(self) -> None:
        """Zkontroluje, že parametry jsou konečné, nezáporné a druh je znám."""
        parameters = self.parameters
        if not parameters or not all(
                math.isfinite(x) and x >= 0 for x in parameters):
            raise ValueError("Parametry rozdělení musí být konečné a nezáporné.")

        spec = DISTRIBUTIONS.get(self.kind)
        if spec is None or not spec.valid(parameters):
            raise ValueError(f"Neplatné rozdělení: {self}")

    def sample(self, rng: np.random.Generator, size: int) -> np.ndarray:
        """`size` náhodných hodnot z tohoto rozdělení."""
        if self.kind not in DISTRIBUTIONS:
            raise ValueError(self.kind)

        return DISTRIBUTIONS[self.kind].sample(self.parameters, rng, size)

    def upper_bound(self) -> float:
        """Největší možná hodnota (pro neznámý druh a rozdělení bez mezi nekonečno)."""
        spec = DISTRIBUTIONS.get(self.kind)

        return spec.upper_bound(self.parameters) if spec else math.inf
