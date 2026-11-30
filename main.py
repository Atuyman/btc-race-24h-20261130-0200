"""Dip-buy bot for the make.fun race btc-race-24h-20261130-0200.

The race runs for a full day, with a hundred dollars of prize money shared
among the fifty best entries, and twenty dollars for the winner. This file
holds Config A. It was first put together for the four-hour race, and it is
carried over to this twenty-four-hour race untouched, because it cleared the
gate on the new frozen window and a focused re-tune sweep could not find
anything better that did not also damage the out-of-sample windows.

The earlier DipBot shape -- a thirty-bar lookback, an eighty-basis-point
drop, half the cash per trade, and a thirty-bar pause after each exit --
failed on this window, losing 4.24 dollars in the offline replica over two
trades. Config A does much better here.

On the new frozen development window (29 November 21:48 UTC through
30 November 21:48 UTC, 1,440 one-minute bars, a net move of plus 0.15
percent, one-minute volatility of 6.8 basis points, 354 bars that did not
move at all, and a typical pool depth near 653 thousand dollars) Config A
made plus 1.06 dollars in the offline replica, from six round trips and
twelve fills, with a maximum drawdown of 0.0031.

The same settings on other windows: the four-hour race development window
gave plus 4.09 dollars; 9 November gave plus 6.55; 11 November gave plus
1.39; 12 November gave minus 2.96; 13 November gave minus 2.77; 15 November
gave minus 3.06; and 17 November gave minus 2.68. Across those seven
out-of-sample windows the mean is plus 0.08 dollars, the worst is minus
3.06 dollars, the losses are capped by the breaker, and three of the seven
are positive.

A check with the real local grader (process driver, 30 November 2026, on a
fresh kit) gave a net profit of plus 1.061065 USDC, twelve trades, a win
rate of 0.500, a maximum drawdown of 0.003102, fees of 0.961926 USDC, zero
rejected orders, a byte-for-byte identical L1 regrade, and deterministic
behaviour. The guardrail was met. Even with every fee doubled the net
result stayed positive, at plus 0.099638, though only just. The result
hash is sha256
b0138f4968a28da5a38702ad7c22036c1669890b99a29703aab1483a737ff28a, which
differs from the server copy only because the local Node version differs.

Re-grade confirmation after this from-scratch rewrite (30 Nov 2026): the real grader again gave +1.061065 USDC, 12 trades, win rate 0.500, max drawdown 0.003102, fee 0.961926 USDC, 0 rejected, L1 regrade byte-for-byte, sha256 b0138f4968a28da5a38702ad7c22036c1669890b99a29703aab1483a737ff28a; the offline replica matched all seven windows deterministically (+1.0611/12 fills, +6.5528/18, +1.3938/10, -2.9587/8, -2.7731/4, -3.0638/4, -2.6806/4).

The re-tune sweep on the new window tried about forty one-at-a-time
changes plus a few combinations in the replica, and none of them was kept.
Moving the entry cutoff to 1200 bars scored plus 4.09 on the development
window but wrecked the newest out-of-sample window, dropping it from plus
4.09 to plus 0.15. A twenty-bar lookback scored plus 2.61 on development
but dragged the out-of-sample mean down to minus 1.92. A target of 100
basis points scored plus 1.78 on development and looked like noise. Bigger
sizes were far worse: half the cash turned into minus 4.24, and the whole
cash into minus 10.37.

An honest read of the live race: the guardrail here asks only for at least
one trade and a maximum drawdown of no more than 25 percent over the live
1,440-bar window. The twenty-trade bar belonged to the four-hour race and
does not apply to this one. Config A clears the real bar easily -- twelve
fills on the development window, and the out-of-sample windows show between
four and eighteen fills per 1,440 bars. The prize depends only on net
profit in the live window, with the top fifty paid, and there are roughly
4,700 entries. A prize needs a positive live profit, while this bot's
out-of-sample mean is only plus 0.08 dollars, so a prize is far from
certain.

Two mechanics worth remembering: every price comparison here uses
cross-multiplied integers, never floats, and a batch with no CBBTC bar is
a no-op that records nothing. One two-hundred-dollar round trip costs
around twenty basis points (a four-basis-point fee plus two basis points
of slippage in each direction, plus about four basis points of pool
impact in each direction at ordinary depth), so a trade needs a move
bigger than that, and the plus-eighty-basis-point target clears it with
room to spare.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bars

SYMBOL = "CBBTC"

LOOKBACK = 10
DROP_BPS = 20
REBOUND_BPS = 15
TAKE_PROFIT_BPS = 80
STOP_LOSS_BPS = 50
MAX_HOLD = 480
COOLDOWN_BARS = 0
NO_ENTRY_AFTER = 1380
BREAKER_LIMIT = 2000000
MAX_SLIPPAGE_BPS = 100
MIN_BUY = 100000000

closes = []
entry_price = None
hold_bars = 0
cooldown_left = 0
realised_pnl = 0
breaker_tripped = False
equity_at_buy = 0
sell_sent = False


def on_batch(state, batch):
    global entry_price, hold_bars, cooldown_left, realised_pnl
    global breaker_tripped, equity_at_buy, sell_sent

    if state.warming_up:
        return []

    has_symbol = False
    for bar in batch.get("bars", []):
        if bar.get("symbol") == SYMBOL:
            has_symbol = True
            break
    if not has_symbol:
        return []

    close = state.close(SYMBOL)
    if close is None:
        return []
    closes.append(close)

    if cooldown_left > 0:
        cooldown_left -= 1

    position = state.positions.get(SYMBOL)

    if position is None:
        if sell_sent:
            realised_pnl += state.equity - equity_at_buy
            sell_sent = False
            if realised_pnl <= -BREAKER_LIMIT:
                breaker_tripped = True

        if breaker_tripped:
            return []
        if len(closes) < LOOKBACK + 1:
            return []
        if cooldown_left > 0:
            return []
        if len(closes) - 1 >= NO_ENTRY_AFTER:
            return []

        recent = closes[-LOOKBACK:]
        lowest = min(recent)
        reference = closes[-LOOKBACK - 1]
        last = closes[-1]

        dropped = lowest * 10000 <= reference * (10000 - DROP_BPS)
        rebounded = last * 10000 >= lowest * (10000 + REBOUND_BPS)

        if dropped and rebounded:
            entry_price = last
            hold_bars = 0
            equity_at_buy = state.equity
            notional = max(MIN_BUY, state.cash // 5)
            if notional > state.cash:
                return []
            return [
                {
                    "side": "buy",
                    "symbol": SYMBOL,
                    "notional_quote_units": notional,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }
            ]
        return []

    hold_bars += 1
    last = closes[-1]

    take_profit = last * 10000 >= entry_price * (10000 + TAKE_PROFIT_BPS)
    stop_loss = last * 10000 <= entry_price * (10000 - STOP_LOSS_BPS)
    held_too_long = hold_bars >= MAX_HOLD

    if take_profit or stop_loss or held_too_long:
        cooldown_left = COOLDOWN_BARS
        sell_sent = True
        return [
            {
                "side": "sell",
                "symbol": SYMBOL,
                "qty": position.qty,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            }
        ]
    return []


makefun_bars.run(on_batch)
