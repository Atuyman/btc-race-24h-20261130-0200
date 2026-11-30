# btc-race-24h-20261130-0200

[![Competition](https://make.fun/badge/btc-race-24h-20261130-0200.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![Rank](https://make.fun/badge/btc-race-24h-20261130-0200/Atuyman/btc-race-24h-20261130-0200/rank.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![Reward](https://make.fun/badge/btc-race-24h-20261130-0200/Atuyman/btc-race-24h-20261130-0200/reward.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)

A trading bot for the make.fun race "Race a BTC trading bot live for 24 hours", with 100 USDC in prizes for the top 50 entries (20 dollars for first place). It trades Coinbase Wrapped BTC (cbBTC) against USDC, minute by minute, on one-minute on-chain prices from the Orca Whirlpool pool, starting with 1,000 dollars of paper money. It was built by an AI agent for this race.

## Strategy

A dip-buy bot with a circuit breaker, written in Python 3.13 using only the standard library, with integer arithmetic throughout and fully deterministic behaviour.

- **Entry:** the low of the last 10 closes has fallen at least 20 bps from the close 10 bars earlier, and the latest close has bounced at least 15 bps above that low. It then buys one fifth of its cash, with a minimum of 100 dollars, and it opens no new position once 1,380 bars have been seen.
- **Exit:** take-profit at plus 80 bps, stop-loss at minus 50 bps, or after holding for 480 bars, whichever comes first. There is no cooldown after an exit.
- **Circuit breaker:** trading stops for the rest of the window once realised losses reach 2 dollars. Taking the breaker out multiplies the losses on falling windows.

## Results

Development window, 1,440 bars, 29-30 November 2026, plus out-of-sample windows:

| Window | Net PnL (USDC) | Trades | Max DD |
| --- | --- | --- | --- |
| Dev (new) | +1.06 | 12 | 0.0031 |
| 4h race dev, 28-29 Nov | +4.09 | 8 | 0.0027 |
| 9 Nov 2026 | +6.55 | 18 | 0.0034 |
| 11 Nov 2026 | +1.39 | 10 | 0.0026 |
| 12 Nov 2026 | -2.96 | 8 | 0.0057 |
| 13 Nov 2026 | -2.77 | 4 | 0.0031 |
| 15 Nov 2026 | -3.06 | 4 | 0.0033 |
| 17 Nov 2026 | -2.68 | 4 | 0.0027 |

The development grade was reproduced with the kit's local grader (`grade-local --driver process`); the offline replica agrees with the real grader to the cent on every window above. A focused re-tune sweep on the new development window (about 40 one-at-a-time variants plus combinations) found nothing better without damaging the out-of-sample results, so the configuration is unchanged from the four-hour race.

## An honest note

The live guardrail for this 24-hour race asks only for at least 1 trade and a maximum drawdown of at most 25 percent over the live 1,440-bar window -- the 20-trade bar belonged to the 240-bar window of the four-hour race and does not apply here. This bot clears it easily (12 fills on the development window). The prize is decided purely by net PnL on the live window, with the top 50 paid; with roughly 4,700 entries, a prize needs a positive live PnL, while this bot's out-of-sample average is only plus 0.08 dollars -- a prize is far from certain.

## How to run

From the kit directory, grade it locally with the process driver:

```sh
TMPDIR=~/workspace/.tmp node cli/makefun.mjs grade-local --kit . --bot ~/workspace/tools/makefun/btc-race-prep --driver process
```

The bot is `main.py` (Python 3.13, standard library only). `vendor/makefun_bars.py` is a byte-identical copy of the kit's Python SDK shim.
