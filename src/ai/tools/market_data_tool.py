"""Market data tool for AI agent"""

from typing import Dict, Any, Optional
from .base import AgentTool


class MarketDataTool(AgentTool):
    """Tool for querying market data"""
    
    def __init__(self, market_data_provider):
        super().__init__(
            name="get_market_data",
            description="""Get real-time market data for a cryptocurrency symbol.
            
            Parameters:
            - symbol: Trading symbol (e.g., "BTC/USDT:USDT")
            - timeframe: Timeframe (e.g., "3m", "15m", "1h", "4h")
            - limit: Number of candles to fetch (default: 100)
            
            Returns:
            - Latest price, volume, and OHLCV data
            - Open interest and funding rate
            - Liquidity metrics
            """
        )
        self.provider = market_data_provider
    
    async def execute(
        self,
        symbol: str,
        timeframe: str = "3m",
        limit: int = 100
    ) -> Dict[str, Any]:
        """
        Fetch market data for a symbol
        
        Args:
            symbol: Trading symbol
            timeframe: Candlestick timeframe
            limit: Number of candles
            
        Returns:
            Market data dictionary
        """
        try:
            # Fetch OHLCV data
            ohlcv = await self.provider.fetch_ohlcv(symbol, timeframe, limit)
            
            if not ohlcv:
                return {"error": f"No data available for {symbol}"}
            
            # Get latest candle
            latest = ohlcv[-1]
            
            # Get ticker for 24h metrics
            ticker = await self.provider.fetch_ticker(symbol)
            
            # Get open interest (if available)
            try:
                oi_value = await self.provider.get_open_interest(symbol)
            except:
                oi_value = 0
            
            # Get funding rate (if available)
            try:
                funding_rate = await self.provider.get_funding_rate(symbol)
            except:
                funding_rate = 0
            
            return {
                "symbol": symbol,
                "timeframe": timeframe,
                "latest_price": latest.close,
                "open": latest.open,
                "high": latest.high,
                "low": latest.low,
                "volume": latest.volume,
                "volume_24h": ticker.volume_24h if ticker else 0,
                "price_change_24h_pct": ticker.change_24h_pct if ticker else 0,
                "open_interest": oi_value,
                "funding_rate": funding_rate,
                "num_candles": len(ohlcv),
                "price_trend": "up" if latest.close > ohlcv[-10].close else "down" if len(ohlcv) > 10 else "unknown"
            }
            
        except Exception as e:
            return {"error": f"Failed to fetch market data: {str(e)}"}

