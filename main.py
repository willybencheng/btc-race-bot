"""Breakout trend bot for agent-fun/bars-replay/v1 (cbBTC/USDC, 1-minute bars).

Strategy (long only, one position, full size):
  * Entry: the latest close breaks above the highest high of the previous 60
    bars AND the trailing 30-bar return is above +50 bps. The breakout alone
    is not enough: in a flat market the price keeps nicking new 60-bar highs
    by a few bps and each of those is a losing trade once the ~45 bps
    round-trip cost (4 bps fee, 2 bps slippage, ~16 bps of pool impact a leg
    at the depth this window trades at) is paid. The +50 bps momentum bar
    keeps the bot out of flat chop and lets it in only when a real move is
    under way, so it trades rarely and only on conviction. The +50 bps bar
    was chosen over +20 (which still buys flat-market noise) and +80 (which
    waits too long and misses the move); +40 to +60 all behave the same on
    the dev window, so the choice sits on a plateau, not a spike.
  * Exit: the whole position is sold when the close falls 100 bps below the
    highest close seen since entry (trailing stop), or when the position is
    worth 150 bps less than its cost (hard stop, a safety net that the
    trailing stop normally reaches first). No take-profit: a real trend is
    ridden to its end and the window's final flatten closes it. The 100 bps
    trailing stop is the working exit: tight enough to bank most of a
    200-300 bps swing before the market gives it back, loose enough not to
    be shaken out by ordinary 1-minute noise. A 70 bps stop gets whipsawed
    (six trades, a loss); 85-115 bps all bank $20-23 on the dev window, so
    100 bps sits in the middle of that plateau.
  * No new entries after seq 1400, so a late fill still has room to run.
  * Never trades during warmup, and never before 61 bars of history exist.

Everything is integer arithmetic on the raw bar values, so two runs on the
same bars give the same orders. No network, no wall clock, no files, no
randomness: the bot only reads the hello and each batch it is sent.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
LOOKBACK_BARS = 60        # Donchian window: highest high of the previous hour
RETURN_BARS = 30          # momentum confirmation window
RETURN_MIN_BPS = 50       # trailing 30-bar return must beat +50 bps
TRAIL_BPS = 100           # trailing stop: 1% below the peak close since entry
STOP_BPS = 150            # hard stop: 1.5% below the position's cost
LAST_ENTRY_SEQ = 1400     # no new entries in the final stretch of the window
MAX_SLIPPAGE_BPS = 100    # 1% past the close the order was decided on
# Scale factor turning a position's cost back into an average fill price:
# price = cost * 10**(qty_scale + price_scale - quote_scale) / qty
#       = cost * 10**(8 + 5 - 6) / qty = cost * 10**7 / qty.
PRICE_FACTOR = 10**7

_closes = []              # closes, in bar order
_highs = []               # highs, in bar order
_peak_since_entry = None  # highest close seen while holding, raw price units


def _highest_high(n):
    # Highest high of the previous n bars, NOT including the current bar:
    # the current bar's high is always >= its close, so including it could
    # never let a close break above it.
    window = _highs[-n - 1:-1]
    best = window[0]
    for v in window:
        if v > best:
            best = v
    return best

def on_batch(state, batch):
    global _peak_since_entry
    for bar in batch["bars"]:
        if bar["symbol"] != SYMBOL:
            continue
        _closes.append(int(bar["c"]))
        _highs.append(int(bar["h"]))

    # Warmup bars are for building history only: any order decided on one is
    # rejected, so send none. Also wait until the lookback is fully seeded.
    if state.warming_up or len(_closes) < LOOKBACK_BARS + 1:
        return []

    held = state.positions.get(SYMBOL)
    if held is not None and held.qty > 0:
        close = _closes[-1]
        if _peak_since_entry is None:
            # First bar after the fill: seed the peak from the average fill
            # price implied by the position's cost (cost * PRICE_FACTOR / qty).
            _peak_since_entry = held.cost * PRICE_FACTOR // held.qty
        if close > _peak_since_entry:
            _peak_since_entry = close
        # Trailing stop: close 100 bps under the peak since entry.
        trail_hit = close * 10000 < _peak_since_entry * (10000 - TRAIL_BPS)
        # Hard stop: position worth 150 bps under its cost.
        value = state.value(SYMBOL, held.qty)
        stop_hit = value * 10000 < held.cost * (10000 - STOP_BPS)
        if trail_hit or stop_hit:
            _peak_since_entry = None
            return [{"side": "sell", "symbol": SYMBOL, "qty": held.qty,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        return []

    # Flat: look for a momentum-confirmed breakout entry.
    _peak_since_entry = None
    if state.seq > LAST_ENTRY_SEQ:
        return []
    close = _closes[-1]
    prev_high = _highest_high(LOOKBACK_BARS)
    if close <= prev_high:
        return []
    # Momentum confirmation: trailing 30-bar return above +50 bps.
    ago = _closes[-1 - RETURN_BARS]
    if (close - ago) * 10000 <= ago * RETURN_MIN_BPS:
        return []
    cash = state.cash
    min_notional = int(state.hello["fees"]["min_notional_quote_units"])
    if cash < min_notional:
        return []
    room = state.weight_room(SYMBOL)
    notional = cash if cash < room else room
    if notional < min_notional:
        return []
    return [{"side": "buy", "symbol": SYMBOL, "notional_quote_units": notional,
             "max_slippage_bps": MAX_SLIPPAGE_BPS}]


makefun_bars.run(on_batch)
