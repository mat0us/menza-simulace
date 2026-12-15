"""Jediný vstupní bod projektu: `python -m menza <příkaz>`. Čas v minutách; výchozí parametry jsou ILUSTRAČNÍ.

Příkazy (podrobně docs/PRACOVNI_POSTUP.md):
  run          simulace, tabulky, grafy a zpráva do --output (výchozí 30 opakování z konfigurace)
  quick        totéž se 2 opakováními do vysledky_zkusebni/
  validate     samostatné teoretické ověření M/M/c
  contract     zapíše kontrakt vysledky/prubehy.json pro vizualizaci
  viz          kontrakt + sestavení viz/dist/*.html
  build        run + validate + viz (kompletní build)
  test         Python testy + JS testy (golden jen 2 opakování)
  check        jako test, ale golden i s 30 opakováními (~70 s)
  golden       přepíše tests/golden/golden.json aktuálními výstupy (po ZÁMĚRNÉ změně výsledků)
  import-data  naměřené doby obsluhy (CSV) -> kalibrovaná konfigurace
  write-config zapíše úplnou výchozí konfiguraci
Bez příkazu s přepínači (např. `--replications 2`) se spustí `run`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from dataclasses import asdict, replace
from importlib.metadata import version
from pathlib import Path

from .config import SimulationConfig, load_config
from .contract import build_contract, check_contract
from .data_import import calibrate
from .experiments import run_experiments
from .outputs import source_sha256, write_experiment_results, write_json, write_report
from .plots import make_plots
from .validation import validate_mmc


ROOT = Path(__file__).resolve().parents[1]
COMMANDS = ("run", "quick", "validate", "contract", "viz", "build", "test", "check",
            "golden", "import-data", "write-config")

# Knihovny, jejichž verze ovlivňují bitovou shodu výsledků.
TRACKED_PACKAGES = ("simpy", "numpy", "scipy", "matplotlib")


# === 1. Příkazy simulace ===

def load(args) -> SimulationConfig:
    """Konfigurace z `--config`; `--replications` přepíše počet opakování."""
    config = load_config(args.config)
    if getattr(args, "replications", None) is not None:
        config = replace(config, replications=args.replications)
        config.validate()

    return config


def cmd_run(args) -> None:
    """Hlavní experiment: simulace, tabulky, grafy a zpráva do `--output`."""
    config = load(args)
    args.output.mkdir(parents=True, exist_ok=True)
    print(config.data_status, flush=True)

    # Co je potřeba k tomu, aby šly výsledky zopakovat.
    write_json(args.output / "konfigurace_behu.json", asdict(config))
    write_json(args.output / "reprodukovatelnost.json", {
        "python": platform.python_version(),
        "packages": {name: version(name) for name in TRACKED_PACKAGES},
        "code_sha256": source_sha256(),
        "seed_rule": "seed + replication; replication = 0 .. replications-1",
    })

    results = run_experiments(config)
    write_experiment_results(results, args.output)
    make_plots(results.summaries, config, args.output)
    write_report(results.summaries, results.comparisons, config, args.output)
    print(f"Výsledky: {args.output.resolve() / 'VYSLEDKY.md'}", flush=True)


def cmd_quick(args) -> None:
    """Rychlý běh: 2 opakování do `vysledky_zkusebni/`."""
    args.replications = 2
    args.output = Path("vysledky_zkusebni")
    cmd_run(args)


def cmd_validate(args) -> None:
    """Teoretické ověření M/M/c; při neshodě skončí chybou."""
    config = load(args)
    args.output.mkdir(parents=True, exist_ok=True)
    write_json(args.output / "konfigurace_overeni.json", asdict(config.validation))
    if not validate_mmc(config, args.output):
        raise SystemExit("Teoretické ověření neprošlo; zkontrolujte overeni_mmc.csv.")


# === 2. Vizualizace ===

def cmd_contract(args) -> None:
    """Zapíše kontrakt `prubehy.json`, který čte vizualizace."""
    contract = build_contract(load(args))
    check_contract(contract)
    args.output.mkdir(parents=True, exist_ok=True)

    path = args.output / "prubehy.json"
    text = json.dumps(contract, ensure_ascii=False, separators=(",", ":"),
                      allow_nan=False)
    path.write_text(text, encoding="utf-8")
    print(f"Kontrakt: {path} ({len(contract['scenarios'])} průběhů)", flush=True)


def cmd_viz(args) -> None:
    """Kontrakt + sestavení `viz/dist/*.html`."""
    cmd_contract(args)
    subprocess.run([sys.executable, str(ROOT / "viz/build.py"),
                    "--contract", str(args.output / "prubehy.json")], check=True)


def cmd_build(args) -> None:
    """Kompletní build: experiment, ověření M/M/c a vizualizace."""
    cmd_run(args)
    cmd_validate(args)
    cmd_viz(args)


# === 3. Testy a golden ===

def _test_steps() -> list[list[str]]:
    """Příkazy, které spustí testy: Python vždy, JS jen když jsou nainstalované."""
    steps = [[sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."]]

    if shutil.which("node") and (ROOT / "node_modules/esbuild").exists():
        # JS testy načítají moduly sestavené bundlerem (viz/.build/lib.cjs).
        steps += [["node", "viz/bundle.mjs"],
                  ["node", "node_modules/typescript/bin/tsc", "--noEmit",
                   "-p", "viz/tsconfig.json"]]
        steps += [["node", f"tests/{name}"]
                  for name in ("test_spatial.cjs", "test_spatial_ui.cjs")]
    else:
        print("Node nebo závislosti vizualizace chybí (`npm ci`): "
              "JS testy se přeskakují.", flush=True)

    return steps


def run_tests(full: bool) -> None:
    """Spustí testy; `full` zapne golden shodu i pro 30 opakování."""
    env = {**os.environ, **({"MENZA_FULL": "1"} if full else {})}

    for step in _test_steps():
        print("$", " ".join(step), flush=True)
        if subprocess.run(step, cwd=ROOT, env=env).returncode:
            raise SystemExit("Test selhal.")

    if not (ROOT / "viz/dist/menza-3d.html").exists():
        print("Pozor: JS testy čtou viz/dist/menza-3d.html; "
              "vytvoříte ho příkazem `python -m menza viz`.")


def cmd_test(args) -> None:
    """Python a JS testy (golden jen 2 opakování)."""
    run_tests(full=False)


def cmd_check(args) -> None:
    """Jako `test`, ale golden i s 30 opakováními."""
    run_tests(full=True)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cmd_golden(args) -> None:
    """Přepočítá hashe: 2 a 30 opakování a HTML vizualizace; jen po záměrné změně."""
    files = ["souhrn.csv", "opakovani.csv", "parova_porovnani.csv",
             "priklad_stravnici.csv", "VYSLEDKY.md"]
    golden_path = ROOT / "tests/golden/golden.json"
    golden = {
        "_note": "SHA-256 výstupů; přepisuje `python -m menza golden`. "
                 "Bitová shoda platí pro verze z requirements-lock.txt.",
        "versions": {name: version(name) for name in TRACKED_PACKAGES}
                    | {"python": platform.python_version()},
    }

    with tempfile.TemporaryDirectory() as directory:
        for count in (2, 30):
            out = Path(directory) / f"r{count}"
            subprocess.run([sys.executable, "-m", "menza", "run",
                            "--replications", str(count), "--output", str(out)],
                           cwd=ROOT, check=True, capture_output=True)
            golden[f"replications_{count}"] = {name: _sha(out / name) for name in files}

        subprocess.run([sys.executable, "-m", "menza", "contract",
                        "--output", directory],
                       cwd=ROOT, check=True, capture_output=True)
        subprocess.run([sys.executable, "viz/build.py", "--contract",
                        str(Path(directory) / "prubehy.json"), "--dist", directory],
                       cwd=ROOT, check=True, capture_output=True)
        golden["viz_html"] = {name: _sha(Path(directory) / name)
                              for name in ("menza-3d.html", "menza-3d-preview.html")}

    write_json(golden_path, golden)
    print(f"Zapsáno {golden_path}. Zkontroluj, že změna výsledků byla záměrná.")


# === 4. Data a konfigurace ===

def cmd_import_data(args) -> None:
    """Naměřené doby obsluhy (CSV) -> kalibrovaná konfigurace."""
    config = calibrate(load_config(args.config), args.csv, args.csv.as_posix())
    args.write.parent.mkdir(parents=True, exist_ok=True)
    write_json(args.write, asdict(config))
    print(config.data_status)
    print(f"Kalibrovaná konfigurace: {args.write}")


def cmd_write_config(args) -> None:
    """Zapíše úplnou konfiguraci (včetně výchozích hodnot) do souboru."""
    write_json(args.write, asdict(load(args)))


# === 5. Příkazový řádek ===

def _build_parser() -> argparse.ArgumentParser:
    """Argumenty příkazové řádky: společné přepínače a podpříkaz pro každý příkaz."""
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument(
        "--config", type=Path, default=ROOT / "konfigurace.json",
        help="JSON konfigurace (výchozí konfigurace.json v kořeni projektu)")
    shared.add_argument(
        "--output", type=Path, default=Path("vysledky"),
        help="výstupní složka (výchozí vysledky)")
    shared.add_argument(
        "--replications", type=int,
        help="přepsat počet opakování hlavních experimentů")

    parser = argparse.ArgumentParser(
        prog="python -m menza", description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True, metavar="příkaz")

    for name in COMMANDS:
        p = sub.add_parser(name, parents=[shared], help="viz `python -m menza --help`")
        if name == "run":   # staré přepínače
            p.add_argument("--validate", action="store_true",
                           help="(zastaralé) totéž co příkaz validate")
            p.add_argument("--write-config", dest="write", type=Path,
                           help="(zastaralé) totéž co write-config")
        if name == "import-data":
            p.add_argument("csv", type=Path,
                           help="CSV s dobami obsluhy (formát obsluha_sablona.csv)")
            p.add_argument("--write", type=Path,
                           default=ROOT / "configs/kalibrovana.json",
                           help="kam zapsat kalibrovanou konfiguraci")
        if name == "write-config":
            p.add_argument("write", type=Path, help="cílový soubor")

    return parser


def main(argv: list[str] | None = None) -> None:
    """Vstupní bod: rozebere argumenty a spustí příslušný příkaz `cmd_...`."""
    argv = list(sys.argv[1:] if argv is None else argv)

    # Zpětná kompatibilita: `python -m menza --replications 2` spustí `run`.
    starts_with_option = argv and argv[0].startswith("-")
    if not argv or (starts_with_option and argv[0] not in ("-h", "--help")):
        argv.insert(0, "run")

    args = _build_parser().parse_args(argv)

    # Zastaralé přepínače příkazu `run` se přesměrují na nové příkazy.
    if args.command == "run" and args.validate:
        args.command = "validate"
    elif args.command == "run" and args.write:
        args.command = "write-config"

    globals()["cmd_" + args.command.replace("-", "_")](args)


if __name__ == "__main__":
    main()
