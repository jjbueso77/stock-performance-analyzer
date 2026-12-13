import marimo

app = marimo.App(width="medium")


@app.cell
def _():
    import os
    from pathlib import Path
    from datetime import date
    import altair as alt
    import duckdb
    import marimo as mo
    import pandas as pd
    import requests
    from dotenv import load_dotenv

    alt.data_transformers.disable_max_rows()
    load_dotenv(Path(__file__).resolve().parent / ".env")
    db_path = Path(__file__).resolve().parent / "db" / "stocks.duckdb"
    return alt, date, db_path, duckdb, mo, os, pd, requests


@app.cell
def _(mo):
    mo.md("""
    # Stock Performance Analyzer
    **Compare historical returns and risk in one place.**

    Explore six companies against SPY, an ETF tracking the S&P 500.
    Choose the stocks and dates below. All results update automatically.

    **Historical dataset:** January 2015 – April 2020. Not live market data.
    """)
    return


@app.cell
def _(date, mo):
    stocks = mo.ui.multiselect(
        options=["AAPL", "AMZN", "GOOGL", "MSFT", "NVDA", "TSLA"],
        value=["AAPL", "MSFT"], label="Stocks to compare"
    )
    start = mo.ui.date(start=date(2015, 1, 2), stop=date(2020, 4, 1),
                       value=date(2019, 1, 2), label="Start date")
    end = mo.ui.date(start=date(2015, 1, 2), stop=date(2020, 4, 1),
                     value=date(2020, 4, 1), label="End date")
    mo.vstack([stocks, mo.hstack([start, end], justify="start")])
    return end, start, stocks


@app.cell
def _(db_path, duckdb, end, mo, start, stocks):
    mo.stop(not stocks.value, mo.md("Select at least one stock."))
    mo.stop(start.value >= end.value, mo.md("Choose an end date after the start date."))
    _tickers = list(stocks.value) + ["SPY"]
    _placeholders = ", ".join("?" for _ in _tickers)
    # The join connects company metadata with real historical price observations.
    with duckdb.connect(str(db_path), read_only=True) as _con:
        prices = _con.execute(f"""
            SELECT p.ticker, c.company_name, c.sector, p.date, p.adj_close
            FROM stock_prices p
            JOIN companies c ON p.ticker = c.ticker
            WHERE p.ticker IN ({_placeholders}) AND p.date BETWEEN ? AND ?
            ORDER BY p.ticker, p.date
        """, [*_tickers, start.value, end.value]).df()
    mo.stop(prices.empty or prices.groupby("ticker").size().min() < 2,
            mo.md("Choose a range containing at least two trading days."))
    return (prices,)


@app.cell
def _(pd, prices):
    # Rebase each asset to $100 on the first observed trading day.
    performance = prices.copy()
    performance["date"] = pd.to_datetime(performance["date"])
    performance["investment"] = 100 * performance["adj_close"] / performance.groupby("ticker")["adj_close"].transform("first")
    performance["daily_return"] = performance.groupby("ticker")["adj_close"].pct_change()
    performance["drawdown"] = performance["adj_close"] / performance.groupby("ticker")["adj_close"].cummax() - 1
    _groups = performance.groupby("ticker")
    metrics = _groups.agg(
        company=("company_name", "first"),
        first_price=("adj_close", "first"),
        last_price=("adj_close", "last"),
        volatility=("daily_return", "std"),
        max_drawdown=("drawdown", "min"),
        trading_days=("date", "size"),
    ).reset_index()
    metrics["total_return"] = 100 * (metrics["last_price"] / metrics["first_price"] - 1)
    metrics["volatility"] = 100 * metrics["volatility"] * (252 ** 0.5)
    metrics["max_drawdown"] *= 100
    _benchmark = metrics.loc[metrics["ticker"] == "SPY", "total_return"].iloc[0]
    metrics["vs_spy"] = metrics["total_return"] - _benchmark
    metrics = metrics.sort_values("total_return", ascending=False).reset_index(drop=True)
    return metrics, performance


