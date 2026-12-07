"""Kontrakt simulace -> vizualizace: struktura (check_contract) a bajtová shoda výsledné vizualizace s golden."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from menza.config import load_config
from menza.contract import build_contract, check_contract
from tests.test_golden import GOLDEN, ROOT, versions_match


class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract = build_contract(load_config(ROOT / "konfigurace.json"))

    def test_contract_is_valid(self):
        check_contract(self.contract)
        self.assertEqual(self.contract["schema_version"], 1)
        self.assertEqual(len(self.contract["scenarios"]), 192)

    def test_check_rejects_broken_contract(self):
        broken = deepcopy(self.contract)
        broken["scenarios"][next(iter(broken["scenarios"]))]["payments"].pop()
        with self.assertRaises(ValueError):
            check_contract(broken)
        wrong_version = {**self.contract, "schema_version": 2}
        with self.assertRaises(ValueError):
            check_contract(wrong_version)

    @unittest.skipUnless(versions_match(), "Verze knihoven se liší od requirements-lock.txt.")
    def test_build_reproduces_golden_html(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prubehy.json"
            path.write_text(json.dumps(self.contract, ensure_ascii=False, separators=(",", ":"), allow_nan=False),
                            encoding="utf-8")
            subprocess.run([sys.executable, "viz/build.py", "--contract", str(path), "--dist", directory],
                           cwd=ROOT, check=True, capture_output=True)
            for name in ("menza-3d.html", "menza-3d-preview.html"):
                digest = hashlib.sha256((Path(directory) / name).read_bytes()).hexdigest()
                self.assertEqual(digest, GOLDEN["viz_html"][name], f"{name} se liší od golden")

    def test_build_rejects_unknown_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prubehy.json"
            path.write_text(json.dumps({**self.contract, "schema_version": 99}), encoding="utf-8")
            result = subprocess.run([sys.executable, "viz/build.py", "--contract", str(path), "--dist", directory],
                                    cwd=ROOT, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
