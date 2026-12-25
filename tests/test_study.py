"""python tests/test_study.py"""
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from study import STATS, TotalRule, load  # noqa: E402

df = load()
assert len(df) == 1025 and df.number.tolist() == list(range(1, 1026)) and df.name.is_unique
assert df[STATS].notna().all().all() and (df[STATS].sum(axis=1) == df.total).all()

known = df.set_index("name")
assert known.loc["Bulbasaur", STATS].tolist() == [45, 49, 49, 65, 65, 45]
assert known.loc["Mewtwo", STATS].tolist() == [106, 110, 90, 154, 90, 130]
assert known.loc["Dratini", "family"] == known.loc["Dragonite", "family"]

# No evolution family is ever in both training and test
for seed in range(10):
    for a, b in StratifiedGroupKFold(5, shuffle=True, random_state=seed).split(df, df.legendary, df.family):
        assert not set(df.family.iloc[a]) & set(df.family.iloc[b])

rule = TotalRule().fit([[400], [500], [600], [700]], np.array([0, 0, 1, 1]))
assert rule.predict([[500], [600]]).tolist() == [0, 1]
assert ((rule.predict_proba([[590], [600], [610]])[:, 1] > 0.5) == rule.predict([[590], [600], [610]])).all()

r = json.loads((ROOT / "results.json").read_text())
assert r["species"] == 1025 and r["cutoff_on_all_data"] == 580
print("data and study: all passed")
