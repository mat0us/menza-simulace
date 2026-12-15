"""Rozdělení pravděpodobnosti dob obsluhy a příchodů (čas v minutách).

V konfiguraci se zapisují jako `{"kind": "uniform", "parameters": [0.4, 0.8]}`.
Druhy a význam parametrů:
  constant     [hodnota]
  uniform      [od, do]
  exponential  [střední hodnota]
  lognormal    [aritmetický průměr, variační koeficient]
  empirical    [pozorované hodnoty...]   (losuje se přímo z naměřeného vzorku)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


# Druhy rozdělení, které mají konečnou horní mez (největší parametr).
_BOUNDED = {"constant", "uniform", "empirical"}


@dataclass(frozen=True)
class Distribution:
    """Rozdělení zadané druhem (`kind`) a parametry."""

    kind: str
    parameters: tuple[float, ...]

    def validate(self) -> None:
        """Zkontroluje, že parametry jsou konečné, nezáporné a sedí k druhu."""
        p = self.parameters
        if not p or not all(math.isfinite(x) and x >= 0 for x in p):
            raise ValueError("Parametry rozdělení musí být konečné a nezáporné.")

        valid = {
            "constant": len(p) == 1,
            "uniform": len(p) == 2 and p[0] <= p[1],
            "exponential": len(p) == 1 and p[0] > 0,
            "lognormal": len(p) == 2 and p[0] > 0 and p[1] > 0,
            "empirical": True,
        }
        if not valid.get(self.kind, False):
            raise ValueError(f"Neplatné rozdělení: {self}")

    def sample(self, rng: np.random.Generator, size: int) -> np.ndarray:
        """`size` náhodných hodnot z tohoto rozdělení."""
        p = self.parameters
        if self.kind == "constant":
            return np.full(size, p[0], dtype=float)
        if self.kind == "uniform":
            return rng.uniform(*p, size=size)
        if self.kind == "exponential":
            return rng.exponential(p[0], size=size)
        if self.kind == "lognormal":
            mean, variation = p
            sigma = math.sqrt(math.log1p(variation ** 2))
            return rng.lognormal(math.log(mean) - sigma**2 / 2, sigma, size)
        if self.kind == "empirical":
            return rng.choice(p, size=size)
        raise ValueError(self.kind)

    def upper_bound(self) -> float:
        """Největší možná hodnota (u neomezených rozdělení nekonečno)."""
        return max(self.parameters) if self.kind in _BOUNDED else math.inf
