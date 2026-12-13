# Stock Performance Analyzer

## The Plan

I want to create a tool that helps individual investors compare the historical performance of different stocks. Users will be able to select companies and a specific date range to visualize their returns, volatility, and overall performance.

I plan to use historical stock price data from Yahoo Finance, subject to its data usage permissions, and load it into my database using Python. My database will contain two tables, companies and stock_prices, which will be connected through their ticker symbols.

The AI feature will help users interpret the results by explaining the performance and risk of the selected stocks in terms simple to understand. I plan to ask Nico from the MSF, Youssef from the MSBA, and Audrey from the MSEL who has no stock knowledge to test the product and provide feedback. As an additional feature, I would like to include the S&P 500 as a benchmark for comparison.

## 2. How to use it

- Product on Render: https://stock-performance-analyzer.onrender.com
- Walkthrough video: Pending recording.

Select one or more companies, then choose a start date and an end date to compare historical returns and risk against SPY, an ETF that tracks the S&P 500. Only available trading dates are listed, and the selected period must include at least three trading days. Changing the start date resets the end date to the latest available trading date. The charts and table update automatically. Type a question in the AI financial analyst section and click Ask for an explanation based on your selected assets and dates.

To run locally from the repository root:

```bash
uv sync --frozen
uv run python db/build.py
uv run marimo run app.py
```

For the AI feature, configure `OPENROUTER_API_KEY` in a local `.env` file (ignored by Git) or in Render's environment settings. The historical analysis works without the key.

The original plan considered Yahoo Finance. The implemented product instead uses the [Stock Market Dataset by Jackson Crow on Kaggle](https://www.kaggle.com/datasets/jacksoncrow/stock-market-dataset). The database contains 9,247 daily price observations across seven assets, from January 2, 2015, to April 1, 2020. The data is historical, not live. The Python loader is in [`db/build.py`](db/build.py).

## 3. The person who tried it

I asked Audrey, an MSEL student at Babson without a finance background, to test my product. I wanted to see if someone unfamiliar with financial concepts could navigate the application easily. She said the product looked great, was "super easy to use," and rated it 10/10. She did not suggest any changes.

I also asked Youssef, an MSBA student at Babson, to test the application. He asked the AI about NVIDIA's performance and explored both charts. He said the calculations and data verification looked correct but suggested improvements to the layout. He found the dates on the performance chart unclear, wanted better instructions for selecting stocks, and suggested moving the AI question box higher on the page.

Based on his feedback, I added month and year labels to the performance chart, displayed the exact selected date range, organized the application into numbered sections, added company names and clearer instructions, and moved the AI feature above the performance charts. He also suggested including cryptocurrencies and more ETFs, which I would consider adding in a future version of the product.

I also asked Nico, an MSF student at Babson, to test the product from a finance perspective. He thought the application was okay but suggested expanding the selection of stocks available for analysis. He also mentioned that the AI feature would be more useful if it automatically provided key financial ratios to help users better evaluate companies. I would consider incorporating valuation and profitability ratios in a future version, as this would require additional financial statement data beyond the historical stock prices currently available.

## 4. How I know these numbers are right

I checked the total return using a SQL aggregation and a separate Python loop that finds the first and last adjusted closing prices for each ticker. Total return is calculated as (last price / first price - 1) × 100. I then compared both results with the return displayed by the app.

The [verification cell](app.py#L230-L274) runs automatically when the selected stocks or dates change. For the full date range, all seven assets passed, each with 1,321 trading days.

| Ticker | SQL return | Python return | Result |
|---|---:|---:|---|
| AAPL | 140.39% | 140.39% | PASS |
| AMZN | 518.34% | 518.34% | PASS |
| GOOGL | 108.12% | 108.12% | PASS |
| MSFT | 263.34% | 263.34% | PASS |
| NVDA | 1,153.25% | 1,153.25% | PASS |
| SPY | 33.00% | 33.00% | PASS |
| TSLA | 119.58% | 119.58% | PASS |

This check verifies total returns, not every risk metric or the accuracy of the original source data.

## 5. My SQL join and AI step

**SQL join:** In the [data retrieval cell](app.py#L81-L96), I join the `stock_prices` and `companies` tables using the ticker symbol. The query filters the results based on the user's selected companies and date range, while also including SPY. This connects company information to historical prices so the app can calculate and display performance for each selected company.

**AI step:** The [AI cell](app.py#L142-L174) sends calculated returns, volatility, drawdown, benchmark differences, and the selected period to OpenRouter. The AI receives the user’s question along with the calculated numbers and explains them rather than calculating them or predicting stock prices. I included this feature because someone without a finance background might not know how to interpret volatility or maximum drawdown. The AI is instructed to use only the selected historical data and explain when a question cannot be answered from that data. The AI is called when the user submits a question with the Ask button. I tested it with Apple, Microsoft, and SPY and checked that the explanation matched the figures in the table.

## 6. The verification question

The initial AI-assisted chart implementation was too small and used Altair's default data row limit. This was a potential problem because the full dataset contains 9,247 observations. I used an updated implementation to enlarge the charts and disable the row limit. I then selected all six stocks and the entire historical date range to check that both charts rendered and all seven total-return checks passed.

Relevant code: [Altair configuration](app.py#L6-L22), [growth chart](app.py#L178-L202), and [risk and return chart](app.py#L206-L226).

## 7. Going further

I added SPY as a benchmark rather than only comparing individual stocks with one another. It is automatically included in the analysis, and the table shows how many percentage points each stock outperformed or underperformed SPY over the selected period. This gives users additional context for interpreting historical stock returns. I also added a risk-versus-return scatterplot to make the relationship between historical return and volatility easier to see.

The product is educational and does not provide investment recommendations. Past performance does not guarantee future results.
