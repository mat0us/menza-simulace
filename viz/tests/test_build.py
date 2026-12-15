"""Sestavení vizualizace z kontraktu `vysledky/prubehy.json`: bajtová shoda HTML s golden a nezávislost na `menza`."""
import ast
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from importlib.metadata import version
from pathlib import Path

VIZ = Path(__file__).resolve().parents[1]
CONTRACT = VIZ.parent / "vysledky/prubehy.json"
GOLDEN = json.loads((VIZ / "tests/golden.json").read_text(encoding="utf-8"))
PACKAGES = ("numpy", "scipy", "matplotlib", "pillow")


def versions_match() -> bool:
    return {name: version(name) for name in PACKAGES} == GOLDEN["versions"]


def build(contract: Path, dist: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(VIZ / "build.py"), "--contract", str(contract), "--dist", str(dist)],
                          capture_output=True, text=True)


@unittest.skipUnless(CONTRACT.exists(), "Chybí vysledky/prubehy.json: spusť `python -m menza contract`.")
class BuildTests(unittest.TestCase):
    @unittest.skipUnless(versions_match(), "Verze knihoven se liší od golden; bajtová shoda HTML není zaručena.")
    def test_build_reproduces_golden_html(self):
        with tempfile.TemporaryDirectory() as directory:
            result = build(CONTRACT, Path(directory))
            self.assertEqual(result.returncode, 0, result.stderr)
            for name, expected in GOLDEN["html"].items():
                digest = hashlib.sha256((Path(directory) / name).read_bytes()).hexdigest()
                self.assertEqual(digest, expected, f"{name} se liší od golden")

    def test_build_rejects_unknown_schema(self):
        contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prubehy.json"
            path.write_text(json.dumps({**contract, "schema_version": 99}), encoding="utf-8")
            self.assertNotEqual(build(path, Path(directory)).returncode, 0)


class IndependenceTests(unittest.TestCase):
    def test_viz_does_not_import_menza(self):
        """Jediné spojení se simulací je soubor kontraktu, nikdy import balíčku `menza`."""
        for path in VIZ.rglob("*.py"):
            if {"qa", "node_modules"} & set(path.parts):
                continue
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module or ""]
                else:
                    continue
                self.assertFalse([n for n in names if n.split(".")[0] == "menza"], f"{path} importuje menza")


if __name__ == "__main__":
    unittest.main()
