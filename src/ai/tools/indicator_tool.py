"""Indicator calculation tool for AI agent"""

from typing import Dict, Any, List
import pandas as pd
from .base import AgentTool


class IndicatorTool(AgentTool):
    """Tool for calculating technical indicators"""
    
    def __init__(self, market_data_provider, indicator_calculator):
        super().__init__(
            name="calculate_indicators",
            description="""Calculate technical indicators for a symbol.
            
            Parameters:
            - symbol: Trading symbol (e.g., "BTC/USDT:USDT")
            - indicators: List of indicators to calculate (e.g., ["ema_20", "rsi_14", "macd"])
            - timeframe: Timeframe (default: "3m")
            - limit: Number of candles (default: 100)
            
            Available indicators:
            - ema_20, ema_50, ema_200: Exponential moving averages
            - sma_20, sma_50: Simple moving averages
            - rsi_7, rsi_14: Relative strength index
            - macd: MACD indicator
            - obv: On-balance volume
            - atr_14: Average true range
            
            Returns:
            - Latest values for each indicator
            - Trend signals (bullish/bearish)
            """
        )
        self.provider = market_data_provider
        self.calculator = indicator_calculator
    
    async def execute(
        self,
        symbol: str,
        indicators: List[str],
        timeframe: str = "3m",
        limit: int = 100
    ) -> Dict[str, Any]:
        """
        Calculate indicators for a symbol
        
        Args:
            symbol: Trading symbol
            indicators: List of indicator names
            timeframe: Candlestick timeframe
            limit: Number of candles
            
        Returns:
            Indicator values dictionary
        """
        try:
            # Fetch OHLCV data
            ohlcv = await self.provider.fetch_ohlcv(symbol, timeframe, limit)
            
            if not ohlcv or len(ohlcv) < 20:
                return {"error": f"Insufficient data for {symbol}"}
            
            # Convert to DataFrame
            df = pd.DataFrame([{
                'open': c.open,
                'high': c.high,
                'low': c.low,
                'close': c.close,
                'volume': c.volume
            } for c in ohlcv])
            
            result = {
                "symbol": symbol,
                "timeframe": timeframe,
                "latest_price": ohlcv[-1].close,
                "indicators": {}
            }
            
            # Calculate each requested indicator
            for indicator_spec in indicators:
                try:
                    # Parse indicator name and parameters
                    if "_" in indicator_spec:
                        parts = indicator_spec.split("_")
                        name = parts[0]
                        period = int(parts[1]) if len(parts) > 1 else None
                    else:
                        name = indicator_spec
                        period = None
                    
                    # Calculate indicator
                    if name == "ema" and period:
                        values = self.calculator.calculate("ema", df, period=period)
                        result["indicators"][indicator_spec] = float(values.iloc[-1])
                    
                    elif name == "sma" and period:
                        values = self.calculator.calculate("sma", df, period=period)
                        result["indicators"][indicator_spec] = float(values.iloc[-1])
                    
                    elif name == "rsi" and period:
                        values = self.calculator.calculate("rsi", df, period=period)
                        rsi_val = float(values.iloc[-1])
                        result["indicators"][indicator_spec] = rsi_val
                        result["indicators"][f"{indicator_spec}_signal"] = (
                            "oversold" if rsi_val < 30 else
                            "overbought" if rsi_val > 70 else
                            "neutral"
                        )
                    
                    elif name == "macd":
                        try:
                            macd_result = self.calculator.calculate("macd", df, fast=12, slow=26, signal=9)
                            # Check if result is a dict with multiple series
                            if isinstance(macd_result, dict):
                                result["indicators"]["macd"] = float(macd_result["macd"].iloc[-1])
                                result["indicators"]["macd_signal"] = float(macd_result["signal"].iloc[-1])
                                result["indicators"]["macd_histogram"] = float(macd_result["histogram"].iloc[-1])
                                result["indicators"]["macd_trend"] = (
                                    "bullish" if macd_result["histogram"].iloc[-1] > 0 else "bearish"
                                )
                            else:
                                # If it's just a series, use it directly
                                result["indicators"]["macd"] = float(macd_result.iloc[-1])
                        except Exception as e:
                            result["indicators"]["macd"] = f"error: {str(e)}"
                    
                    elif name == "obv":
                        values = self.calculator.calculate("obv", df)
                        result["indicators"]["obv"] = float(values.iloc[-1])
                    
                    elif name == "atr" and period:
                        values = self.calculator.calculate("atr", df, period=period)
                        result["indicators"][indicator_spec] = float(values.iloc[-1])
                
                except Exception as e:
                    result["indicators"][indicator_spec] = f"error: {str(e)}"
            
            return result
            
        except Exception as e:
            return {"error": f"Failed to calculate indicators: {str(e)}"}

