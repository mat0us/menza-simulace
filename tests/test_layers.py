"""Pravidla závislostí vrstev (docs/ARCHITEKTURA.md, kap. 1): které moduly `menza/` smí importovat které."""
import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {
    "__init__": set(),
    "distributions": set(),
    "config": {"distributions"},
    "inputs": {"config", "distributions"},
    "model": {"config", "inputs"},
    "metrics": {"config", "model"},
    "experiments": {"config", "inputs", "metrics", "model"},
    "outputs": {"config"},
    "plots": {"config", "outputs"},
    "validation": {"config", "inputs", "metrics", "model", "outputs"},
    "data_import": {"config"},
    "contract": {"config", "inputs", "metrics", "model", "outputs"},
    "__main__": None,   # smí vše
}


def internal_imports(path: Path) -> set[str]:
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.level == 1 and node.module:
            found.add(node.module.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.level == 1:
            found.update(alias.name for alias in node.names)
    return found


class LayerTests(unittest.TestCase):
    def test_every_module_is_listed(self):
        self.assertEqual({p.stem for p in (ROOT / "menza").glob("*.py")}, set(ALLOWED),
                         "Nový modul zapiš do ALLOWED (a do docs/ARCHITEKTURA.md).")

    def test_imports_follow_layers(self):
        for module, allowed in ALLOWED.items():
            if allowed is None:
                continue
            extra = internal_imports(ROOT / "menza" / f"{module}.py") - allowed
            self.assertFalse(extra, f"menza/{module}.py importuje {sorted(extra)}, což vrstvy nedovolují")


if __name__ == "__main__":
    unittest.main()
