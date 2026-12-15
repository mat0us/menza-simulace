"""Nezávislé teoretické ověření modelu pokladen proti M/M/c (Erlang C).

Jak ověřit, že model není špatně napsaný? Pokladny zjednodušíme na případ, který
má vzorec: Poissonovy příchody, exponenciální doby platby, žádná linka a žádné
odmítání. Vzorec pak řekne, jaké čekání vyjde; simulace se musí trefit.

Jak číst tento soubor (od shora dolů):
  1. erlang_c_wait   teoretické čekání ze vzorce
  2. Simulace        jeden den zjednodušeného modelu a jedna sada pokladen
  3. validate_mmc    všechny počty pokladen, tabulka a zpráva OVERENI.md
"""
from __future__ import annotations

import math
from dataclasses import replace
from pathlib import Path

import numpy as np

from .config import Scenario, SimulationConfig
from .inputs import CustomerInput, random_stream
from .metrics import confidence_interval, summarize_run
from .model import CanteenModel
from .outputs import write_csv


# === 1. Teorie ===

def erlang_c_wait(arrival_rate: float, service_rate: float, servers: int) -> float:
    """Erlang C: E[Wq] = P(čekání)/(c*mu-lambda), pouze pro rho < 1."""
    if (servers < 1 or arrival_rate < 0 or service_rate <= 0
            or arrival_rate >= servers * service_rate):
        raise ValueError("M/M/c vyžaduje c>=1, lambda>=0, mu>0 a lambda<c*mu.")

    offered = arrival_rate / service_rate
    rho = offered / servers
    terms = [1.0]
    for k in range(1, servers + 1):
        terms.append(terms[-1] * offered / k)

    tail = terms[-1] / (1 - rho)
    probability_wait = tail / (math.fsum(terms[:-1]) + tail)

    return probability_wait / (servers * service_rate - arrival_rate)


# === 2. Simulace ===

def _mmc_customers(
    config: SimulationConfig, servers: int, replication: int,
    arrival_rate: float, horizon: float,
) -> list[CustomerInput]:
    """Strávníci jednoho dne: Poissonovy příchody a exponenciální doby platby."""
    settings = config.validation
    arrival_stream = random_stream(settings.seed + replication, servers, 0)
    service_stream = random_stream(settings.seed + replication, servers, 1)

    entries: list[CustomerInput] = []
    at = 0.0
    while True:
        at += float(arrival_stream.exponential(1 / arrival_rate))
        if at >= horizon:
            return entries

        service = float(service_stream.exponential(settings.service_mean))
        entries.append(CustomerInput(
            f"mmc_{len(entries)}", "mmc", at, 0.0, service, 0.0))


def _check_servers(config: SimulationConfig, servers: int) -> dict:
    """Simuluje M/M/`servers` a porovná čekání na pokladnu s teorií."""
    settings = config.validation
    arrival_rate = settings.utilization * servers / settings.service_mean
    expected = erlang_c_wait(arrival_rate, 1 / settings.service_mean, servers)
    scenario = Scenario("mmc", "validation", servers, 1, None)
    horizon = settings.warmup + settings.duration

    waits, utilizations = [], []
    for replication in range(settings.replications):
        entries = _mmc_customers(config, servers, replication, arrival_rate, horizon)
        records = CanteenModel(scenario).run(entries, horizon)
        metrics = summarize_run(
            records, replace(config, horizon=horizon), scenario, settings.warmup)
        waits.append(metrics["mean_checkout_wait"])
        utilizations.append(metrics["checkout_utilization"])

    interval = confidence_interval(waits, config.confidence)

    # Test prochází, když se simulace trefí do tolerance: buď relativní, nebo
    # několik standardních chyb průměru (podle toho, co je větší).
    standard_error = float(np.std(waits, ddof=1) / math.sqrt(settings.replications))
    tolerance = max(settings.relative_tolerance * expected,
                    settings.standard_error_multiplier * standard_error)
    passed = abs(interval["mean"] - expected) <= tolerance

    return {
        "servers": servers, "theory_wait": expected,
        "simulation_wait": interval["mean"],
        "ci_low": interval["low"], "ci_high": interval["high"],
        "relative_error": (interval["mean"] - expected) / expected,
        "theory_utilization": settings.utilization,
        "simulation_utilization": float(np.mean(utilizations)),
        "tolerance": tolerance, "passed": passed,
    }


# === 3. Ověření a zpráva ===

def _report_text(config: SimulationConfig, results: list[dict]) -> str:
    """Text `OVERENI.md`: popis pokusu a tabulka výsledků."""
    settings = config.validation
    lines = [
        "# Ověření M/M/c", "",
        "Použit je stejný model pokladen jako v hlavních experimentech. "
        "Linka má nulovou dobu obsluhy, příchody jsou Poissonovy, doby platby "
        "exponenciální, odmítání vypnuté.", "",
        f"Zahřívání {settings.warmup:g} min, měření {settings.duration:g} min, "
        f"{settings.replications} nezávislých opakování; "
        "čekání se měří pro osoby příchozí v měřicím okně a obsluha se dokončí "
        "i po jeho konci.", "",
        f"Kontrolní tolerance byla předem stanovena na maximum z "
        f"{settings.relative_tolerance:.0%} teoretického čekání "
        f"a {settings.standard_error_multiplier:g} standardních chyb průměru. "
        "Samotný 95% interval nemusí teorii obsáhnout v každém opakovaném "
        "experimentu.", "",
        "| Model | Teorie [min] | Simulace [min] | 95% interval | Relativní chyba "
        "| Ověření |",
        "|---|---:|---:|---|---:|---|",
    ]
    for row in results:
        verdict = "OK" if row["passed"] else "CHYBA"
        lines.append(
            f"| M/M/{row['servers']} | {row['theory_wait']:.5f} "
            f"| {row['simulation_wait']:.5f} "
            f"| [{row['ci_low']:.5f}; {row['ci_high']:.5f}] "
            f"| {row['relative_error']:.2%} | {verdict} |")

    return "\n".join(lines) + "\n"


def validate_mmc(config: SimulationConfig, output: Path) -> bool:
    """Ověří model proti M/M/c pro všechny počty pokladen; zapíše CSV a zprávu."""
    results = []

    for servers in config.validation.servers:
        row = _check_servers(config, servers)
        results.append(row)

        verdict = "OK" if row["passed"] else "CHYBA"
        print(f"M/M/{servers}: teorie {row['theory_wait']:.4f}, "
              f"simulace {row['simulation_wait']:.4f}, {verdict}", flush=True)

    write_csv(output / "overeni_mmc.csv", results)
    (output / "OVERENI.md").write_text(
        _report_text(config, results), encoding="utf-8")

    return all(row["passed"] for row in results)
