# Stock Performance Analyzer

## The Plan

I want to create a tool that helps individual investors compare the historical performance of different stocks. Users will be able to select companies and a specific date range to visualize their returns, volatility, and overall performance.

I plan to use historical stock price data from Yahoo Finance, subject to its data usage permissions, and load it into my database using Python. My database will contain two tables, companies and stock_prices, which will be connected through their ticker symbols.

The AI feature will help users interpret the results by explaining the performance and risk of the selected stocks in terms simple to understand. I plan to ask Nico from the MSF, Youssef from the MSBA, and Audrey from the MSEL who has no stock knowledge to test the product and provide feedback. As an additional feature, I would like to include the S&P 500 as a benchmark for comparison.

## How to use it

1. Open this folder in a terminal.
2. `uv sync`
3. `uv run marimo run <your-notebook>.py`, with the path to your notebook in place of `<your-notebook>.py`, angle brackets included.
