# Trading backtesting

A program that tests four trading strategies on the SPY. Each is compared against buy and hold.
Try running it yourself! Change start and end date, then the market in the settings section at the top. (Don't use for trading advice...)

## Requirements
yfinance, pandas, matplotlib, numpy
or run this in terminal:
```
pip install yfinance pandas matplotlib numpy
```

to launch, run this:
```
python qbot.py / python3 qbot.py 
```

to run the robustness checks:
```
python sensitivity.py / python3 sensitivity.py
python bootstrap.py / python3 bootstrap.py
```

## How it works

1. Downloads daily SPY prices from Yahoo Finance using yfinance
2. Each strategy decides each day how much of the portfolio to hold in SPY (0% to 100%), with rest as cash
3. Starts with a given value (base is 10,000), goes through history and checks value of portfolio
4. Reports total return, annual return, Sharpe ratio, and maximum drop for all 4 different strategies -> all compared to buy and hold

## Other information

- Avoids lookahead bias. A signal computed from today's closing price is only traded the next day, since in real life you can't trade at a price you haven't seen!
- Miscellaneous costs. Every buy or sell is charged 0.1%, so strategies that trade often pay for it.
- Cash not in the market earns interest from the 3 month US treasury bill (the Sharpe ratios are measured against that rate)

## The strategies

| Strategy | Rule | Idea |
|---|---|---|
| `crossover` | Hold SPY when the 50-day moving average is above the 200-day | Goes for long-term uptrends |
| `above_200` | Hold SPY when the price is above the 200-day moving average | Same idea as crossover, reacts faster |
| `vol_target` | Hold less SPY when recent volatility is high, more when low | Crashes come with volatility spikes |
| `rsi_dip` | Buy when RSI drops below 30, sell above 70 | Hoping dips bounce back |

## Results: 2010–2026

| Strategy | Annual return | Sharpe ratio | Max drawdown |
|---|---|---|---|
| Buy & hold | 14.3% | 0.78 | -33.7% |
| **vol_target** | 11.0% | **0.85** | **-15.1%** |
| above_200 | 10.4% | 0.78 | -19.9% |
| crossover | 9.6% | 0.61 | -33.7% |
| rsi_dip | 9.5% | 0.64 | -28.3% |

No strategy beat the buy and hold. 2010–2026 was a pretty strong market, so sitting out of it for any amount of time risks profits.

I found that volatility had the best results overall. Its worst loss was less than half of the buy and hold, and its Sharpe ratio was a little bit higher. It works because the market crashes come with sudden jumps in volatility.

The moving-average crossover did the worst of the trend strategies, as moving averages lag. In the 2020 COVID crash, the 50-day average did not cross below the 200-day until most of the drop had already happened, so it takes the loss and misses the comeback. 

RSI dip-buying finished last. It sells once the market looks "overbought," which in this market means selling during strong uptrends.

## Out-of-sample test: 1999–2009

There's also the problem of overfitting. To check, I ran the best strategy (vol target) on a decade it was never tested on, which includes some pivotal moments like the dot-com crash and the 2008 financial crisis.

| Strategy | Annual return | Sharpe ratio | Max drawdown |
|---|---|---|---|
| Buy & hold | 0.6% | 0.02 | -55.2% |
| vol_target | 1.0% | -0.08 | -38.4% |

- The drawdown advantage did hold up, with the worst loss being 30% smaller than buy and hold.
- The Sharpe advantage did not though, vol targeting had a slightly lower Sharpe than buy and hold here, so the small edge in 2010–2026 probably had some luck based factors.
- Both the Sharpe ratios are very close to zero as the treasury bills paid ~3% for the decade this was tested on, more than each strategies' profits. Holding cash actually would've won.
- It protected less against the dot-com crash because that decline was slow and grinding over nearly three years. The market did not have any intense volatility, so the strategy stayed partly invested.

## Sensitivity test

For volatility targeting I chose a target percentage of 12%. To prevent building around a percentage that could be working by luck, I reran it through both periods from 6% to 24%.
![Sensitivity test](sensitivity.png)
For the test shown above, every setting had a smaller worst loss compared to the buy and hold, in both periods, but the Sharpe is weak. In the years 2010 and onwards runs that targeted 12% and above beat buy and hold, but by marginal amounts (0.03-0.05). In 1999-2009, nothing beat buy and hold. Overall, there seems to be no 'best percentage' as lower targets worked in 1999-2009 due to spending more time in cash, while higher targets did better for 2010 on. Its entirely market dependent.

## Bootstrap test

The sharpe edge that volatility targeting provides could've also come from some lucky/variable days, so this test simulates 5000 different histories by shuffling several 20-day chunks of trading days, then runs both buy-and-hold and volatility targeting on the same one. Chunks are 20 days to keep volatile and calm stretches together.
![Bootstrap test](Bootstrap.png)

|  | 2010-2026 | 1999-2009 |
|---|---|---|
| Vol targeting had higher Sharpe | 61% of 5000 | 19% of 5000 |
| Vol target had smaller worst loss | 99% of 5000 | 100% of 5000 |

The drawdown advantage is definitely prevalent, but the Sharpe is not close to being statistically significant, being in the range that luck can produce.

## Conclusion

Volatility targeting reduced the worst loss in both periods tested (by 55% in 2010–2026 and by 30% in 1999–2009) at every setting and in 99-100% of the history simulations. But its risk adjusted return advantage was not able to hold up and became indistinguishable from luck in the boostrap. Overall, its reliable to reduce risk, and protects best against sudden crashes rather than slow declines (as stated above).

## Limitations

- Tested on one only one asset (SPY) and only two time periods
- The taxes were not modeled at all. Typically the active strategies would pay more in tax than the buy-and-hold because of they would sell more often.
- Strategy settings other than volatility targetting (50/200 days, RSI 30/70) were not optimized/tested for sensitivity.
- Bootstrap test shuffles 20-day chunks, which works well compared to single days, but can't replicate declines that occur over years. Really only tests how the strategy works short term.

## Next steps

- Hold bonds instead of cash when out of the market
- Test on other assets (international stocks, bonds, gold)
- Combine signals, for example trend plus volatility. These strategies only really focused on one parameter.
- Run the strategy live with (simulated!) money through a broker API


