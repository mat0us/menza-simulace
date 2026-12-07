"""Nezávislé teoretické ověření modelu pokladen proti M/M/c (Erlang C)."""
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


def erlang_c_wait(arrival_rate: float, service_rate: float, servers: int) -> float:
    """Erlang C: E[Wq] = P(čekání)/(c*mu-lambda), pouze pro rho < 1."""
    if servers < 1 or arrival_rate < 0 or service_rate <= 0 or arrival_rate >= servers * service_rate:
        raise ValueError("M/M/c vyžaduje c>=1, lambda>=0, mu>0 a lambda<c*mu.")
    offered = arrival_rate / service_rate
    rho = offered / servers
    terms = [1.0]
    for k in range(1, servers + 1):
        terms.append(terms[-1] * offered / k)
    tail = terms[-1] / (1 - rho)
    probability_wait = tail / (math.fsum(terms[:-1]) + tail)
    return probability_wait / (servers * service_rate - arrival_rate)


def validate_mmc(config: SimulationConfig, output: Path) -> bool:
    v = config.validation
    results = []
    for servers in v.servers:
        arrival_rate = v.utilization * servers / v.service_mean
        expected = erlang_c_wait(arrival_rate, 1 / v.service_mean, servers)
        scenario = Scenario("mmc", "validation", servers, 1, None)
        horizon = v.warmup + v.duration
        waits, utilizations = [], []
        for replication in range(v.replications):
            rng_a = random_stream(v.seed + replication, servers, 0)
            rng_s = random_stream(v.seed + replication, servers, 1)
            entries = []
            at = 0.0
            while True:
                at += float(rng_a.exponential(1 / arrival_rate))
                if at >= horizon:
                    break
                entries.append(CustomerInput(f"mmc_{len(entries)}", "mmc", at, 0.0,
                                             float(rng_s.exponential(v.service_mean)), 0.0))
            records = CanteenModel(scenario).run(entries, horizon)
            metrics = summarize_run(records, replace(config, horizon=horizon), scenario, v.warmup)
            waits.append(metrics["mean_checkout_wait"])
            utilizations.append(metrics["checkout_utilization"])
        ci = confidence_interval(waits, config.confidence)
        standard_error = float(np.std(waits, ddof=1) / math.sqrt(v.replications))
        tolerance = max(v.relative_tolerance * expected, v.standard_error_multiplier * standard_error)
        passed = abs(ci["mean"] - expected) <= tolerance
        results.append({"servers": servers, "theory_wait": expected, "simulation_wait": ci["mean"],
                        "ci_low": ci["low"], "ci_high": ci["high"], "relative_error": (ci["mean"] - expected) / expected,
                        "theory_utilization": v.utilization, "simulation_utilization": float(np.mean(utilizations)),
                        "tolerance": tolerance, "passed": passed})
        print(f"M/M/{servers}: teorie {expected:.4f}, simulace {ci['mean']:.4f}, {'OK' if passed else 'CHYBA'}", flush=True)
    write_csv(output / "overeni_mmc.csv", results)
    text = ["# Ověření M/M/c", "", "Použit je stejný model pokladen jako v hlavních experimentech. "
            "Linka má nulovou dobu obsluhy, příchody jsou Poissonovy, doby platby exponenciální, odmítání vypnuté.", "",
            f"Zahřívání {v.warmup:g} min, měření {v.duration:g} min, {v.replications} nezávislých opakování; "
            "čekání se měří pro osoby příchozí v měřicím okně a obsluha se dokončí i po jeho konci.", "",
            f"Kontrolní tolerance byla předem stanovena na maximum z {v.relative_tolerance:.0%} teoretického čekání "
            f"a {v.standard_error_multiplier:g} standardních chyb průměru. Samotný 95% interval nemusí teorii "
            "obsáhnout v každém opakovaném experimentu.", "",
            "| Model | Teorie [min] | Simulace [min] | 95% interval | Relativní chyba | Ověření |",
            "|---|---:|---:|---|---:|---|"]
    for row in results:
        text.append(f"| M/M/{row['servers']} | {row['theory_wait']:.5f} | {row['simulation_wait']:.5f} | "
                    f"[{row['ci_low']:.5f}; {row['ci_high']:.5f}] | {row['relative_error']:.2%} | "
                    f"{'OK' if row['passed'] else 'CHYBA'} |")
    (output / "OVERENI.md").write_text("\n".join(text) + "\n", encoding="utf-8")
    return all(row["passed"] for row in results)
