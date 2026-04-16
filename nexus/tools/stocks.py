"""
Stocks and market tools for NEXUS.
Uses yfinance - free, no API key needed.
"""
import yfinance as yf
from datetime import datetime


def register(mcp):
    @mcp.tool()
    def get_stock_price(ticker: str) -> str:
        """
        Get current stock price and daily stats for a ticker symbol.

        Args:
            ticker: Stock ticker symbol (e.g., 'AAPL', 'TSLA', 'MSFT', 'GOOGL', 'RELIANCE.NS' for Indian stocks)

        Returns:
            Current price, change, volume, and key stats
        """
        try:
            stock = yf.Ticker(ticker)
            info = stock.info
            hist = stock.history(period="2d")

            if hist.empty:
                return f"Boss, I couldn't find data for ticker '{ticker}'. Check the symbol."

            current = hist["Close"].iloc[-1]
            prev = hist["Close"].iloc[-2] if len(hist) > 1 else hist["Open"].iloc[-1]
            change = current - prev
            change_pct = (change / prev) * 100

            name = info.get("longName", ticker)
            currency = info.get("currency", "USD")
            volume = hist["Volume"].iloc[-1]
            day_high = hist["High"].iloc[-1]
            day_low = hist["Low"].iloc[-1]

            arrow = "📈" if change >= 0 else "📉"
            sign = "+" if change >= 0 else ""

            result = f"""{arrow} {name} ({ticker})

Price: {currency} {current:.2f}
Change: {sign}{change:.2f} ({sign}{change_pct:.2f}%)
Day Range: {day_low:.2f} — {day_high:.2f}
Volume: {int(volume):,}"""

            return result

        except Exception as e:
            return f"Error fetching {ticker}: {str(e)}"

    @mcp.tool()
    def get_market_status() -> str:
        """
        Get current status of major global markets (S&P 500, NASDAQ, Dow, Nifty 50, Sensex).

        Returns:
            Current values and changes for major indices
        """
        try:
            indices = {
                "S&P 500": "^GSPC",
                "NASDAQ": "^IXIC",
                "Dow Jones": "^DJI",
                "Nifty 50": "^NSEI",
                "Sensex": "^BSESN",
            }

            results = [f"MARKET STATUS — {datetime.now().strftime('%H:%M on %b %d, %Y')}\n"]

            for name, ticker in indices.items():
                try:
                    stock = yf.Ticker(ticker)
                    hist = stock.history(period="2d")
                    if hist.empty:
                        continue
                    current = hist["Close"].iloc[-1]
                    prev = hist["Close"].iloc[-2] if len(hist) > 1 else hist["Open"].iloc[-1]
                    change_pct = ((current - prev) / prev) * 100
                    arrow = "▲" if change_pct >= 0 else "▼"
                    sign = "+" if change_pct >= 0 else ""
                    results.append(f"{arrow} {name}: {current:,.2f} ({sign}{change_pct:.2f}%)")
                except Exception:
                    continue

            return "\n".join(results)

        except Exception as e:
            return f"Error fetching market status: {str(e)}"

    @mcp.tool()
    def get_crypto_price(symbol: str = "BTC") -> str:
        """
        Get current cryptocurrency price.

        Args:
            symbol: Crypto symbol (BTC, ETH, SOL, etc.)

        Returns:
            Current price and 24h stats
        """
        try:
            ticker = f"{symbol.upper()}-USD"
            stock = yf.Ticker(ticker)
            hist = stock.history(period="2d")

            if hist.empty:
                return f"Couldn't find crypto '{symbol}', boss."

            current = hist["Close"].iloc[-1]
            prev = hist["Close"].iloc[-2] if len(hist) > 1 else hist["Open"].iloc[-1]
            change_pct = ((current - prev) / prev) * 100

            arrow = "📈" if change_pct >= 0 else "📉"
            sign = "+" if change_pct >= 0 else ""

            return f"""{arrow} {symbol.upper()}/USD

Price: ${current:,.2f}
24h Change: {sign}{change_pct:.2f}%"""

        except Exception as e:
            return f"Error fetching crypto {symbol}: {str(e)}"
