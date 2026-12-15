"""Import naměřených dob obsluhy (`data/obsluha*.csv`) do kalibrované konfigurace.

Model nikdy nečte CSV: tento krok soubor zvaliduje a zapíše novou konfiguraci
s `Distribution("empirical", …)` a záznamem původu (`provenance`) u každého parametru.
Formát: docs/PRACOVNI_POSTUP.md, recept „reálná data“.

Jak číst tento soubor (od shora dolů):
  1. Konstanty         sloupce CSV, které typy obsluhy existují, kam patří
  2. read_service_times  načte a zkontroluje CSV, vrátí doby v minutách po skupinách
  3. calibrate         nahradí ilustrační doby naměřenými, kde je dost pozorování
"""
from __future__ import annotations

import csv
import math
from dataclasses import asdict
from pathlib import Path

from .config import SimulationConfig, config_from_dict


# === 1. Konstanty ===

# Doporučení z data/README.md: 20–30 pozorování na typ obsluhy.
MIN_OBSERVATIONS = 20

# Nejdelší povolená doba jedné obsluhy [s]; delší hodnota je téměř jistě překlep.
MAX_SERVICE_SECONDS = 1800

COLUMNS = ["datum", "anonymni_id", "typ_zdroje", "zacatek_obsluhy",
           "konec_obsluhy", "doba_sekundy", "poznamka"]

# typ_zdroje (prefix) -> parametr konfigurace; „food_*“ se sdružují do jediné
# `line_time` (model nemá dobu na jídlo).
SERVICE_PARAMETERS = {
    "tray": "service_network.tray_time", "food": "line_time",
    "salad": "service_network.salad_time", "drink": "service_network.drink_time",
    "regular": "payment_time", "self": "self_payment_time",
}
KNOWN_TYPES = ({"tray_1", "salad", "drink", "regular", "self"}
               | {f"food_{i}" for i in range(1, 6)})


# === 2. Načtení CSV ===

def group_of(source_type: str) -> str:
    """Skupina typu obsluhy: `food_3` -> `food`."""
    return source_type.split("_")[0]


def _check_row(row: dict, where: str, seen: set) -> float:
    """Zkontroluje jeden řádek CSV a vrátí dobu v sekundách."""
    key = (row["datum"], row["anonymni_id"], row["typ_zdroje"])

    if not row["datum"].strip() or not row["anonymni_id"].strip():
        raise ValueError(f"{where}: chybí datum nebo anonymní ID.")
    if key in seen:
        raise ValueError(f"{where}: duplicitní záznam.")
    seen.add(key)

    if row["typ_zdroje"] not in KNOWN_TYPES:
        raise ValueError(
            f"{where}: neznámý typ_zdroje {row['typ_zdroje']!r}; "
            f"povolené: {sorted(KNOWN_TYPES)}.")

    try:
        seconds = float(row["doba_sekundy"])
    except ValueError:
        raise ValueError(f"{where}: doba_sekundy není číslo.") from None
    if not math.isfinite(seconds) or not 0 < seconds <= MAX_SERVICE_SECONDS:
        raise ValueError(
            f"{where}: doba_sekundy musí být v intervalu (0; 1800]; je {seconds}.")

    return seconds


def read_service_times(path: Path) -> dict[str, list[float]]:
    """Načte a zvaliduje CSV; vrací doby v MINUTÁCH podle skupiny (tray, food, ...)."""
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != COLUMNS:
            raise ValueError(
                f"{path.name}: očekávané sloupce {COLUMNS}, "
                f"nalezeno {reader.fieldnames}.")
        rows = list(reader)

    seen: set = set()
    groups: dict[str, list[float]] = {}
    for line, row in enumerate(rows, start=2):
        seconds = _check_row(row, f"{path.name}, řádek {line}", seen)
        groups.setdefault(group_of(row["typ_zdroje"]), []).append(seconds / 60)

    return groups


# === 3. Kalibrace konfigurace ===

def calibrate(
    config: SimulationConfig, csv_path: Path, source_label: str,
) -> SimulationConfig:
    """Naměřené doby nahradí ilustrační, kde je dost pozorování; ostatní zůstanou."""
    groups = read_service_times(csv_path)
    raw = asdict(config)
    provenance = dict(raw.get("provenance") or {})

    for group, parameter in SERVICE_PARAMETERS.items():
        values = groups.get(group, [])

        # Málo pozorování: parametr zůstane ilustrační a zapíše se proč.
        if len(values) < MIN_OBSERVATIONS:
            note = ("žádná data" if not values
                    else f"{len(values)} pozorování < {MIN_OBSERVATIONS}")
            provenance[parameter] = {"status": "illustrative", "note": note}
            continue

        in_network = parameter.startswith("service_network.")
        target = raw["service_network"] if in_network else raw
        target[parameter.split(".")[-1]] = {
            "kind": "empirical", "parameters": tuple(values)}
        provenance[parameter] = {
            "status": "measured", "source": source_label, "n": len(values)}

    raw["provenance"] = provenance
    measured = [name for name, item in provenance.items()
                if item["status"] == "measured"]
    if measured:
        raw["data_status"] = (
            "ČÁSTEČNĚ NAMĚŘENO — doby obsluhy: " + ", ".join(measured)
            + "; poptávka a ostatní parametry jsou odhad nebo ilustrace")

    result = config_from_dict(raw)
    result.validate()

    return result
