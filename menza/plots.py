"""Grafy (matplotlib).

Z hotových souhrnů (`souhrn.csv` jako seznam slovníků) se kreslí pět obrázků do PNG
a SVG. Nic se tu nepočítá: každý graf jen vybere řádky souhrnu a vykreslí je.

Jak číst tento soubor (od shora dolů):
  1. Pomocné funkce   výběr řádků a chybové úsečky
  2. Grafy            jedna funkce = jeden obrázek (`_plot_...`)
  3. make_plots       nastaví matplotlib a nakreslí všechny obrázky
"""
from __future__ import annotations

import math
import os
from pathlib import Path

import numpy as np

from .config import SimulationConfig


# === 1. Pomocné funkce ===

_COLORS = {"staggered": "#167d9a", "simultaneous": "#c45b42"}
_LABELS = {"staggered": "Rozložené konce výuky", "simultaneous": "Konce výuky naráz"}

# Stupně čekání ve skládaném sloupcovém grafu: (klíč metriky, název v legendě).
_WAIT_STAGES = [("tray", "Tácy"), ("food", "Jídlo"), ("salad", "Salát"),
                ("drink", "Pití"), ("exit", "Výstup z linky"), ("checkout", "Pokladna")]


def _rows(summaries: list[dict], family: str, pattern: str) -> list[dict]:
    """Řádky souhrnu jedné rodiny scénářů a jednoho rozložení výuky."""
    return [r for r in summaries
            if r["family"] == family and r["wave_pattern"] == pattern]


def _error_bars(ax, subset: list[dict], metric: str, label: str, color: str, **kwargs):
    """Průměr metriky podle počtu pokladen; úsečky jsou interval spolehlivosti."""
    x = [r["cashiers"] for r in subset]
    means = np.array([r[f"{metric}_mean"] for r in subset])
    error = np.array([r[f"{metric}_high"] - r[f"{metric}_mean"] for r in subset])
    ax.errorbar(x, means, yerr=error, label=label, color=color,
                marker="o", capsize=4, **kwargs)


def _save(plt, fig, name: str, config: SimulationConfig, output: Path) -> None:
    """Přidá do obrázku patičku (stav dat, počet opakování) a uloží PNG i SVG."""
    footer = (f"{config.data_status} | {config.replications} opakování "
              f"| intervaly {config.confidence:.0%}")
    fig.text(0.5, 0.012, footer, ha="center", fontsize=8, color="#555555")
    fig.tight_layout(rect=(0, 0.045, 1, 0.98))
    fig.savefig(output / f"{name}.png")
    fig.savefig(output / f"{name}.svg")
    plt.close(fig)


# === 2. Grafy ===

def _plot_wait_by_cashiers(plt, summaries, config, output) -> None:
    """Čekání a odmítnutí podle počtu pokladen, při obou rozloženích výuky."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.7))
    for pattern in _COLORS:
        subset = _rows(summaries, "cashiers", pattern)
        _error_bars(axes[0], subset, "mean_wait", _LABELS[pattern], _COLORS[pattern])
        _error_bars(axes[1], subset, "balked", _LABELS[pattern], _COLORS[pattern])

    axes[0].axhline(config.target_wait, color="#666666", ls="--",
                    label=f"Cíl {config.target_wait:g} min")
    axes[0].axhline(config.strict_target_wait, color="#999999", ls=":",
                    label=f"Přísnější cíl {config.strict_target_wait:g} min")
    axes[0].set(title="Celkové čekání obsloužených",
                ylabel="Průměrné čekání [min]")
    axes[1].set(title="Odmítnutí před tácy", ylabel="Průměrný počet odmítnutých")
    for ax in axes:
        ax.set(xlabel="Počet běžných pokladen", xticks=config.cashier_options)
        ax.set_ylim(bottom=0)
        ax.legend(fontsize=8)

    _save(plt, fig, "cekani_podle_pokladen", config, output)


def _plot_waves_vs_simultaneous(plt, summaries, config, output) -> None:
    """Rozložená výuka proti výuce naráz, s odmítáním i bez něj."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.7), sharey=True)
    panels = (("cashiers", "S odmítáním podle prahu"),
              ("waves_no_balk", "Bez odmítání: stejná poptávka"))

    for ax, (family, title) in zip(axes, panels):
        for pattern in _COLORS:
            subset = [r for r in _rows(summaries, family, pattern)
                      if r["cashiers"] in config.illustration_cashiers]
            _error_bars(ax, subset, "mean_wait", _LABELS[pattern], _COLORS[pattern])
        ax.set(title=title, xlabel="Počet běžných pokladen",
               xticks=config.illustration_cashiers)
        ax.axhline(config.target_wait, color="#888888", ls="--")
        ax.legend(fontsize=8)

    # Limity sdílené osy nastavíme až po obou panelech, jinak druhý může být oříznut.
    upper = max((r["mean_wait_high"] for r in summaries
                 if r["family"] in {"cashiers", "waves_no_balk"}
                 and r["cashiers"] in config.illustration_cashiers
                 and math.isfinite(r["mean_wait_high"])), default=config.target_wait)
    axes[0].set_ylim(0, 1.1 * max(upper, config.target_wait))
    axes[0].set_ylabel("Průměrné celkové čekání [min]")

    _save(plt, fig, "vlny_vs_naraz", config, output)


