"""Can you tell a Legendary Pokémon from its numbers alone?

    python src/study.py        writes results.json, figures/ and docs/data.json

Every score comes from Pokémon the method had not seen. Evolution families stay
together, so a model cannot learn Dratini and then be tested on Dragonite.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score
from sklearn.model_selection import LeaveOneGroupOut, StratifiedGroupKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
STATS = ["hp", "attack", "defense", "sp_attack", "sp_defense", "speed"]
LABELS = {"hp": "HP", "attack": "Attack", "defense": "Defense", "sp_attack": "Sp. Atk",
          "sp_defense": "Sp. Def", "speed": "Speed", "total": "Total"}
REPEATS = 10
INK, GOLD, SLATE, GRID = "#1b2440", "#b87400", "#8494b2", "#dde3ec"


class TotalRule(ClassifierMixin, BaseEstimator):
    """Say "Legendary" when the six stats add up to at least a cut-off.

    The cut-off is the one with the best F1-score on the training Pokémon only.
    """

    def fit(self, X, y):
        total = np.asarray(X).ravel()
        self.classes_ = np.array([0, 1])
        options = np.arange(400, 701, 10)
        self.cutoff_ = int(options[np.argmax([f1_score(y, total >= c) for c in options])])
        return self

    def predict(self, X):
        return (np.asarray(X).ravel() >= self.cutoff_).astype(int)

    def predict_proba(self, X):
        p = 1 / (1 + np.exp(-(np.asarray(X).ravel() - self.cutoff_ + 5) / 20))
        return np.c_[1 - p, p]


def load():
    return pd.read_csv(ROOT / "data" / "pokemon.csv")


def methods():
    forest = lambda: RandomForestClassifier(300, min_samples_leaf=2, random_state=0, n_jobs=-1)
    return {
        "One rule: total stats": (TotalRule(), ["total"]),
        "Logistic regression: six stats": (make_pipeline(StandardScaler(), LogisticRegression()), STATS),
        "Random forest: six stats and total": (forest(), STATS + ["total"]),
        "Random forest: stats and catch rate": (forest(), STATS + ["total", "capture_rate"]),
    }


def out_of_sample(df, model, columns, seed):
    folds = StratifiedGroupKFold(5, shuffle=True, random_state=seed)
    return cross_val_predict(model, df[columns], df["legendary"], groups=df["family"], cv=folds,
                             method="predict_proba")[:, 1]


def score(y, p):
    said = p > 0.5
    return {"f1": f1_score(y, said), "precision": precision_score(y, said),
            "recall": recall_score(y, said), "average_precision": average_precision_score(y, p)}


def run(df):
    y = df["legendary"].to_numpy()
    results, kept = {}, {}
    for name, (model, columns) in methods().items():
        runs = [out_of_sample(df, model, columns, seed) for seed in range(REPEATS)]
        table = pd.DataFrame([score(y, p) for p in runs])
        by_gen = cross_val_predict(model, df[columns], y, groups=df["generation"], cv=LeaveOneGroupOut(),
                                   method="predict_proba")[:, 1]
        results[name] = {"mean": table.mean().round(3).to_dict(), "sd": table.std().round(3).to_dict(),
                         "unseen_generation": {k: round(float(v), 3) for k, v in score(y, by_gen).items()}}
        kept[name] = np.mean(runs, axis=0)
        print(f"{name:38s} F1 {table.f1.mean():.3f} ± {table.f1.std():.3f}   new generation {results[name]['unseen_generation']['f1']:.3f}")
    return results, kept


def family_bootstrap(df, a, b, rounds=2000):
    """95% interval for F1(b) - F1(a), redrawing whole evolution families."""
    rng, y = np.random.default_rng(0), df["legendary"].to_numpy()
    groups = [np.flatnonzero(df["family"] == f) for f in df["family"].unique()]
    diffs = []
    for _ in range(rounds):
        i = np.concatenate([groups[g] for g in rng.integers(0, len(groups), len(groups))])
        diffs.append(f1_score(y[i], b[i] > 0.5) - f1_score(y[i], a[i] > 0.5))
    return [round(float(v), 3) for v in np.percentile(diffs, [2.5, 97.5])]


def style():
    plt.rcParams.update({"figure.dpi": 150, "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
                         "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "axes.edgecolor": GRID,
                         "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left",
                         "axes.titleweight": "bold", "axes.titlesize": 12, "axes.titlepad": 14})


def figure_totals(df):
    fig, ax = plt.subplots(figsize=(8, 4))
    bins = np.arange(170, 731, 10)
    groups = [df.loc[df.legendary == 1, "total"], df.loc[df.legendary == 0, "total"]]
    ax.hist(groups, bins=bins, stacked=True, color=[GOLD, SLATE], label=["Legendary or Mythical", "Everyone else"], rwidth=0.86)
    ax.set_ylim(0, 74)
    ax.axvline(579, color=INK, lw=1.5)
    ax.text(574, 69, "cut-off: 580", ha="right")
    ax.set(xlabel="Total of the six stats", ylabel="Number of species", title="Most Legendaries sit to the right of one line")
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    return fig


def figure_stats(df):
    fig, ax = plt.subplots(figsize=(8, 3.6))
    m = df.groupby("legendary")[STATS].mean()
    for i, s in enumerate(STATS[::-1]):
        a, b = m.loc[0, s], m.loc[1, s]
        ax.plot([a, b], [i, i], color=GRID, lw=5, zorder=1, solid_capstyle="round")
        ax.scatter(a, i, color=SLATE, s=70, zorder=2, label="Everyone else" if i == 0 else None)
        ax.scatter(b, i, color=GOLD, s=70, zorder=2, label="Legendary or Mythical" if i == 0 else None)
        ax.text(b + 2.2, i, f"+{b - a:.0f}", va="center")
    ax.set_yticks(range(6), [LABELS[s] for s in STATS[::-1]])
    ax.set(xlim=(55, 115), xlabel="Average base stat", title="Legendaries are higher in every stat")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout()
    return fig


def figure_scores(results):
    fig, ax = plt.subplots(figsize=(8, 3.2))
    names = list(results)[::-1]
    for i, n in enumerate(names):
        r = results[n]
        ax.plot([r["mean"]["f1"], r["unseen_generation"]["f1"]], [i, i], color=GRID, lw=5, zorder=1)
        ax.errorbar(r["mean"]["f1"], i, xerr=r["sd"]["f1"], fmt="o", color=INK, ms=8, zorder=3, label="Unseen families" if i == 0 else None)
        ax.scatter(r["unseen_generation"]["f1"], i, marker="D", s=52, color="white", edgecolor=INK, lw=1.6, zorder=3,
                   label="Unseen generation" if i == 0 else None)
    ax.set_yticks(range(len(names)), names)
    ax.set(xlim=(0.5, 1), xlabel="F1-score", title="Catch rate helps far more than a bigger model")
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=GRID)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.3, -0.22), ncol=2)
    fig.tight_layout()
    return fig


def main():
    df = load()
    results, p = run(df)
    names = list(results)
    forest = p[names[2]]
    y = df["legendary"].to_numpy()
    out = {
        "species": len(df), "legendary_or_mythical": int(y.sum()), "repeats": REPEATS, "methods": results,
        "cutoff_on_all_data": TotalRule().fit(df["total"], y).cutoff_,
        "f1_forest_minus_rule_95": family_bootstrap(df, p[names[0]], forest),
        "f1_catch_rate_minus_stats_95": family_bootstrap(df, forest, p[names[3]]),
        "forest_false_alarms": df[(forest > 0.5) & (y == 0)].name.tolist(),
        "forest_misses": df[(forest <= 0.5) & (y == 1)].name.tolist(),
        "median_catch_rate": df.groupby("legendary").capture_rate.median().to_dict(),
    }
    (ROOT / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    style()
    for name, fig in {"totals": figure_totals(df), "stats": figure_stats(df), "scores": figure_scores(results)}.items():
        fig.savefig(ROOT / "figures" / f"{name}.png")
    # The page needs: name, six stats, legendary, generation, catch rate
    rows = [[r.name_, *[int(getattr(r, s)) for s in STATS], int(r.legendary), int(r.generation), int(r.capture_rate)]
            for r in df.rename(columns={"name": "name_"}).itertuples()]
    (ROOT / "docs" / "data.json").write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")))
    for k in ("cutoff_on_all_data", "f1_forest_minus_rule_95", "f1_catch_rate_minus_stats_95", "forest_false_alarms", "forest_misses", "median_catch_rate"):
        print(k, out[k])


if __name__ == "__main__":
    main()
