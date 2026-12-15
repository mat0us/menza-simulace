"""Testy vizualizace: `python viz/check.py` (z kořene projektu), po záměrné změně HTML `--golden`.

Předpoklady: kontrakt `vysledky/prubehy.json` (`python -m menza contract`) a závislosti (`cd viz && npm ci`).
Kroky: sestavení `viz/dist/` (`build.py`, včetně bundleru), typová kontrola TypeScriptu, Python testy
ve `viz/tests/` a JS testy nad sestaveným HTML. Simulaci ani balíček `menza` nespouští.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path

VIZ = Path(__file__).resolve().parent
CONTRACT = VIZ.parent / "vysledky/prubehy.json"
GOLDEN = VIZ / "tests/golden.json"
PACKAGES = ("numpy", "scipy", "matplotlib", "pillow")
STEPS = [
    [sys.executable, "viz/build.py"],
    ["node", "viz/node_modules/typescript/bin/tsc", "--noEmit", "-p", "viz/tsconfig.json"],
    [sys.executable, "-m", "unittest", "discover", "-s", "viz/tests", "-t", "viz/tests"],
    ["node", "viz/tests/test_spatial.cjs"],
    ["node", "viz/tests/test_spatial_ui.cjs"],
]


def write_golden() -> None:
    """Přepíše hashe HTML sestaveného z aktuálního kontraktu; jen po záměrné změně vizualizace."""
    with tempfile.TemporaryDirectory() as directory:
        subprocess.run([sys.executable, "viz/build.py", "--dist", directory], cwd=VIZ.parent, check=True)
        html = {name: hashlib.sha256((Path(directory) / name).read_bytes()).hexdigest()
                for name in ("menza-3d.html", "menza-3d-preview.html")}
    golden = {"_note": "SHA-256 HTML sestaveného z vysledky/prubehy.json; přepisuje `python viz/check.py --golden`.",
              "versions": {name: version(name) for name in PACKAGES}, "html": html}
    GOLDEN.write_text(json.dumps(golden, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Zapsáno {GOLDEN}. Zkontroluj, že změna vizualizace byla záměrná.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--golden", action="store_true", help="přepsat viz/tests/golden.json")
    args = parser.parse_args()
    if not CONTRACT.exists():
        sys.exit("Chybí vysledky/prubehy.json: nejdřív spusť `python -m menza contract`.")
    if not (VIZ / "node_modules/esbuild").exists():
        sys.exit("Chybí závislosti vizualizace: spusť jednou `cd viz && npm ci`.")
    if args.golden:
        write_golden()
        return
    for step in STEPS:
        print("$", " ".join(step), flush=True)
        if subprocess.run(step, cwd=VIZ.parent).returncode:
            sys.exit("Test vizualizace selhal.")


if __name__ == "__main__":
    main()
