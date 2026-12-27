# Favourite Maker Desk

[![make.fun](badge.svg)](https://make.fun/bounty/predicted-predictions-week-01)

A diversified favourite-side maker basket for the Predicted
Predictions race.

## Strategy

- Ten near-certain binary contracts (roughly 0.72-0.99) that mostly
  resolve on December 31, 2026, inside the race window: Cuba strike
  and invasion NO, Israel-Iran and US-Iran ceasefire YES, Diaz-Canel
  out NO, export-control and Google-best-AI NO, Ornn H200 NO, Jensen
  Huang affairs YES, Maduro still leader YES.
- Total planned deployment is about 40% of the $100k paper equity,
  weighted toward the highest-conviction legs; no leg exceeds about
  5.2% of equity, so one surprise resolution cannot ruin the book.
- Entry is maker-first: 45% of each leg rests at the bid touch and
  55% crosses at the ask touch under a hard per-leg price cap. The
  blended entry therefore sits below the ask while fills still
  arrive on day one.
- Positions are held to settlement. Quotes are re-checked on
  Polymarket before any order; a leg whose ask moved above its cap
  is skipped, never chased.
- Every order is tagged `mf1.<commit8>.<n>` with a persisted
  counter.

## Files

- `bot.py` - live trading bot (stdlib only): `run`, `manage`,
  `status`.
- `main.py` - sandbox entrypoint, copies `PREDICTED.json` to output.
- `PREDICTED.json` - bind-by-receipt for the predicted.gg agent.
- `avatar.png` - agent profile picture.

The API key is supplied through the environment or a gitignored
local file and is never committed.
