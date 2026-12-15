"""Golden regrese: výstupy simulace musí být bitově shodné s uloženými hashi (tests/golden/golden.json).

Běh s 2 opakováními (~3 s) je součástí každého testu; úplných 30 opakování (~45 s) se ověřuje
jen s MENZA_FULL=1 (`python -m menza check`). Bitová shoda platí pro verze z requirements-lock.txt;
při jiných verzích se test přeskočí s upozorněním místo falešné chyby.
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = json.loads((ROOT / "tests/golden/golden.json").read_text(encoding="utf-8"))


def versions_match() -> bool:
    packages = {name: version(name) for name in ("simpy", "numpy", "scipy", "matplotlib")}
    expected = {k: v for k, v in GOLDEN["versions"].items() if k != "python"}
    return packages == expected


@unittest.skipUnless(versions_match(), "Verze knihoven se liší od requirements-lock.txt; bitová shoda není zaručena.")
class GoldenTests(unittest.TestCase):
    def check(self, replications: int, key: str) -> None:
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run([sys.executable, "-m", "menza", "run", "--replications", str(replications), "--output", directory],
                           cwd=ROOT, check=True, capture_output=True)
            for name, expected in GOLDEN[key].items():
                actual = hashlib.sha256((Path(directory) / name).read_bytes()).hexdigest()
                self.assertEqual(actual, expected, f"{name} se liší od golden ({replications} opakování)")

    def test_two_replications(self):
        self.check(2, "replications_2")

    @unittest.skipUnless(os.environ.get("MENZA_FULL"), "Plných 30 opakování: MENZA_FULL=1")
    def test_thirty_replications(self):
        self.check(30, "replications_30")


if __name__ == "__main__":
    unittest.main()
