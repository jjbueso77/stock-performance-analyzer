from pathlib import Path

import duckdb
import kagglehub
import pandas as pd

DATASET = 'jacksoncrow/stock-market-dataset'
DB_PATH = Path(__file__).resolve().parent / 'stocks.duckdb'

companies = [
    ('AAPL', 'Apple', 'Technology'),
    ('MSFT', 'Microsoft', 'Technology'),
    ('AMZN', 'Amazon', 'Consumer Discretionary'),
    ('GOOGL', 'Alphabet', 'Communication Services'),
    ('NVDA', 'NVIDIA', 'Technology'),
    ('TSLA', 'Tesla', 'Consumer Discretionary'),
    ('SPY', 'S&P 500 ETF', 'Benchmark'),
]

columns = ['ticker', 'date', 'open', 'high', 'low', 'close', 'adj_close', 'volume']
frames = []
for ticker, name, sector in companies:
    print(f'Downloading {ticker}...', flush=True)
    folder = 'etfs' if ticker == 'SPY' else 'stocks'
    file_path = kagglehub.dataset_download(DATASET, path=f'{folder}/{ticker}.csv')
    df = pd.read_csv(file_path)
    df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    df['ticker'] = ticker
    df = df[df['date'].between('2015-01-01', '2020-04-01')]
    df = df[columns].dropna()
    df = df[df['adj_close'] > 0].drop_duplicates(['ticker', 'date'])
    if df.empty:
        raise ValueError(f'No valid prices for {ticker}')
    frames.append(df)

prices = pd.concat(frames, ignore_index=True)
with duckdb.connect(str(DB_PATH)) as con:
    con.execute('DROP TABLE IF EXISTS stock_prices')
    con.execute('DROP TABLE IF EXISTS companies')
    con.execute('''
        CREATE TABLE companies (
            ticker VARCHAR PRIMARY KEY,
            company_name VARCHAR NOT NULL,
            sector VARCHAR NOT NULL
        )
    ''')
    con.execute('''
        CREATE TABLE stock_prices (
            ticker VARCHAR REFERENCES companies(ticker),
            date DATE,
            open DOUBLE,
            high DOUBLE,
            low DOUBLE,
            close DOUBLE,
            adj_close DOUBLE,
            volume BIGINT,
            PRIMARY KEY (ticker, date)
        )
    ''')
    con.executemany('INSERT INTO companies VALUES (?, ?, ?)', companies)
    con.register('price_data', prices)
    con.execute('INSERT INTO stock_prices SELECT * FROM price_data')
    summary = con.execute('''
        SELECT c.ticker, c.company_name, COUNT(*) AS observations,
               MIN(p.date) AS first_date, MAX(p.date) AS last_date
        FROM companies c
        JOIN stock_prices p ON c.ticker = p.ticker
        GROUP BY c.ticker, c.company_name
        ORDER BY c.ticker
    ''').df()
    assert len(summary) == len(companies)
    assert summary['observations'].sum() == len(prices)
    print(summary.to_string(index=False))
    print(f'Database successfully created! {len(prices):,} price observations.')
