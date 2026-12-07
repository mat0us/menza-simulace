"""Import naměřených dob obsluhy (`data/obsluha*.csv`) do kalibrované konfigurace.

Model nikdy nečte CSV: tento krok soubor zvaliduje a zapíše novou konfiguraci s `Distribution("empirical", …)`
a záznamem původu (`provenance`) u každého parametru. Formát: docs/PRACOVNI_POSTUP.md, recept „reálná data“.
"""
from __future__ import annotations

import csv
import math
from dataclasses import asdict
from pathlib import Path

from .config import SimulationConfig, config_from_dict

MIN_OBSERVATIONS = 20          # doporučení z data/README.md: 20–30 pozorování na typ obsluhy
COLUMNS = ["datum", "anonymni_id", "typ_zdroje", "zacatek_obsluhy", "konec_obsluhy", "doba_sekundy", "poznamka"]

# typ_zdroje (prefix) -> parametr konfigurace; „food_*“ se sdružují do jediné `line_time` (model nemá dobu na jídlo).
SERVICE_PARAMETERS = {"tray": "service_network.tray_time", "food": "line_time", "salad": "service_network.salad_time",
                      "drink": "service_network.drink_time", "regular": "payment_time", "self": "self_payment_time"}
KNOWN_TYPES = {"tray_1", "salad", "drink", "regular", "self"} | {f"food_{i}" for i in range(1, 6)}


def group_of(source_type: str) -> str:
    return source_type.split("_")[0]


def read_service_times(path: Path) -> dict[str, list[float]]:
    """Načte a zvaliduje CSV; vrací doby v MINUTÁCH podle skupiny (tray, food, salad, drink, regular, self)."""
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != COLUMNS:
            raise ValueError(f"{path.name}: očekávané sloupce {COLUMNS}, nalezeno {reader.fieldnames}.")
        rows = list(reader)
    ids, groups = set(), {}
    for line, row in enumerate(rows, start=2):
        where = f"{path.name}, řádek {line}"
        if not row["datum"].strip() or not row["anonymni_id"].strip():
            raise ValueError(f"{where}: chybí datum nebo anonymní ID.")
        if (row["datum"], row["anonymni_id"], row["typ_zdroje"]) in ids:
            raise ValueError(f"{where}: duplicitní záznam.")
        ids.add((row["datum"], row["anonymni_id"], row["typ_zdroje"]))
        if row["typ_zdroje"] not in KNOWN_TYPES:
            raise ValueError(f"{where}: neznámý typ_zdroje {row['typ_zdroje']!r}; povolené: {sorted(KNOWN_TYPES)}.")
        try:
            seconds = float(row["doba_sekundy"])
        except ValueError:
            raise ValueError(f"{where}: doba_sekundy není číslo.") from None
        if not math.isfinite(seconds) or not 0 < seconds <= 1800:
            raise ValueError(f"{where}: doba_sekundy musí být v intervalu (0; 1800]; je {seconds}.")
        groups.setdefault(group_of(row["typ_zdroje"]), []).append(seconds / 60)
    return groups


def calibrate(config: SimulationConfig, csv_path: Path, source_label: str) -> SimulationConfig:
    """Vrátí konfiguraci, kde skupiny s dost pozorováními nahradí naměřené doby; ostatní zůstávají ilustrační."""
    groups = read_service_times(csv_path)
    raw = asdict(config)
    provenance = dict(raw.get("provenance") or {})
    for group, parameter in SERVICE_PARAMETERS.items():
        values = groups.get(group, [])
        if len(values) < MIN_OBSERVATIONS:
            provenance[parameter] = {"status": "illustrative",
                                     "note": f"{len(values)} pozorování < {MIN_OBSERVATIONS}" if values else "žádná data"}
            continue
        target = raw["service_network"] if parameter.startswith("service_network.") else raw
        target[parameter.split(".")[-1]] = {"kind": "empirical", "parameters": tuple(values)}
        provenance[parameter] = {"status": "measured", "source": source_label, "n": len(values)}
    raw["provenance"] = provenance
    measured = [name for name, item in provenance.items() if item["status"] == "measured"]
    if measured:
        raw["data_status"] = ("ČÁSTEČNĚ NAMĚŘENO — doby obsluhy: " + ", ".join(measured)
                              + "; poptávka a ostatní parametry jsou odhad nebo ilustrace")
    result = config_from_dict(raw)
    result.validate()
    return result
