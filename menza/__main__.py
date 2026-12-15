"""Simulace menzy: `python -m menza <příkaz>`. Čas v minutách; výchozí parametry jsou ILUSTRAČNÍ.

Příkazy (podrobně docs/PRACOVNI_POSTUP.md):
  run          simulace, tabulky, grafy a zpráva do --output (opakování z konfigurace, 30)
  quick        totéž se 2 opakováními do vysledky_zkusebni/
  validate     teoretické ověření modelu pokladen proti M/M/c
  contract     zapíše průběhy vysledky/prubehy.json (vstup samostatné vizualizace viz/)
  build        run + validate + contract
  test         testy simulace (golden jen 2 opakování)
  check        testy simulace včetně golden 30 opakování (~70 s)
  golden       přepíše tests/golden/golden.json (jen po ZÁMĚRNÉ změně výsledků)
  submission   zabalí jen simulaci (bez viz/) do odevzdani/simulace_menzy.zip
  import-data  naměřené doby obsluhy (CSV) -> kalibrovaná konfigurace
  write-config zapíše úplnou výchozí konfiguraci
"""
from __future__ import annotations

import argparse
import hashlib
import os
import platform
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import asdict, replace
from importlib.metadata import version
from pathlib import Path

from .config import SimulationConfig, load_config
from .contract import build_contract, check_contract, content_sha256, to_json
from .data_import import calibrate
from .experiments import run_experiments
from .outputs import source_sha256, write_json, write_experiment_results, write_report
from .plots import make_plots
from .validation import validate_mmc


ROOT = Path(__file__).resolve().parents[1]

# Knihovny, jejichž verze ovlivňují bitovou shodu výsledků.
TRACKED_PACKAGES = ("simpy", "numpy", "scipy", "matplotlib")

# Výstupy, jejichž SHA-256 hlídá golden test.
GOLDEN_FILES = ("souhrn.csv", "opakovani.csv", "parova_porovnani.csv",
                "priklad_stravnici.csv", "VYSLEDKY.md")

# Co patří do odevzdání simulace (cesty od kořene projektu; vizualizace viz/ ne).
SUBMISSION_FILES = (
    "README.md", "konfigurace.json", "requirements.txt", "requirements-lock.txt",
    "menza/*.py", "tests/*.py", "tests/golden/golden.json",
    "data/*", "data/podklady/*", "docs/*.md", "vysledky/*",
)
SUBMISSION_EXCLUDED = {"vysledky/prubehy.json"}   # data jen pro vizualizaci


# === 1. Simulace ===

def load(args) -> SimulationConfig:
    """Konfigurace z `--config`; `--replications` přepíše počet opakování."""
    config = load_config(args.config)
    if args.replications is not None:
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
    args.replications, args.output = 2, Path("vysledky_zkusebni")
    cmd_run(args)


def cmd_validate(args) -> None:
    """Teoretické ověření M/M/c; při neshodě skončí chybou."""
    config = load(args)
    args.output.mkdir(parents=True, exist_ok=True)
    write_json(args.output / "konfigurace_overeni.json", asdict(config.validation))
    if not validate_mmc(config, args.output):
        raise SystemExit("Teoretické ověření neprošlo; zkontrolujte overeni_mmc.csv.")


def cmd_contract(args) -> None:
    """Zapíše průběhy jednotlivých strávníků `prubehy.json` pro vizualizaci."""
    contract = build_contract(load(args))
    check_contract(contract)
    args.output.mkdir(parents=True, exist_ok=True)
    path = args.output / "prubehy.json"
    path.write_text(to_json(contract), encoding="utf-8")
    print(f"Kontrakt: {path} ({len(contract['scenarios'])} průběhů)", flush=True)


def cmd_build(args) -> None:
    """Kompletní běh: experiment, ověření M/M/c a průběhy pro vizualizaci."""
    cmd_run(args)
    cmd_validate(args)
    cmd_contract(args)


# === 2. Testy a golden ===

def run_tests(full: bool) -> None:
    """Testy simulace; `full` zapne golden shodu i pro 30 opakování."""
    env = {**os.environ, **({"MENZA_FULL": "1"} if full else {})}
    step = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."]
    print("$", " ".join(step), flush=True)
    if subprocess.run(step, cwd=ROOT, env=env).returncode:
        raise SystemExit("Test selhal.")


def cmd_test(args) -> None:
    """Testy simulace (golden jen 2 opakování)."""
    run_tests(full=False)


def cmd_check(args) -> None:
    """Testy simulace včetně golden s 30 opakováními."""
    run_tests(full=True)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cmd_golden(args) -> None:
    """Přepočítá hashe výstupů pro 2 a 30 opakování a kontraktu; jen po záměrné změně."""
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
            golden[f"replications_{count}"] = {
                name: _sha256(out / name) for name in GOLDEN_FILES}

    golden["contract"] = content_sha256(build_contract(load(args)))
    path = ROOT / "tests/golden/golden.json"
    write_json(path, golden)
    print(f"Zapsáno {path}. Zkontroluj, že změna výsledků byla záměrná.")


# === 3. Odevzdání, data a konfigurace ===

def submission_files() -> list[Path]:
    """Soubory odevzdání simulace (bez vizualizace a bez skrytých souborů)."""
    files = {path for pattern in SUBMISSION_FILES for path in ROOT.glob(pattern)
             if path.is_file() and not path.name.startswith(".")}
    return sorted(path for path in files
                  if path.relative_to(ROOT).as_posix() not in SUBMISSION_EXCLUDED)


def cmd_submission(args) -> None:
    """Zabalí jen simulaci do `odevzdani/simulace_menzy.zip` (složka `simulace_menzy/`)."""
    target = ROOT / "odevzdani/simulace_menzy.zip"
    target.parent.mkdir(exist_ok=True)
    files = submission_files()
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, Path("simulace_menzy") / path.relative_to(ROOT))
    print(f"Odevzdání: {target} ({len(files)} souborů). "
          "Výsledky ve vysledky/ jsou ze stavu posledního `build`.")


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


# === 4. Příkazový řádek ===

COMMANDS = {
    "run": cmd_run, "quick": cmd_quick, "validate": cmd_validate,
    "contract": cmd_contract, "build": cmd_build, "test": cmd_test,
    "check": cmd_check, "golden": cmd_golden, "submission": cmd_submission,
    "import-data": cmd_import_data, "write-config": cmd_write_config,
}


def build_parser() -> argparse.ArgumentParser:
    """Společné přepínače a podpříkaz pro každý příkaz."""
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--config", type=Path, default=ROOT / "konfigurace.json",
                        help="JSON konfigurace (výchozí konfigurace.json)")
    shared.add_argument("--output", type=Path, default=Path("vysledky"),
                        help="výstupní složka (výchozí vysledky)")
    shared.add_argument("--replications", type=int,
                        help="přepsat počet opakování hlavních experimentů")

    parser = argparse.ArgumentParser(
        prog="python -m menza", description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True, metavar="příkaz")
    for name in COMMANDS:
        command = commands.add_parser(name, parents=[shared])
        if name == "import-data":
            command.add_argument("csv", type=Path,
                                 help="CSV s dobami obsluhy (formát obsluha_sablona.csv)")
            command.add_argument("--write", type=Path,
                                 default=ROOT / "configs/kalibrovana.json",
                                 help="kam zapsat kalibrovanou konfiguraci")
        if name == "write-config":
            command.add_argument("write", type=Path, help="cílový soubor")

    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    COMMANDS[args.command](args)


if __name__ == "__main__":
    main()
