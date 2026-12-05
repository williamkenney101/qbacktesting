"""
Parameter sensitivity test for vol targeting.

Runs vol_target at many different volatility targets (6% to 24%) in two
periods and checks whether it beats buy and hold across the range, or only
near the 12% I happened to pick. Needs qbot.py in the same folder.

Run:  python sensitivity.py
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import qbot

TARGETS = np.arange(0.06, 0.245, 0.02)          # 6%, 8%, ... 24%
PERIODS = {
    "2010-now": ("2010-01-01", None),
    "1999-2009": ("1999-01-01", "2010-01-01"),  # out of sample
}


def stats(returns, values, rf):
    """Same math as qbot.metrics, but returns numbers instead of text so they can be plotted."""
    years = len(returns) / 252
    cagr = (values.iloc[-1] / values.iloc[0]) ** (1 / years) - 1
    excess = returns - rf
    sharpe = np.sqrt(252) * excess.mean() / excess.std()
    max_drop = (values / values.cummax() - 1).min()
    return cagr, sharpe, max_drop


def test_period(start, end):
    prices = qbot.get_prices(qbot.TICKER, start, end)
    rf_daily = qbot.get_daily_rate(prices.index, start, end)
    df = qbot.add_indicators(prices, rf_daily)

    # buy and hold baseline
    hold_values = qbot.STARTING_CASH * (1 + df["market_return"]).cumprod()
    hold = stats(df["market_return"], hold_values, df["rf"])

    # vol_target at every setting
    rows = []
    for target in TARGETS:
        qbot.TARGET_VOL = target
        returns, values, _ = qbot.run_backtest(df, "vol_target")
        cagr, sharpe, max_drop = stats(returns, values, df["rf"])
        rows.append({"target": target, "annual_return": cagr, "sharpe": sharpe, "max_drop": max_drop})
    return pd.DataFrame(rows), hold


def main():
    results = {}
    for name, (start, end) in PERIODS.items():
        print(f"testing {name}...")
        results[name] = test_period(start, end)

    # table
    for name, (table, hold) in results.items():
        print(f"\n{name}   (buy & hold: return {hold[0]:.1%}, sharpe {hold[1]:.2f}, max drop {hold[2]:.1%})")
        print(f"{'Vol target':<12}{'Return':>10}{'Sharpe':>10}{'Max drop':>11}{'Beats B&H Sharpe?':>20}")
        print("-" * 63)
        for _, r in table.iterrows():
            beats = "yes" if r["sharpe"] > hold[1] else "no"
            print(f"{r['target']:<12.0%}{r['annual_return']:>10.1%}{r['sharpe']:>10.2f}{r['max_drop']:>11.1%}{beats:>20}")

    # charts: one row per metric, one column per period
    metrics = [("sharpe", "Sharpe ratio", 1), ("max_drop", "Max drop", 2), ("annual_return", "Annual return", 0)]
    fig, axes = plt.subplots(3, len(results), figsize=(12, 10), sharex=True)
    for col, (name, (table, hold)) in enumerate(results.items()):
        for row, (key, label, hold_i) in enumerate(metrics):
            ax = axes[row, col]
            ax.plot(table["target"] * 100, table[key], marker="o", label="vol_target")
            ax.axhline(hold[hold_i], color="black", linestyle="--", label="Buy & hold")
            ax.axvline(12, color="gray", alpha=0.3)  # the setting used in qbot.py
            ax.set_ylabel(label)
            if row == 0:
                ax.set_title(name)
                ax.legend()
            if row == 2:
                ax.set_xlabel("Volatility target (%)")

    plt.tight_layout()
    plt.savefig("sensitivity.png", dpi=150)
    print("\nsensitivity.png saved")
    plt.show()


if __name__ == "__main__":
    main()
