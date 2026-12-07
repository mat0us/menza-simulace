"""Datový kontrakt simulace -> vizualizace (`vysledky/prubehy.json`, schéma verze 1).

Producent kontraktu leží na straně simulace; `viz/` kontrakt jen čte a model nezná.
Popis polí a pravidla: docs/ARCHITEKTURA.md, kap. 3. Časy jsou celá čísla v setinách minuty
(zaokrouhleno dolů); chybějící událost je `null`.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict
from itertools import product

from .config import Scenario, SimulationConfig
from .inputs import generate_inputs
from .metrics import summarize_run
from .model import CanteenModel
from .outputs import source_sha256

SCHEMA_VERSION = 1
UPSTREAM_COLUMNS = ["arrival", "line_start", "line_end", "food_index", "tray_end", "food_start", "food_end",
                    "salad_start", "salad_end", "drink_start", "drink_end", "tray_id"]
PAYMENT_COLUMNS = ["checkout_wait", "checkout_duration", "checkout_index"]
WAIT_PART_COLUMNS = ["tray", "food", "salad", "drink", "checkout"]


def build_contract(base: SimulationConfig) -> dict:
    """Spustí první seed pro každou kombinaci den × pokladny × vzor × odmítání × tácy a vrátí kontrakt."""
    network = base.service_network
    choices = [(str(c), c, 0) for c in base.cashier_options]
    choices.append(("3s", 3, 1))   # tři pokladny + jedna samoobslužná
    contract = {
        "schema_version": SCHEMA_VERSION,
        "data_status": base.data_status,
        "provenance": {"code_sha256": source_sha256(), "seed": base.seed,
                       "config_sha256": hashlib.sha256(json.dumps(asdict(base), sort_keys=True, default=list,
                                                                  ensure_ascii=False).encode()).hexdigest()},
        "meta": {
            "seed": base.seed, "peak_horizon": base.horizon, "arrival_start": base.arrival_start,
            "demand_note": base.population_demand.assumption_note if base.population_demand else base.data_status,
            "population_source": base.population_demand.source_url if base.population_demand else "",
            "population_studies": sum(base.population_demand.full_time_studies.values()) if base.population_demand else None,
            "default_day": base.operating_day,
            "opening_hours": {p.key: {"label": p.label, "open": p.open_minute, "close": p.close_minute}
                              for p in base.opening_hours},
            "hours_source": base.opening_hours_source, "hours_checked": base.opening_hours_checked,
            "line_places": base.line_places, "balk_limit": base.balk_limit,
            "default_trays": base.tray_stations, "tray_options": list(network.tray_options),
            "food_names": list(network.food_names), "network_note": network.assumption_note,
            "salad_places": network.salad_places, "drink_places": network.drink_places,
        },
        "time_unit": "centiminute",
        "upstream_columns": UPSTREAM_COLUMNS,
        "payment_columns": PAYMENT_COLUMNS,
        "wait_part_columns": WAIT_PART_COLUMNS,
        "upstreams": {}, "scenarios": {},
    }
    for period, (choice, cashiers, self_checkouts), pattern, balk, trays in product(
            base.opening_hours, choices, ("staggered", "simultaneous"), (True, False), network.tray_options):
        config = base.for_day(period.key, full_day=True)
        key = f"{period.key}:{choice}_{pattern}_{int(balk)}_t{trays}"
        scenario = Scenario(key, "visualization", cashiers, config.line_places,
                            config.balk_limit if balk else None,
                            wave_pattern=pattern, self_checkouts=self_checkouts, tray_stations=trays,
                            rail_capacity=config.rail_capacity, pass_through=config.pass_through)
        entries, _ = generate_inputs(config, scenario, config.seed)
        records = CanteenModel(scenario, config.arrival_start, config.service_network).run(entries, config.horizon)
        metrics = summarize_run(records, config, scenario)
        checkouts = [f"cashier_{i + 1}" for i in range(cashiers)]
        checkouts += [f"self_{i + 1}" for i in range(self_checkouts)]
        # Místo v L-liště se uvolní za posledním pultem, takže časy upstream části jsou pro všech
        # 6 variant pokladen totožné. Sdílíme je místo šestinásobného uložení.
        q = lambda value: None if value is None else math.floor(value * 100)
        upstream, payments, packed = [], [], []
        for r in records:
            if r.status == "balked":
                upstream.append([q(r.arrival)])
                packed.append([q(r.arrival) / 100])
                continue
            upstream.append([q(r.arrival), q(r.line_start), q(r.line_end), r.food_index,
                             q(r.tray_end), q(r.food_start), q(r.food_end), q(r.salad_start),
                             q(r.salad_end), q(r.drink_start), q(r.drink_end), r.tray_id])
            ci = checkouts.index(r.checkout_id)
            payments.append([q(r.checkout_start) - q(r.line_end), q(r.departure) - q(r.checkout_start), ci])
            packed.append([q(v) / 100 for v in (r.arrival, r.line_start, r.line_end, r.checkout_start, r.departure)] + [ci, r.food_index])
        group_key = f"{period.key}:{pattern}_{int(balk)}_t{trays}"
        if group_key in contract["upstreams"]:
            assert contract["upstreams"][group_key] == upstream
        else:
            contract["upstreams"][group_key] = upstream
        end = math.ceil(max(config.horizon, max((r.departure or 0 for r in records), default=0)))
        contract["scenarios"][key] = {
            "upstream": group_key, "payments": payments, "cashiers": cashiers, "self_checkouts": self_checkouts,
            "tray_stations": trays,
            "wait_parts": [metrics["mean_" + stage + "_wait"] for stage in WAIT_PART_COLUMNS],
            "day": period.key, "horizon": config.horizon, "start": config.arrival_start, "end": end,
            "metrics": {"mean_wait": metrics["mean_wait"], "p95_wait": metrics["p95_wait"],
                        "served": metrics["served"], "balked": metrics["balked"]},
        }
        # Kontrola stavů přehrávání, včetně vyprázdnění a nulového času.
        assert all(config.arrival_start <= r[0] < period.duration for r in packed)
        assert all(r.line_start >= 0 for r in records if r.status == "served")
        for at in (config.arrival_start, -0.01, 0, 20, 30, 60, 100, end):
            arrived = [r for r in packed if r[0] <= at]
            lost = sum(len(r) == 1 for r in arrived)
            served = [r for r in arrived if len(r) > 1]
            states = [sum(r[a] <= at < r[b] for r in served) for a, b in ((0, 1), (1, 2), (2, 3), (3, 4))]
            done = sum(r[4] <= at for r in served)
            assert sum(states) + done + lost == len(arrived)
            # V samoobsluze je obsluha i několik samostatných mezifront.
            assert states[3] <= cashiers + self_checkouts
    return contract


def check_contract(contract: dict) -> None:
    """Strukturální kontrola kontraktu (bez knihovny jsonschema): klíče, typy, odkazy a šířky řádků."""
    if contract.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("Nepodporovaná verze kontraktu.")
    for key in ("data_status", "provenance", "meta", "time_unit", "upstream_columns", "payment_columns",
                "wait_part_columns", "upstreams", "scenarios"):
        if key not in contract:
            raise ValueError(f"Kontrakt nemá klíč {key}.")
    if contract["time_unit"] != "centiminute":
        raise ValueError("Neznámá časová jednotka.")
    for name, rows in contract["upstreams"].items():
        for row in rows:
            if len(row) not in (1, len(contract["upstream_columns"])):
                raise ValueError(f"Upstream {name}: řádek má {len(row)} sloupců.")
            if not all(v is None or isinstance(v, int) for v in row):
                raise ValueError(f"Upstream {name}: časy musí být celé počty setin minuty.")
    for key, scenario in contract["scenarios"].items():
        if scenario["upstream"] not in contract["upstreams"]:
            raise ValueError(f"Scénář {key} odkazuje na neexistující upstream.")
        served = sum(len(row) > 1 for row in contract["upstreams"][scenario["upstream"]])
        if len(scenario["payments"]) != served:
            raise ValueError(f"Scénář {key}: počet plateb neodpovídá počtu obsloužených.")
        if any(len(row) != len(contract["payment_columns"]) for row in scenario["payments"]):
            raise ValueError(f"Scénář {key}: řádek platby má špatnou šířku.")
        if len(scenario["wait_parts"]) != len(contract["wait_part_columns"]):
            raise ValueError(f"Scénář {key}: wait_parts nemá všechny sloupce.")
        if scenario["metrics"]["served"] != served:
            raise ValueError(f"Scénář {key}: metrika served neodpovídá počtu obsloužených.")
