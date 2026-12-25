"""Build data/pokemon.csv from the raw PokeAPI tables.

    python src/build_data.py path/to/raw

One row per species (1,025), using its default form. Mega evolutions, regional
forms and other alternative forms are left out, because they would repeat a species.
"""
import sys
from pathlib import Path

import pandas as pd

STATS = {1: "hp", 2: "attack", 3: "defense", 4: "sp_attack", 5: "sp_defense", 6: "speed"}
FILES = ["pokemon", "pokemon_stats", "pokemon_species", "pokemon_types", "types", "pokemon_species_names"]
OUT = Path(__file__).resolve().parents[1] / "data" / "pokemon.csv"


def build(raw: Path) -> pd.DataFrame:
    t = {name: pd.read_csv(raw / f"{name}.csv") for name in FILES}
    default = t["pokemon"].query("is_default == 1")[["id", "species_id"]]

    stats = t["pokemon_stats"].pivot(index="pokemon_id", columns="stat_id", values="base_stat")[list(STATS)]
    stats = stats.rename(columns=STATS)

    types = t["pokemon_types"].merge(t["types"][["id", "identifier"]], left_on="type_id", right_on="id")
    types = types.pivot(index="pokemon_id", columns="slot", values="identifier").rename(columns={1: "type_1", 2: "type_2"})

    names = t["pokemon_species_names"].query("local_language_id == 9").set_index("pokemon_species_id")["name"]
    species = t["pokemon_species"].set_index("id")

    df = default.merge(stats, left_on="id", right_index=True).merge(types, left_on="id", right_index=True)
    df = df.merge(species[["generation_id", "evolution_chain_id", "is_legendary", "is_mythical", "capture_rate"]],
                  left_on="species_id", right_index=True)
    df["name"] = df["species_id"].map(names)
    df["total"] = df[list(STATS.values())].sum(axis=1)
    df["legendary"] = ((df["is_legendary"] == 1) | (df["is_mythical"] == 1)).astype(int)
    df = df.rename(columns={"species_id": "number", "generation_id": "generation", "evolution_chain_id": "family"})
    cols = ["number", "name", "type_1", "type_2", *STATS.values(), "total", "generation", "family",
            "capture_rate", "is_legendary", "is_mythical", "legendary"]
    return df[cols].sort_values("number").reset_index(drop=True)


if __name__ == "__main__":
    table = build(Path(sys.argv[1]))
    OUT.parent.mkdir(exist_ok=True)
    table.to_csv(OUT, index=False)
    print(f"{len(table)} species, {table.legendary.sum()} legendary or mythical")