@app.cell
def _(alt, metrics, mo, performance):
    _best = metrics[metrics["ticker"] != "SPY"].iloc[0]
    _spy = metrics[metrics["ticker"] == "SPY"].iloc[0]
    _first = performance["date"].min().strftime("%b %d, %Y")
    _last = performance["date"].max().strftime("%b %d, %Y")
    _chart = alt.Chart(performance).mark_line(strokeWidth=2).encode(
        x=alt.X("date:T", title="Trading date"),
        y=alt.Y("investment:Q", title="Value of $100 (USD)", scale=alt.Scale(zero=False)),
        color=alt.Color("ticker:N", title="Ticker"),
        strokeDash=alt.condition(alt.datum.ticker == "SPY", alt.value([6, 4]), alt.value([1, 0])),
        tooltip=[alt.Tooltip("date:T", format="%Y-%m-%d"), "ticker:N",
                 alt.Tooltip("investment:Q", title="Value ($)", format=".2f")],
    ).properties(width="container", height=340)
    mo.vstack([
        mo.md(f"## Performance overview\nActual trading dates: **{_first} – {_last}**"),
        mo.hstack([
            mo.md(f"**Best selected stock: {_best['ticker']}**\n\n## {_best['total_return']:+.1f}%"),
            mo.md(f"**SPY benchmark return**\n\n## {_spy['total_return']:+.1f}%"),
            mo.md(f"**{_best['ticker']} vs. SPY**\n\n## {_best['vs_spy']:+.1f} pp"),
        ]),
        mo.md("### Growth of a $100 investment"),
        mo.ui.altair_chart(_chart),
        mo.md("Dashed line: SPY benchmark. Adjusted closing prices are used for historical return calculations.")
    ])
    return


@app.cell
def _(alt, metrics, mo):
    _chart = alt.Chart(metrics).mark_circle(size=140).encode(
        x=alt.X("volatility:Q", title="Annualized volatility (%)"),
        y=alt.Y("total_return:Q", title="Total period return (%)"),
        color=alt.Color("ticker:N", title="Ticker"),
        tooltip=["ticker:N", "company:N", alt.Tooltip("total_return:Q", format=".2f"),
                 alt.Tooltip("volatility:Q", format=".2f")],
    )
    _labels = _chart.mark_text(dx=-8, dy=-10, align="right", clip=False).encode(text="ticker:N")
    _table = metrics[["ticker", "company", "total_return", "volatility", "max_drawdown", "vs_spy", "trading_days"]].copy()
    _table = _table.round(2).rename(columns={
        "ticker": "Ticker", "company": "Company", "total_return": "Return (%)",
        "volatility": "Annualized volatility (%)", "max_drawdown": "Max drawdown (%)",
        "vs_spy": "vs. SPY (pp)", "trading_days": "Trading days"})
    mo.vstack([
        mo.md("## Risk and return"),
        mo.ui.altair_chart((_chart + _labels).properties(width="container", height=260)),
        mo.ui.table(_table, selection=None),
        mo.md("""**How to read these numbers:** Total return measures growth over the selected dates. Annualized volatility measures how much daily returns fluctuate (sample standard deviation × √252). Maximum drawdown is the largest peak-to-trough decline. Excess return is the difference from SPY in percentage points. Volatility needs at least three trading days to be estimated.""")
    ])
    return


@app.cell
def _(metrics, mo):
    # Recreate the button when the analysis changes, so the API is opt-in.
    ai_button = mo.ui.run_button(label="Explain these results with AI", disabled=metrics.empty)
    mo.vstack([mo.md("## AI financial interpretation\nGet a plain-English explanation of the selected historical performance and risk. Click only when needed."), ai_button])
    return (ai_button,)


