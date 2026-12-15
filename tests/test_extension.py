"""Rozšíření bez úpravy kódu: scénář zadaný daty (včetně 5 vln) a import naměřených dob obsluhy.

CSV s měřením jsou zde SYNTETICKÁ testovací data, nikdy nejde o naměřené hodnoty.
"""
import csv
import math
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from menza.config import ScenarioSpec, apply_overrides, load_config
from menza.data_import import COLUMNS, MIN_OBSERVATIONS, calibrate, read_service_times
from menza.experiments import build_scenarios, run_experiments
from menza.metrics import PAIRED_METRICS, SUMMARY_METRICS, summary_columns

ROOT = Path(__file__).resolve().parents[1]


class ExtensionTests(unittest.TestCase):
    def setUp(self):
        self.config = load_config(ROOT / "konfigurace.json")

    def test_summary_lists_only_computed_metrics(self):
        """Každá metrika v souhrnu a párovém porovnání se opravdu počítá (překlep by tu spadl)."""
        config = replace(self.config, replications=2)
        results = run_experiments(config, progress=lambda text: None)
        row = results.rows[0]
        self.assertLessEqual(set(SUMMARY_METRICS) | set(PAIRED_METRICS), set(row))
        self.assertIn("food_1_utilization", summary_columns(row))
        self.assertNotIn("util_cashier_1", summary_columns(row))

    def test_scenario_with_five_waves_is_data_only(self):
        """Výuka rozdělená do 5 vln = jeden záznam v konfiguraci (custom_scenarios), žádný kód."""
        spec = ScenarioSpec(
            name="teaching_5_waves", family="split_teaching", compare_to="staggered_c3",
            config_overrides={
                "waves": [{"end_minute": m, "mean_size": None, "attendance_probability": 0.85}
                          for m in (-10.0, 10.0, 30.0, 110.0, 230.0)],
                "population_demand": {"wave_shares": [0.1167, 0.1167, 0.1166, 0.1, 0.02]}})
        config = replace(self.config, custom_scenarios=(spec,), replications=2)
        config.validate()
        scenarios = build_scenarios(config)
        self.assertEqual(scenarios[-1].name, "teaching_5_waves")
        self.assertEqual(scenarios[-1].compare, ("staggered_c3", "teaching_5_waves"))
        local = apply_overrides(config, spec.config_overrides)
        self.assertEqual(len(local.waves), 5)
        self.assertEqual(len(self.config.waves), 3, "Přepisy nesmí měnit původní konfiguraci.")
        self.assertAlmostEqual(sum(local.wave_means), sum(self.config.wave_means), places=1)
        results = run_experiments(config, progress=lambda text: None)
        rows = [r for r in results.rows if r["scenario"] == "teaching_5_waves"]
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(math.isfinite(r["mean_wait"]) for r in rows))
        self.assertTrue(any(c["scenario_b"] == "teaching_5_waves" for c in results.comparisons))

    def test_scenario_validation(self):
        with self.assertRaises(ValueError):
            replace(self.config, custom_scenarios=(ScenarioSpec("x", "f", changes={"no_such_field": 1}),)).validate()
        with self.assertRaises(ValueError):   # srovnání s neexistujícím scénářem
            build_scenarios(replace(self.config, custom_scenarios=(ScenarioSpec("x", "f", compare_to="nope"),)))
        with self.assertRaises(ValueError):   # seed ani replications se nepřepisují
            apply_overrides(self.config, {"seed": 1})
        with self.assertRaises(ValueError):   # 5 vln bez odpovídajících wave_shares
            apply_overrides(self.config, {"waves": [{"end_minute": 0.0, "mean_size": None,
                                                     "attendance_probability": 0.5}] * 5})


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def synthetic_rows(kind: str, count: int, start: float = 20.0) -> list[dict]:
    return [{"datum": "TEST", "anonymni_id": f"{kind}{i}", "typ_zdroje": kind, "zacatek_obsluhy": "",
             "konec_obsluhy": "", "doba_sekundy": str(start + i), "poznamka": "syntetická testovací data"}
            for i in range(count)]


class DataImportTests(unittest.TestCase):
    def setUp(self):
        self.config = load_config(ROOT / "konfigurace.json")
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / "obsluha.csv"

    def tearDown(self):
        self.directory.cleanup()

    def test_calibration_marks_origin_and_status(self):
        write_csv(self.path, synthetic_rows("regular", 25) + synthetic_rows("self", 5) + synthetic_rows("food_1", 21))
        calibrated = calibrate(self.config, self.path, "data/obsluha.csv")
        self.assertEqual(calibrated.payment_time.kind, "empirical")
        self.assertEqual(len(calibrated.payment_time.parameters), 25)
        self.assertAlmostEqual(calibrated.payment_time.parameters[0], 20 / 60)
        self.assertEqual(calibrated.provenance["payment_time"]["status"], "measured")
        self.assertEqual(calibrated.provenance["payment_time"]["n"], 25)
        self.assertEqual(calibrated.provenance["self_payment_time"]["status"], "illustrative")   # n < 20
        self.assertEqual(calibrated.self_payment_time, self.config.self_payment_time)
        self.assertEqual(calibrated.line_time.kind, "empirical")
        self.assertTrue(calibrated.data_status.startswith("ČÁSTEČNĚ NAMĚŘENO"))
        self.assertGreaterEqual(25, MIN_OBSERVATIONS)

    def test_no_data_keeps_illustrative_status(self):
        write_csv(self.path, [])
        calibrated = calibrate(self.config, self.path, "data/obsluha.csv")
        self.assertEqual(calibrated.data_status, self.config.data_status)
        self.assertTrue(all(p["status"] == "illustrative" for p in calibrated.provenance.values()))

    def test_measured_claim_requires_provenance(self):
        with self.assertRaises(ValueError):
            replace(self.config, data_status="NAMĚŘENÁ DATA").validate()

    def test_invalid_csv_is_rejected(self):
        bad = {"datum": "TEST", "anonymni_id": "1", "typ_zdroje": "regular", "zacatek_obsluhy": "",
               "konec_obsluhy": "", "doba_sekundy": "20", "poznamka": ""}
        for change in ({"typ_zdroje": "kasa"}, {"doba_sekundy": "-3"}, {"doba_sekundy": "abc"},
                       {"doba_sekundy": "99999"}, {"anonymni_id": ""}):
            write_csv(self.path, [{**bad, **change}])
            with self.assertRaises(ValueError, msg=str(change)):
                read_service_times(self.path)
        write_csv(self.path, [bad, bad])   # duplicitní záznam
        with self.assertRaises(ValueError):
            read_service_times(self.path)
        self.path.write_text("jine,sloupce\n1,2\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            read_service_times(self.path)

    def test_template_is_header_only_and_loads(self):
        self.assertEqual(read_service_times(ROOT / "data/obsluha_sablona.csv"), {})


if __name__ == "__main__":
    unittest.main()
