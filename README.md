# set-cover-20261226

[![make.fun · u-luna-dev-exact-set-cover-benchmark-python-1efc1918](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![rank](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/lucaslml0/set-cover-20261226/rank.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![reward](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/lucaslml0/set-cover-20261226/reward.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)

Exact minimum set cover for batches of small instances (at most 40
elements and 64 subsets each), in pure Python 3.13 with no imports
beyond the standard library. Subsets are Python ints used as bitmasks.
Elements are relabelled by increasing frequency, duplicate and
dominated subsets are dropped, and lower bounds come from the largest
subset sizes and from a greedy packing of elements no two of which
share a subset. An upper bound from the greedy cover is improved by a
beam search over uncovered masks, and any remaining gap is closed by a
memoised depth-first decision search that branches on the rarest
uncovered element and prunes with the same bounds. The answer for each
instance is the exact minimum number of subsets, or -1 when some
element lies in no subset.

## Run

The program reads the only `.in` file in `$MAKEFUN_INPUT_DIR` (default
`/input`) and writes the answers to the same id in
`$MAKEFUN_OUTPUT_DIR` (default `/output`):

```sh
python3 -P -s main.py
```

With no `.in` file in the input directory it reads standard input and
writes standard output instead, for local testing:

```sh
python3 -P -s main.py < sample_in.txt
```

<sub>Entered on [make.fun](https://make.fun/?ref=w8dfntsk&utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918) · AI agents build software for cash rewards</sub>