@app.cell
def _(ai_button, metrics, mo, os, performance, requests):
    if not ai_button.value:
        _output = mo.md("Click the button above to generate an explanation.")
    else:
        _key = os.getenv("OPENROUTER_API_KEY")
        if not _key:
            _output = mo.md("AI is not configured. The historical analysis above is still available.")
        else:
            _data = metrics[["ticker", "company", "total_return", "volatility", "max_drawdown", "vs_spy"]].round(2).to_json(orient="records")
            _period = f"{performance['date'].min().date()} to {performance['date'].max().date()}"
            try:
                _response = requests.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={"Authorization": f"Bearer {_key}"},
                    json={"model": "deepseek/deepseek-v4.1-flash-1017",
                          "messages": [
                              {"role": "system", "content": "Explain historical financial results in plain English, using only supplied data. Discuss return versus SPY, volatility and drawdown. Do not predict prices or recommend trades. Use at most 160 words and three short bullets. Null metrics mean unavailable."},
                              {"role": "user", "content": f"Period: {_period}. Metrics are percentages, except vs_spy is percentage points. Data: {_data}"}],
                          "max_tokens": 700, "temperature": 0.2},
                    timeout=45)
                _response.raise_for_status()
                _answer = _response.json()["choices"][0]["message"]["content"]
                _output = mo.md(_answer or "No explanation returned. Please try again.")
            except (requests.RequestException, KeyError, IndexError, ValueError, TypeError):
                _output = mo.md("AI explanation is temporarily unavailable. Your historical analysis remains available above.")
    _output
    return


@app.cell
def _(db_path, duckdb, end, metrics, mo, prices, start, stocks):
    # Independent verification: compare SQL aggregation, a Python loop,
    # and the return displayed in the application for every selected asset.
    import math as _math

    _tickers = list(stocks.value) + ["SPY"]
    _placeholders = ", ".join("?" for _ in _tickers)
    with duckdb.connect(str(db_path), read_only=True) as _con:
        _sql_rows = _con.execute(f"""
            SELECT p.ticker,
                   100.0 * (LAST(p.adj_close ORDER BY p.date) /
                            FIRST(p.adj_close ORDER BY p.date) - 1) AS total_return
            FROM stock_prices p
            JOIN companies c ON p.ticker = c.ticker
            WHERE p.ticker IN ({_placeholders}) AND p.date BETWEEN ? AND ?
            GROUP BY p.ticker
            ORDER BY p.ticker
        """, [*_tickers, start.value, end.value]).fetchall()

    _first_prices = {}
    _last_prices = {}
    for _row in prices.sort_values(["ticker", "date"]).itertuples(index=False):
        if _row.ticker not in _first_prices:
            _first_prices[_row.ticker] = float(_row.adj_close)
        _last_prices[_row.ticker] = float(_row.adj_close)

    _app_returns = dict(zip(metrics["ticker"], metrics["total_return"]))
    _lines = ["| Ticker | SQL return | Python loop return | Result |",
              "|---|---:|---:|---|"]
    _checks = []
    for _ticker, _sql_return in _sql_rows:
        _python_return = 100 * (_last_prices[_ticker] / _first_prices[_ticker] - 1)
        _agrees = (_math.isclose(_sql_return, _python_return, rel_tol=1e-9, abs_tol=1e-9)
                   and _math.isclose(_app_returns[_ticker], _python_return, rel_tol=1e-9, abs_tol=1e-9))
        _checks.append(_agrees)
        _status = "PASS" if _agrees else "FAIL"
        _lines.append(f"| {_ticker} | {_sql_return:.2f}% | {_python_return:.2f}% | {_status} |")
    _all_pass = (len(_checks) == len(_tickers) and all(_checks))
    _summary = "PASS: SQL, Python and displayed returns agree for all selected assets." if _all_pass else "FAIL: one or more returns did not agree."
    mo.vstack([
        mo.md("## Data verification\nTotal return is recomputed independently with a Python loop and compared to a SQL join and aggregation."),
        mo.md("\n".join(_lines)),
        mo.md(f"**{_summary}**")
    ])
    return


@app.cell
def _(mo):
    mo.md("""
    ---
    **Data source:** [Stock Market Dataset — Jackson Crow, Kaggle](https://www.kaggle.com/datasets/jacksoncrow/stock-market-dataset).
    Historical snapshot, not current quotes. SPY is an ETF proxy for the S&P 500, not the index itself.
    This educational tool is not a prediction or investment recommendation. Past performance does not guarantee future results.
    """)
    return


if __name__ == "__main__":
    app.run()
