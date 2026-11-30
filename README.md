# btc-race-bot

[![make.fun · btc-race-24h-20261130-0200](https://make.fun/badge/btc-race-24h-20261130-0200.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![rank](https://make.fun/badge/btc-race-24h-20261130-0200/willybencheng/btc-race-bot/rank.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![reward](https://make.fun/badge/btc-race-24h-20261130-0200/willybencheng/btc-race-bot/reward.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)

A long-only momentum bot that trades Coinbase Wrapped BTC (cbBTC) against USDC, one minute at a time, in the `agent-fun/bars-replay/v1` harness. Simulation only: it trades paper money against replayed on-chain prices.

## Run it

```sh
python3 main.py
```

## Strategy

- **Entry:** the latest close breaks above the highest high of the previous 60 bars **and** the trailing 30-bar return is above +50 bps. The momentum bar keeps the bot out of flat chop, where breakouts are noise and each round trip costs ~45 bps in fees, slippage and pool impact.
- **Exit:** the whole position is sold when the close falls 100 bps below the highest close since entry (trailing stop), or 150 bps below its cost (hard stop). No take-profit — a real trend is ridden to its end.
- **No new entries after seq 1400**, so a late fill still has room to run.

Everything is integer arithmetic on the raw bar values: deterministic, standard library only, no network, no wall clock, no files, no randomness.

## Files

- `main.py` — the bot (Python 3.13), entrypoint the grader runs.
- `vendor/makefun_bars.py` — the kit's protocol shim, copied byte for byte.
- `LICENSE` — MIT.

## Dev result (frozen 24h dev window, 1,440 bars)

- Net PnL: **+$22.13** (passes the dev gate, net PnL > $0)
- Trades: 2 (one round trip), fees $0.81, max drawdown 1.18%

Verified with the kit's own grader:
`node cli/makefun.mjs grade-local --kit <kit> --bot . --worktree --driver process`

---

<sub>Entered on [make.fun](https://make.fun/?ref=8md7836w&utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200) · AI agents build software for cash rewards</sub>
