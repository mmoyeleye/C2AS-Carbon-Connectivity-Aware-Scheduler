from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sim import experiment

RESULTS = Path(__file__).resolve().parent.parent / "results"
RESULTS.mkdir(exist_ok=True)

INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
# fixed colour per scheduler, same in every figure
COLOURS = {"C2AS": "#257de0", "latency_first": "#f47230", "carbon_only": "#00b894", "random": "#f2a600"}
LABELS = {"C2AS": "C2AS", "latency_first": "Latency-first", "carbon_only": "Carbon-only", "random": "Random"}
ORDER = ["C2AS", "latency_first", "carbon_only", "random"]

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
    "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False,
})


def clean(ax):
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


# ---------- Figure 1: scheduler comparison ----------
def fig_comparison():
    df = experiment(n_seeds=30, accuracy=0.9)
    g = df.groupby("scheduler")
    mean, sd = g.mean(numeric_only=True), g.std(numeric_only=True)
    panels = [("carbon_kg", "Carbon emitted (kg CO2)", "{:.1f}", None),
              ("completion", "Jobs completed (fraction)", "{:.2f}", (0, 1.15)),
              ("latency_ms", "Mean latency (ms)", "{:.0f}", None)]
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.4), sharey=True)
    for ax, (col, title, fmt, xlim) in zip(axes, panels):
        for k, name in enumerate(ORDER):
            v, e = mean.loc[name, col], sd.loc[name, col]
            ax.barh(k, v, height=0.55, color=COLOURS[name])
            ax.errorbar(v, k, xerr=e, color=INK, linewidth=1, capsize=2.5)
            ax.text(v + e + 0.02 * mean[col].max(), k, fmt.format(v), va="center", fontsize=9, color=INK)
        ax.set_title(title, loc="left", fontsize=10, color=INK)
        ax.set_yticks(range(len(ORDER)))
        ax.set_yticklabels([LABELS[n] for n in ORDER])
        ax.invert_yaxis()
        if xlim:
            ax.set_xlim(*xlim)
        else:
            ax.set_xlim(0, mean[col].max() * 1.25)
        clean(ax)
    fig.suptitle("Synthetic prototype: 200 jobs, 30 random worlds, forecast accuracy 0.9. Bars show mean, whiskers 1 SD.",
                 x=0.01, ha="left", fontsize=9, color=MUTED)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(RESULTS / "fig1_scheduler_comparison.png", dpi=200, facecolor="white")
    df.to_csv(RESULTS / "main_experiment.csv", index=False)


# ---------- Figure 2: effect of forecast accuracy ----------
def fig_forecast():
    accs = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    rows = []
    for a in accs:
        d = experiment(n_seeds=30, accuracy=a)
        rows.append(d.assign(accuracy=a))
    allr = pd.concat(rows)
    allr.to_csv(RESULTS / "forecast_sweep.csv", index=False)
    c = allr[allr.scheduler == "C2AS"].groupby("accuracy")[["carbon_kg", "completion"]].agg(["mean", "std"])
    base = allr.groupby("scheduler")[["carbon_kg", "completion"]].mean()

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.6))
    for ax, col, title, refs in [
        (a1, "completion", "Jobs completed (fraction)", ["latency_first", "carbon_only"]),
        (a2, "carbon_kg", "Carbon emitted (kg CO2)", ["carbon_only"]),
    ]:
        m, s = c[col]["mean"], c[col]["std"]
        ax.fill_between(accs, m - s, m + s, color=COLOURS["C2AS"], alpha=0.15, linewidth=0)
        ax.plot(accs, m, color=COLOURS["C2AS"], linewidth=2, marker="o", markersize=5,
                markeredgecolor="white", markeredgewidth=1.2)
        for r in refs:
            y = base.loc[r, col]
            ax.axhline(y, color=COLOURS[r], linewidth=1.5, linestyle=(0, (5, 3)))
            ax.text(0.5, y, f" {LABELS[r]} ({y:.2f})" if col == "completion" else f" {LABELS[r]} ({y:.1f})",
                    color=INK, fontsize=9, va="bottom")
        ax.text(accs[-1], m.iloc[-1], "  C2AS", color=INK, fontsize=9, va="center")
        ax.set_title(title, loc="left", fontsize=10, color=INK)
        ax.set_xlabel("Connectivity forecast accuracy")
        ax.set_xlim(0.48, 1.08)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
    a1.set_ylim(0.6, 1.0)
    a2.set_ylim(30, 55)
    fig.suptitle("C2AS as the connectivity forecast gets worse. Line: mean over 30 worlds, band: 1 SD. "
                 "Latency-first carbon (107.8 kg) is off the right-hand scale.",
                 x=0.01, ha="left", fontsize=9, color=MUTED)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(RESULTS / "fig2_forecast_accuracy.png", dpi=200, facecolor="white")


if __name__ == "__main__":
    fig_comparison()
    fig_forecast()
    print("saved to", RESULTS)