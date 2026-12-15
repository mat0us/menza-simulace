"""Průběhy pro vizualizaci (`prubehy.json`): struktura (`check_contract`) a shoda obsahu s golden."""
import unittest
from copy import deepcopy

from menza.config import load_config
from menza.contract import build_contract, check_contract, content_sha256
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
        with self.assertRaises(ValueError):
            check_contract({**self.contract, "schema_version": 2})

    @unittest.skipUnless(versions_match(), "Verze knihoven se liší od requirements-lock.txt.")
    def test_content_matches_golden(self):
        self.assertEqual(content_sha256(self.contract), GOLDEN["contract"])


if __name__ == "__main__":
    unittest.main()
