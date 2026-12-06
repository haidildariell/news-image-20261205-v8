# The World in One Image — Saturday, 5 December 2026

[![make.fun](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/haidildariell/news-image-20261205-v8/rank.svg)](https://make.fun/bounty/news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/haidildariell/news-image-20261205-v8/reward.svg)](https://make.fun/bounty/news-image-20261205)

Entry for the [make.fun bounty "Sum up 5 December's world news in one image"](https://make.fun/bounty/news-image-20261205).

`main.py` (Python 3.13, standard library only, no PIL) draws a 1024x1024
front page: masthead "THE WORLD IN ONE DAY" for Saturday 5 December 2026,
a "SATURDAY IN NUMBERS" strip, a HERO ROW of three big cards (Ukraine power
cuts, Gaza floods, Gambia election), ten compact cards, a world map with
numbered pins 1-13, an "ALSO ON SATURDAY 5 DECEMBER" strip of 16 items, a
DATE CHECK strip (4 December stories kept out of the main cards), and a
chip legend. All 29 stories are dated Saturday 5 December 2026 and sourced
(Reuters, AP, AFP, Bloomberg, PTI, FIDE, UN, WMO). Every card is drawn by
code with a proportional stroke font; no photos, no network, deterministic
output.

Run it:

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
# writes out/entry.png (1024x1024, deterministic across runs)
```

## License

MIT — see LICENSE.
