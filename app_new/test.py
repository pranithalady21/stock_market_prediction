import yfinance as yf
data = yf.download("AAPL", start="2021-01-01", end="2024-08-12")
print(data.head())
