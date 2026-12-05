"""
Bootstrap test: is vol targeting's edge over buy and hold real, or could it be luck?

Idea: history only happened once, so we make thousands of "alternate histories"
by shuffling chunks of real trading days, run both strategies on each one, and
see how often vol targeting still wins. Needs qbot.py in the same folder.

Run:  python bootstrap.py
"""

import numpy as np
import matplotlib.pyplot as plt
import qbot

N_SIMS = 5000       # number of alternate histories
BLOCK = 20          # days per chunk (keeps calm/jumpy stretches together)
SEED = 42           # fixed so you get the same answer every run
PERIODS = {
    "2010-now": ("2010-01-01", None),
    "1999-2009": ("1999-01-01", "2010-01-01"),
}


def block_indices(n_days, n_sims, rng):
    """Random day orderings built from 20-day chunks of real history."""
    n_blocks = int(np.ceil(n_days / BLOCK))
    starts = rng.integers(0, n_days - BLOCK, size=(n_sims, n_blocks))
    idx = starts[:, :, None] + np.arange(BLOCK)        # each start -> 20 consecutive days
    return idx.reshape(n_sims, -1)[:, :n_days]


def sharpe(returns, rf):
    excess = returns - rf
    return np.sqrt(252) * excess.mean(axis=1) / excess.std(axis=1)


def max_drop(returns):
    values = np.cumprod(1 + returns, axis=1)
    peaks = np.maximum.accumulate(values, axis=1)
    return (values / peaks - 1).min(axis=1)


def test_period(start, end, rng):
    prices = qbot.get_prices(qbot.TICKER, start, end)
    rf_daily = qbot.get_daily_rate(prices.index, start, end)
    df = qbot.add_indicators(prices, rf_daily)

    vol_ret, _, _ = qbot.run_backtest(df, "vol_target")
    vol = vol_ret.to_numpy()
    hold = df["market_return"].to_numpy()
    rf = df["rf"].to_numpy()

    sharpe_diff, drop_diff = [], []
    for _ in range(N_SIMS // 500):                     # 500 at a time to save memory
        idx = block_indices(len(vol), 500, rng)
        # SAME shuffled days for both strategies, so it's a fair head-to-head
        sharpe_diff.append(sharpe(vol[idx], rf[idx]) - sharpe(hold[idx], rf[idx]))
        drop_diff.append(max_drop(vol[idx]) - max_drop(hold[idx]))
    return np.concatenate(sharpe_diff), np.concatenate(drop_diff)


def summarize(values, label):
    # positive = vol_target did better (higher Sharpe, or a smaller worst drop since drops are negative)
    low, high = np.percentile(values, [2.5, 97.5])
    wins = (values > 0).mean()
    print(f"  {label:<22} middle 95%: {low:+.3f} to {high:+.3f}   vol_target wins in {wins:.0%} of histories")


def main():
    rng = np.random.default_rng(SEED)
    print(f"vol_target ({qbot.TARGET_VOL:.0%}) vs buy & hold, {N_SIMS} alternate histories each\n")

    results = {}
    for name, (start, end) in PERIODS.items():
        results[name] = test_period(start, end, rng)
        s, d = results[name]
        print(name)
        summarize(s, "Sharpe difference")
        summarize(d, "Max drop difference")
        print()

    print("If the middle 95% range includes 0, the edge could easily be luck.")

    # histograms
    fig, axes = plt.subplots(2, len(results), figsize=(12, 8))
    for col, (name, (s, d)) in enumerate(results.items()):
        for row, (data, label) in enumerate([(s, "Sharpe: vol_target minus buy & hold"),
                                              (d, "Max drop: vol_target minus buy & hold")]):
            ax = axes[row, col]
            ax.hist(data, bins=60, color="tab:blue", alpha=0.7)
            ax.axvline(0, color="black", linestyle="--", label="no difference")
            low, high = np.percentile(data, [2.5, 97.5])
            ax.axvspan(low, high, color="tab:blue", alpha=0.1, label="middle 95%")
            ax.set_xlabel(label)
            if row == 0:
                ax.set_title(name)
                ax.legend()

    plt.tight_layout()
    plt.savefig("bootstrap.png", dpi=150)
    print("bootstrap.png saved")
    plt.show()


if __name__ == "__main__":
    main()
