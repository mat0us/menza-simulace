"""Grafy (matplotlib)."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from .config import SimulationConfig


def make_plots(summaries: list[dict], config: SimulationConfig, output: Path) -> None:
    # Lokální cache umožní běh bez přístupu do uživatelské konfigurace matplotlib.
    import os
    os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parents[1] / ".mplconfig"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.alpha": 0.2, "savefig.dpi": 170})
    colors = {"staggered": "#167d9a", "simultaneous": "#c45b42"}
    labels = {"staggered": "Rozložené konce výuky", "simultaneous": "Konce výuky naráz"}

    def error_bars(ax, subset, metric, label, color, **kwargs):
        x = [r["cashiers"] for r in subset]
        means = np.array([r[f"{metric}_mean"] for r in subset])
        error = np.array([r[f"{metric}_high"] - r[f"{metric}_mean"] for r in subset])
        ax.errorbar(x, means, yerr=error, label=label, color=color, marker="o", capsize=4, **kwargs)

    def save(fig, name):
        fig.text(0.5, 0.012, f"{config.data_status} | {config.replications} opakování | intervaly {config.confidence:.0%}",
                 ha="center", fontsize=8, color="#555555")
        fig.tight_layout(rect=(0, 0.045, 1, 0.98))
        fig.savefig(output / f"{name}.png")
        fig.savefig(output / f"{name}.svg")
        plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.7))
    for pattern in colors:
        subset = [r for r in summaries if r["family"] == "cashiers" and r["wave_pattern"] == pattern]
        error_bars(axes[0], subset, "mean_wait", labels[pattern], colors[pattern])
        error_bars(axes[1], subset, "balked", labels[pattern], colors[pattern])
    axes[0].axhline(config.target_wait, color="#666666", ls="--", label=f"Cíl {config.target_wait:g} min")
    axes[0].axhline(config.strict_target_wait, color="#999999", ls=":", label=f"Přísnější cíl {config.strict_target_wait:g} min")
    axes[0].set(title="Celkové čekání obsloužených", ylabel="Průměrné čekání [min]")
    axes[1].set(title="Odmítnutí před tácy", ylabel="Průměrný počet odmítnutých")
    for ax in axes:
        ax.set(xlabel="Počet běžných pokladen", xticks=config.cashier_options)
        ax.set_ylim(bottom=0)
        ax.legend(fontsize=8)
    save(fig, "cekani_podle_pokladen")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.7), sharey=True)
    for ax, family, title in zip(axes, ("cashiers", "waves_no_balk"),
                                 ("S odmítáním podle prahu", "Bez odmítání: stejná poptávka")):
        for pattern in colors:
            subset = [r for r in summaries if r["family"] == family and r["wave_pattern"] == pattern
                      and r["cashiers"] in config.illustration_cashiers]
            error_bars(ax, subset, "mean_wait", labels[pattern], colors[pattern])
        ax.set(title=title, xlabel="Počet běžných pokladen", xticks=config.illustration_cashiers)
        ax.axhline(config.target_wait, color="#888888", ls="--")
        ax.legend(fontsize=8)
    # Limity sdílené osy nastavíme až po obou panelech, jinak druhý může být oříznut.
    upper = max((r["mean_wait_high"] for r in summaries
                 if r["family"] in {"cashiers", "waves_no_balk"}
                 and r["cashiers"] in config.illustration_cashiers
                 and math.isfinite(r["mean_wait_high"])), default=config.target_wait)
    axes[0].set_ylim(0, 1.1 * max(upper, config.target_wait))
    axes[0].set_ylabel("Průměrné celkové čekání [min]")
    save(fig, "vlny_vs_naraz")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.7), sharey=True)
    for ax, pattern in zip(axes, colors):
        subset = [r for r in summaries if r["family"] == "cashiers" and r["wave_pattern"] == pattern]
        error_bars(ax, subset, "line_utilization", "Pět jídel (průměr)", "#167d9a")
        error_bars(ax, subset, "checkout_utilization", "Pokladny", "#ab6a2b")
        if config.service_network:
            error_bars(ax, subset, "tray_utilization", "Tácy", "#7c5391")
        ax.set(title=labels[pattern], xlabel="Počet běžných pokladen", xticks=config.cashier_options, ylim=(0, 1.05))
        ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
        ax.legend()
    axes[0].set_ylabel(f"Využití kapacity v okně 0–{config.horizon:g} min")
    save(fig, "vyuziti_zdroju")

    if config.service_network:
        stages = [("tray", "Tácy"), ("food", "Jídlo"), ("salad", "Salát"), ("drink", "Pití"), ("exit", "Výstup z linky"), ("checkout", "Pokladna")]
        fig, axes = plt.subplots(1, 2, figsize=(12, 5.3), sharey=True)
        for ax, suffix, title in zip(axes, ("", "_no_balk"), ("S odmítáním", "Bez odmítání")):
            subset = [next(r for r in summaries if r["scenario"] == f"trays_{n}_c{config.cashiers}{suffix}") for n in config.service_network.tray_options]
            x = np.array(config.service_network.tray_options)
            bottom = np.zeros(len(x))
            for stage, label in stages:
                values = np.array([r[f"mean_{stage}_wait_mean"] for r in subset])
                ax.bar(x, values, bottom=bottom, label=label, width=0.65)
                bottom += values
            ax.errorbar(x, bottom, yerr=[r["mean_wait_high"]-r["mean_wait_mean"] for r in subset], fmt="none", color="#333333", capsize=4)
            ax.set(title=f"{title} · {config.cashiers} pokladny", xlabel="Samostatná odběrná místa na tácy", xticks=x)
            ax.axhline(config.target_wait, color="#777777", ls="--")
        axes[0].set_ylabel("Průměrné čekání obsloužených [min]")
        axes[1].legend(fontsize=8)
        save(fig, "tacy_a_stanoviste")

        base = next(r for r in summaries if r["scenario"] == f"staggered_c{config.cashiers}")
        names = ["Tácy", *config.service_network.food_names, "Salát", "Pití", "Pokladny"]
        metrics = ["tray_utilization", *[f"food_{i+1}_utilization" for i in range(len(config.service_network.food_names))], "salad_utilization", "drink_utilization", "checkout_utilization"]
        fig, ax = plt.subplots(figsize=(10, 4.7))
        ax.bar(names, [base[m+"_mean"] for m in metrics], yerr=[base[m+"_high"]-base[m+"_mean"] for m in metrics], capsize=4, color="#167d9a")
        ax.set(ylim=(0, 1.05), title="Využití jednotlivých stanovišť · výchozí varianta", ylabel="Podíl dostupné kapacity")
        ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
        save(fig, "vyuziti_stanovist")
