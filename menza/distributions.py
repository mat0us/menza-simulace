"""Rozdělení pravděpodobnosti (čas v minutách) a jejich registr.

Nové rozdělení = jedna funkce s dekorátorem `@distribution(...)` níže; `Distribution`,
validace konfigurace i načítání JSON se nemění (viz docs/PRACOVNI_POSTUP.md).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

import numpy as np


@dataclass(frozen=True)
class DistributionSpec:
    sample: Callable[[tuple[float, ...], np.random.Generator, int], np.ndarray]
    valid: Callable[[tuple[float, ...]], bool]   # kontrola počtu a vztahů parametrů
    upper_bound: Callable[[tuple[float, ...]], float]


DISTRIBUTIONS: dict[str, DistributionSpec] = {}


def distribution(name: str, *, valid: Callable[[tuple[float, ...]], bool],
                 upper_bound: Callable[[tuple[float, ...]], float] = lambda p: math.inf):
    """Zaregistruje funkci `sample(parameters, rng, size)` pod názvem `name` (hodnota `kind` v JSON)."""
    def register(sample):
        DISTRIBUTIONS[name] = DistributionSpec(sample, valid, upper_bound)
        return sample
    return register


@distribution("constant", valid=lambda p: len(p) == 1, upper_bound=max)
def _constant(p, rng, size):
    return np.full(size, p[0], dtype=float)


@distribution("uniform", valid=lambda p: len(p) == 2 and p[0] <= p[-1], upper_bound=max)
def _uniform(p, rng, size):
    return rng.uniform(*p, size=size)


@distribution("exponential", valid=lambda p: len(p) == 1 and p[0] > 0)
def _exponential(p, rng, size):
    return rng.exponential(p[0], size=size)


@distribution("lognormal", valid=lambda p: len(p) == 2 and p[0] > 0 and p[-1] > 0)
def _lognormal(p, rng, size):
    # Parametry: aritmetický průměr a variační koeficient.
    sigma = math.sqrt(math.log1p(p[1] ** 2))
    return rng.lognormal(math.log(p[0]) - sigma**2 / 2, sigma, size)


@distribution("empirical", valid=lambda p: len(p) >= 1, upper_bound=max)
def _empirical(p, rng, size):
    # Parametry: jednotlivé pozorované hodnoty.
    return rng.choice(p, size=size)


@dataclass(frozen=True)
class Distribution:
    """Rozdělení zadané názvem (`kind`) a parametry; význam parametrů určuje funkce v registru."""

    kind: str
    parameters: tuple[float, ...]

    def validate(self) -> None:
        p = self.parameters
        if not p or not all(math.isfinite(x) and x >= 0 for x in p):
            raise ValueError("Parametry rozdělení musí být konečné a nezáporné.")
        spec = DISTRIBUTIONS.get(self.kind)
        if spec is None or not spec.valid(p):
            raise ValueError(f"Neplatné rozdělení: {self}")

    def sample(self, rng: np.random.Generator, size: int) -> np.ndarray:
        if self.kind not in DISTRIBUTIONS:
            raise ValueError(self.kind)
        return DISTRIBUTIONS[self.kind].sample(self.parameters, rng, size)

    def upper_bound(self) -> float:
        spec = DISTRIBUTIONS.get(self.kind)
        return spec.upper_bound(self.parameters) if spec else math.inf
