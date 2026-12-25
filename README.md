# Legendary Pokémon Analysis

**Can you tell a Legendary Pokémon from its numbers alone?** This study tests a one-line rule against machine learning models on all 1,025 species.

[**Play the game**](https://habibulbashar-dev.github.io/Legendary-Pok-mon-Analysis/) · [**Read the notebook**](Legendary_Pokemon_Analysis.ipynb)

![The game: six stats of a hidden Pokémon, and a chart of every species by total stats](docs/preview.png)

## What I found

| Method | F1, unseen families | F1, unseen generation |
|---|---|---|
| One rule: total stats at or above a cut-off | 0.76 ± 0.02 | 0.77 |
| Logistic regression, six stats | 0.66 ± 0.01 | 0.62 |
| Random forest, six stats and total | 0.75 ± 0.01 | 0.74 |
| **Random forest, stats and catch rate** | **0.92 ± 0.01** | **0.88** |

1. **A bigger model didn't help.** With stats alone, the forest is no better than the rule. The 95% interval for the difference is -0.03 to +0.07.
2. **One more fact did.** Adding the catch rate raised F1 by 0.10 to 0.24. Designers give most Legendaries a very low catch rate, so it is a strong clue, but it doesn't explain what makes a Pokémon Legendary.
3. **The mistakes make sense.** Dragapult and Garchomp look Legendary because their stats are as high. Cosmog is missed because it starts out tiny.

![Average stats of Legendary and other species](figures/stats.png)

## How it was tested

- **“Legendary” means Legendary or Mythical:** 94 of 1,025 species. Always answering “no” would be right 91% of the time, so I report F1 and not accuracy.
- **Unseen families:** five folds, repeated 10 times. An evolution family is never split between training and testing.
- **Unseen generation:** train on eight generations, test on the ninth, for each one in turn.
- **The rule plays fair too:** its cut-off is chosen again inside every training set.
- **Interval:** whole evolution families are redrawn 2,000 times.

## Limits

- With only 94 positive examples, small differences between methods are not reliable.
- Each species appears once, in its default form. Mega evolutions and regional forms are left out.
- The forest's settings were chosen by hand and not tuned.

## Run it

```bash
pip install -r requirements.txt
python src/study.py          # scores, charts and the data for the page
python tests/test_study.py
node tests/core.test.js
python -m http.server -d docs
```

`src/build_data.py` rebuilds `data/pokemon.csv` from the raw [PokéAPI](https://github.com/PokeAPI/pokeapi) tables.

## Licence and credit

The code is under the MIT licence. The data comes from PokéAPI, under [its own licence](data/LICENSE-PokeAPI.md). Pokémon names are trademarks of Nintendo. This is an unofficial study, not connected with Nintendo, Game Freak or The Pokémon Company.
