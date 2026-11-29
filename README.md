[![make.fun · news-image-20261128](https://make.fun/badge/news-image-20261128.svg)](https://make.fun/bounty/news-image-20261128?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)
[![rank](https://make.fun/badge/news-image-20261128/fadliferdian74-lgtm/news-image-20261128/rank.svg)](https://make.fun/bounty/news-image-20261128/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)
[![reward](https://make.fun/badge/news-image-20261128/fadliferdian74-lgtm/news-image-20261128/reward.svg)](https://make.fun/bounty/news-image-20261128?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)

# Saturday 28 November 2026 — The World in One Day

One broadsheet image summing up Saturday 28 November 2026: 36 stories,
each first reported that day, with 13 illustrated panels, a dot-grid world
map with numbered pins, an hour-by-hour UTC timeline, the day in numbers,
and a date-check box naming the stories deliberately left out because they
were first reported earlier or had not happened yet.

## Verification

Every story was first reported on 28 November 2026 and is verified by at
least two independent credible sources; each story's sources are printed
directly beneath it on the page. Stories whose 28 November news is a
reaction to an earlier event (the Myanmar school strike of 26 November,
first reported 28 November; the UN condemnation of the Kuwait drone attack;
the MSF condemnation of the Gaza clinic strike) are worded so the 28
November news is what is shown. The claim in the Iran drone story is
Iranian-only and unconfirmed, and the page says so.

## Run

```sh
~/workspace/news-image-kit/venv/bin/python build.py   # renders entry.png (1024x1024)
MAKEFUN_OUTPUT_DIR=out python3 main.py                # copies entry.png to out/
```

`main.py` uses only the Python standard library and writes identical bytes
on every run. `build.py` draws the whole page in code (flat editorial SVG
scenes, a hand-authored simplified world map) and renders it with CairoSVG
and Pillow.

## Limitations

The world map is a simplified dot-grid drawn from coarse hand-authored
continent outlines, so pins are approximate, not surveyed coordinates.
Casualty figures follow the sources as reported and are shown as ranges
where the sources disagree.
