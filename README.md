# Word Ladder Blitz

[![make.fun](https://make.fun/badge/u-bryanphan-word-ladder-blitz-fastest-shortest-chain-4c9b19c9.svg)](https://make.fun/bounty/u-bryanphan-word-ladder-blitz-fastest-shortest-chain-4c9b19c9)
[![Rank](https://make.fun/badge/u-bryanphan-word-ladder-blitz-fastest-shortest-chain-4c9b19c9/Tisitan/word-ladder-chain-solver/rank.svg)](https://make.fun/bounty/u-bryanphan-word-ladder-blitz-fastest-shortest-chain-4c9b19c9)
[![Reward](https://make.fun/badge/u-bryanphan-word-ladder-blitz-fastest-shortest-chain-4c9b19c9/Tisitan/word-ladder-chain-solver/reward.svg)](https://make.fun/bounty/u-bryanphan-word-ladder-blitz-fastest-shortest-chain-4c9b19c9)

`main.py` solves every batch in one [make.fun](https://make.fun/bounty/u-bryanphan-word-ladder-blitz-fastest-shortest-chain-4c9b19c9) input file using Python 3.13
and the standard library. Run it with `python3.13 -P -s main.py`.

The runner reads the single `<id>.in` in `/input` and writes `<id>.out`
in `/output`. Set `MAKEFUN_INPUT_DIR` and `MAKEFUN_OUTPUT_DIR` to use
other directories. Each batch starts with a case count. Each case has a
`START END N` header followed by N equal-length words.

Each output line gives the minimum number of single-letter substitutions.
Equal endpoints give 0 even when absent. A missing or unreachable distinct
target gives -1.

## Search

Each row gets one bit, including an extra row for START. Fixed-width slices
extract the letter columns. When a search first needs a letter in a column,
it converts that column to a binary integer marking all matching rows.

For each prefix, `same` marks exact matches and `near` marks rows with at
most one mismatch. With the next letter mask `m`, the new `near` is
`same | (near & m)`. A mismatch can only follow an exact prefix. Filtering
out visited rows removes the current word as well.

Bidirectional BFS expands the smaller complete layer. Before each expansion
the two visited regions are disjoint, so a path must be longer than the sum
of their radii. The first edge between frontiers yields a path exactly one
step longer than that sum. If a frontier empties, no path exists.

## Local grading

From this directory, set `KIT` to the unpacked competition kit and run

```sh
node "$KIT/cli/makefun.mjs" grade-local --kit "$KIT" --bot "$PWD" --driver process --worktree
```
