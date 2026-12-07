"""Přepíše ověřené buňky veřejných tabulek MENDELU do auditovatelného JSON.

Spuštění z kořene projektu: python data/zpracuj_statistiky.py
Původní XLSX se nemění. Čteme uložené hodnoty a ověřujeme názvy sloupců.
Žádná statistika přijímacího řízení není měřením návštěvnosti výdejny X.
"""
import hashlib
import json
from pathlib import Path
from statistics import mean
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
BASE = "https://strategie.mendelu.cz/wcd/w-rek-okrit/data-z-vzc"
SOURCES = {
    "studenti-2025.xlsx": BASE + "/vzc-2025/vzc-25_3-1_studenti-v-akreditovanych-studijnich-programech.xlsx",
    "prijimaci-rizeni-2023.xlsx": BASE + "/vzc-2023/vzc-23_5-1_zajem-o-studium.xlsx",
    "prijimaci-rizeni-2024.xlsx": BASE + "/vzc-2024/vzc-24_5-1_zajem-o-studium.xlsx",
    "prijimaci-rizeni-2025.xlsx": BASE + "/vzc-2025/vzc-25_5-1-zajem-o-studium.xlsx",
}


def cells(filename, sheet):
    with ZipFile(ROOT / "podklady" / filename) as archive:
        strings = ["".join(item.itertext()) for item in
                   ET.fromstring(archive.read("xl/sharedStrings.xml")).findall("m:si", NS)]
        xml = ET.fromstring(archive.read(f"xl/worksheets/sheet{sheet}.xml"))
        result = {}
        for cell in xml.findall(".//m:c", NS):
            value = cell.find("m:v", NS)
            if value is not None:
                result[cell.get("r")] = strings[int(value.text)] if cell.get("t") == "s" else float(value.text)
        return result


def main():
    result = {"checked": "2026-11-10", "unit_warning": "Počty studií, přijetí a zápisů; nejde o unikátní osoby ani návštěvy menzy.",
              "sources": [{"file": name, "url": url,
                           "sha256": hashlib.sha256((ROOT / "podklady" / name).read_bytes()).hexdigest()}
                          for name, url in SOURCES.items()], "faculties": []}
    for sheet, code in enumerate(("AF", "LDF", "PEF", "ZF", "FRRMS", "ICV"), start=2):
        data = cells("studenti-2025.xlsx", sheet)
        assert "počty studií" in data["A1"] and data["C3"] == "P" and data["D3"] == "K/D"
        full_time = sum(int(data.get(f"{col}15", 0)) for col in "CEGI")
        total = int(data["K15"])
        assert sum(data.get(f"{col}15", 0) for col in "CDEFGHIJ") == total
        row = {"code": code, "name": data["A2"].strip(), "studies_2025": total,
               "full_time_studies_2025": full_time,
               "full_time_bachelor_master_2025": sum(int(data.get(f"{col}15", 0)) for col in "CEG"),
               "student_cells": {"total": "K15", "full_time": ["C15", "E15", "G15", "I15"]},
               "admissions": []}
        for year in (2023, 2024, 2025):
            data = cells(f"prijimaci-rizeni-{year}.xlsx", sheet)
            assert data["E3"].lower() == "počet přijetí" and data["F3"].lower() == "počet zápisů"
            row["admissions"].append({"year": year, "bachelor_admissions": int(data["E15"]),
                                      "bachelor_enrollments": int(data["F15"]),
                                      "all_admissions": sum(int(data.get(f"{col}15", 0)) for col in "EIMQ"),
                                      "all_enrollments": sum(int(data.get(f"{col}15", 0)) for col in "FJNR")})
        row["mean_2023_2025"] = {key: mean(r[key] for r in row["admissions"])
                                 for key in ("bachelor_admissions", "bachelor_enrollments", "all_admissions", "all_enrollments")}
        result["faculties"].append(row)
        print(code, total, full_time, row["mean_2023_2025"], row["admissions"][-1])
    (ROOT / "mendelu_populace.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