def _plot_resource_utilization(plt, summaries, config, output) -> None:
    """Využití linky, pokladen (a táců) podle počtu pokladen."""
    from matplotlib.ticker import PercentFormatter

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.7), sharey=True)
    for ax, pattern in zip(axes, _COLORS):
        subset = _rows(summaries, "cashiers", pattern)
        _error_bars(ax, subset, "line_utilization", "Pět jídel (průměr)", "#167d9a")
        _error_bars(ax, subset, "checkout_utilization", "Pokladny", "#ab6a2b")
        if config.service_network:
            _error_bars(ax, subset, "tray_utilization", "Tácy", "#7c5391")
        ax.set(title=_LABELS[pattern], xlabel="Počet běžných pokladen",
               xticks=config.cashier_options, ylim=(0, 1.05))
        ax.yaxis.set_major_formatter(PercentFormatter(1.0))
        ax.legend()
    axes[0].set_ylabel(f"Využití kapacity v okně 0–{config.horizon:g} min")

    _save(plt, fig, "vyuziti_zdroju", config, output)


def _plot_trays(plt, summaries, config, output) -> None:
    """Složky čekání podle počtu míst na tácy, s odmítáním i bez něj."""
    network = config.service_network
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.3), sharey=True)
    panels = (("", "S odmítáním"), ("_no_balk", "Bez odmítání"))

    for ax, (suffix, title) in zip(axes, panels):
        subset = [
            next(r for r in summaries
                 if r["scenario"] == f"trays_{n}_c{config.cashiers}{suffix}")
            for n in network.tray_options]
        x = np.array(network.tray_options)

        # Sloupec se skládá ze složek čekání; úsečky patří k celkovému čekání.
        bottom = np.zeros(len(x))
        for stage, label in _WAIT_STAGES:
            values = np.array([r[f"mean_{stage}_wait_mean"] for r in subset])
            ax.bar(x, values, bottom=bottom, label=label, width=0.65)
            bottom += values
        ax.errorbar(x, bottom,
                    yerr=[r["mean_wait_high"] - r["mean_wait_mean"] for r in subset],
                    fmt="none", color="#333333", capsize=4)
        ax.set(title=f"{title} · {config.cashiers} pokladny",
               xlabel="Samostatná odběrná místa na tácy", xticks=x)
        ax.axhline(config.target_wait, color="#777777", ls="--")
    axes[0].set_ylabel("Průměrné čekání obsloužených [min]")
    axes[1].legend(fontsize=8)

    _save(plt, fig, "tacy_a_stanoviste", config, output)


def _plot_station_utilization(plt, summaries, config, output) -> None:
    """Využití jednotlivých stanovišť ve výchozí variantě."""
    from matplotlib.ticker import PercentFormatter

    food_names = config.service_network.food_names
    base = next(r for r in summaries
                if r["scenario"] == f"staggered_c{config.cashiers}")
    names = ["Tácy", *food_names, "Salát", "Pití", "Pokladny"]
    metrics = ["tray_utilization",
               *[f"food_{i+1}_utilization" for i in range(len(food_names))],
               "salad_utilization", "drink_utilization", "checkout_utilization"]

    fig, ax = plt.subplots(figsize=(10, 4.7))
    ax.bar(names, [base[m + "_mean"] for m in metrics],
           yerr=[base[m + "_high"] - base[m + "_mean"] for m in metrics],
           capsize=4, color="#167d9a")
    ax.set(ylim=(0, 1.05), title="Využití jednotlivých stanovišť · výchozí varianta",
           ylabel="Podíl dostupné kapacity")
    ax.yaxis.set_major_formatter(PercentFormatter(1.0))

    _save(plt, fig, "vyuziti_stanovist", config, output)


# === 3. Všechny grafy ===

def _setup_matplotlib():
    """Připraví matplotlib bez okna a bez přístupu do uživatelské konfigurace."""
    # Lokální cache umožní běh bez přístupu do uživatelské konfigurace matplotlib.
    cache = Path(__file__).resolve().parents[1] / ".mplconfig"
    os.environ.setdefault("MPLCONFIGDIR", str(cache))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.alpha": 0.2, "savefig.dpi": 170})

    return plt


def make_plots(summaries: list[dict], config: SimulationConfig, output: Path) -> None:
    """Nakreslí všechny grafy do `output`; grafy sítě výdeje jen když síť existuje."""
    plt = _setup_matplotlib()

    _plot_wait_by_cashiers(plt, summaries, config, output)
    _plot_waves_vs_simultaneous(plt, summaries, config, output)
    _plot_resource_utilization(plt, summaries, config, output)

    if config.service_network:
        _plot_trays(plt, summaries, config, output)
        _plot_station_utilization(plt, summaries, config, output)
