import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import yfinance as yf

# settings ---
TICKER = "SPY"          # s&p 500
START = "2010-01-01"    # when the strategy starts trading from on the given ticker
END = "2026-01-01"      # write None for today
SHORT_WINDOW = 50       # fast avg (days)
LONG_WINDOW = 200       # slow avg (days)
COST_PER_TRADE = 0.001  # slippage/comissions factor (kind of an overestimate, but safe in case)
STARTING_CASH = 10_000 # explanatory
RATE_TICKER = "^IRX"    # 13-week US treasury bill yield, used as the risk-free rate

# options ---
#crossover - own SPY when 50 day > 200 day avg
#above_200 - own SPY when price > 200 day avg
#vol_target - own less when volatile, own more when market is stable
#rsi_dip - buy after sharp drop, sell upon recovery
STRATEGIES = ["crossover", "above_200", "vol_target", "rsi_dip"]  # all of these get ran and compared
TARGET_VOL = 0.12       # what it is aiming for in volatilty target
RSI_WINDOW = 14
RSI_BUY = 30            # buy when rsi goes below
RSI_SELL = 70           # sell when rsi goes above (i wish i got into rsi)


def get_prices(ticker, start, end):
    data = yf.download(ticker,start=start,end=end,auto_adjust=True,progress=False) # breaks Sometimes (once im not sure)
    prices = data["Close"].squeeze()
    prices.name = "price"
    return prices.dropna()


def get_daily_rate(index, start, end):
    # ^IRX is a yearly % (like 4.5 = 4.5%), so turn it into a daily decimal
    yearly = get_prices(RATE_TICKER, start, end) / 100
    daily = yearly / 252
    # line up with the stock's trading days, fill gaps with the last known rate
    return daily.reindex(index).ffill().fillna(0)


def compute_rsi(prices, window):
    change = prices.diff()
    avg_gain = change.clip(lower=0).rolling(window).mean()
    avg_loss = (-change.clip(upper=0)).rolling(window).mean()
    return 100 - 100 / (1 + avg_gain / avg_loss)


def add_indicators(prices, daily_rate):
    df = pd.DataFrame({"price": prices})
    df["rf"] = daily_rate

    # indicators
    df["short_ma"] = df["price"].rolling(SHORT_WINDOW).mean()
    df["long_ma"] = df["price"].rolling(LONG_WINDOW).mean()
    df["market_return"] = df["price"].pct_change()
    df["volatility"] = df["market_return"].rolling(20).std() * np.sqrt(252)
    df["rsi"] = compute_rsi(df["price"], RSI_WINDOW)
    return df.dropna()


def get_signal(df, strategy):
    # how much money is in the given market -> (1 = all in, 0 = all cash)
    if strategy == "crossover":
        return (df["short_ma"] > df["long_ma"]).astype(float)
    elif strategy == "above_200":
        return (df["price"] > df["long_ma"]).astype(float)
    elif strategy == "vol_target":
        return (TARGET_VOL/df["volatility"]).clip(upper= 1.0)
    elif strategy == "rsi_dip":
        signal = pd.Series(np.nan, index = df.index)
        signal[df["rsi"] < RSI_BUY] = 1.0
        signal[df["rsi"] > RSI_SELL] = 0.0
        return signal.ffill().fillna(0)
    raise ValueError(f"unknown strategy: {strategy}")


def run_backtest(df, strategy):
    # Trade are done the next day's return cause i cant look in the future
    position = get_signal(df, strategy).shift(1).fillna(0)

    # returns: the part in SPY gets the market return, the part in cash earns t-bill interest
    trades = position.diff().abs().fillna(0)
    returns = position*df["market_return"] + (1 - position)*df["rf"] - trades*COST_PER_TRADE

    # value over time
    values = STARTING_CASH*(1 + returns).cumprod()
    return returns, values, int((trades > 0).sum())


def metrics(returns, values, rf):
    years = len(returns) / 252  # ~252 trading days per year (251...252 doesnt matter)
    total_return = values.iloc[-1]/values.iloc[0] - 1
    cagr = (values.iloc[-1]/values.iloc[0])**(1 / years) - 1
    excess = returns - rf  # return above what a safe t-bill would have paid
    sharpe = np.sqrt(252) * excess.mean()/excess.std() if excess.std() > 0 else 0
    drawdown = values/values.cummax() - 1
    return {
        "Final value": f"${values.iloc[-1]:,.0f}",
        "Total return": f"{total_return:.1%}",
        "Annual return": f"{cagr:.1%}",
        "Sharpe": f"{sharpe:.2f}",
        "Max drop": f"{drawdown.min():.1%}",
    }


def main():
    print(f"downloading {TICKER} prices") # f strings need to be in all languages
    prices = get_prices(TICKER,START,END)
    daily_rate = get_daily_rate(prices.index, START, END)
    df = add_indicators(prices, daily_rate)
    df["market_return"] = df["market_return"].fillna(0)

    # buy and hold first, then every strategy
    hold_values = STARTING_CASH*(1 + df["market_return"]).cumprod()
    results = {"Buy & Hold": (metrics(df["market_return"], hold_values, df["rf"]), hold_values, 0)}
    for strategy in STRATEGIES:
        returns, values, num_trades = run_backtest(df, strategy)
        results[strategy] = (metrics(returns, values, df["rf"]), values, num_trades)

    # one table, one column per strategy
    names = list(results)
    print(f"\nRun {df.index[0].date()} to {df.index[-1].date()}  |  avg t-bill rate {df['rf'].mean()*252:.1%}/yr\n")
    print(f"{'Metric':<16}" + "".join(f"{n:>13}" for n in names))
    print("-" * (16 + 13*len(names)))
    for key in results["Buy & Hold"][0]:
        print(f"{key:<16}" + "".join(f"{results[n][0][key]:>13}" for n in names))
    print(f"{'Days traded':<16}" + "".join(f"{results[n][2]:>13}" for n in names))

    # plotting
    fig, (ax1, ax2) = plt.subplots(2,1,figsize=(11,8),sharex=True)
    ax1.plot(df.index,df["price"],label=f"{TICKER} price",color="black",linewidth=1)
    ax1.plot(df.index,df["short_ma"],label=f"{SHORT_WINDOW}-day MA")
    ax1.plot(df.index,df["long_ma"],label=f"{LONG_WINDOW}-day MA")
    ax1.set_title(f"{TICKER} with moving averages")
    ax1.legend()

    for name in names:
        style = {"color": "black", "linewidth": 2} if name == "Buy & Hold" else {"linewidth": 1}
        ax2.plot(df.index, results[name][1], label=name, **style)
    ax2.set_title("Portfolio ($)")
    ax2.legend()

    plt.tight_layout()
    plt.savefig("results.png", dpi=150)
    print("\nresults.png saved")
    plt.show()


if __name__ == "__main__":
    main()
