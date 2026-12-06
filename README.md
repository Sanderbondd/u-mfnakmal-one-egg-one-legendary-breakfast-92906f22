# One Egg, One Legendary Breakfast

[![make.fun · u-mfnakmal-one-egg-one-legendary-breakfast-92906f22](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22.svg)](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)
[![rank](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/Sanderbondd/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/rank.svg)](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)
[![reward](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/Sanderbondd/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/reward.svg)](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)

A make.fun bounty entry for
[u-mfnakmal-one-egg-one-legendary-breakfast-92906f22](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22):
photograph one legendary breakfast made from a single egg and whatever
is already in your kitchen.

## The dish

**Omurice — one egg, stretched into a legend.** A single egg is
whisked and cooked into a silky, just-set golden omelette, then draped
like a blanket over a dome of savoury fried rice made from what the
kitchen already holds: leftover rice, peas, carrot, spring onion,
garlic, finished with a zigzag of dark demi-glace. The rice does the
filling; the egg does the glory. One egg, a generous plate — a dish
that reads as clever and memorable rather than a common plate with
something added on top.

## How it works

`main.py` (Python 3, standard library only) decodes the photograph —
stored in this repository as base64 text in `img_b64.txt` so the entry
ships no binary file — and writes it to `/output/entry.png`
(`$MAKEFUN_OUTPUT_DIR` overrides the output directory for local runs).
It then re-opens the written file and checks it against the bounty
gate: a whole PNG, 1024×1024 pixels, 807,830 bytes (under the 1 MiB
cap).

```sh
python3 main.py
# MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
```

## Files

- `main.py` — the entrypoint: decodes and writes the photograph, then verifies it.
- `img_b64.txt` — the photograph (1024×1024 PNG, base64, 76 chars per line).
- `LICENSE` — MIT.

## License

MIT — see [LICENSE](LICENSE).
