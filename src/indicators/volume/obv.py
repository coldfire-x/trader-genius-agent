"""OBV (On-Balance Volume) indicator"""

import pandas as pd
from ..base import BaseIndicator, Signal


class OBV(BaseIndicator):
    """On-Balance Volume"""
    
    def __init__(self):
        """Initialize OBV"""
        super().__init__()
    
    def calculate(self, data: pd.DataFrame, **params) -> pd.Series:
        """Calculate OBV
        
        Args:
            data: OHLCV dataframe with 'close' and 'volume' columns
            **params: Additional parameters (not used for OBV)
            
        Returns:
            Series of OBV values
        """
        self.validate_data(data)
        
        # Calculate price direction
        price_change = data['close'].diff()
        
        # Initialize OBV
        obv = pd.Series(index=data.index, dtype=float)
        obv.iloc[0] = data['volume'].iloc[0]
        
        # Calculate OBV: add volume on up days, subtract on down days
        for i in range(1, len(data)):
            if price_change.iloc[i] > 0:
                obv.iloc[i] = obv.iloc[i-1] + data['volume'].iloc[i]
            elif price_change.iloc[i] < 0:
                obv.iloc[i] = obv.iloc[i-1] - data['volume'].iloc[i]
            else:
                obv.iloc[i] = obv.iloc[i-1]
        
        return obv
    
    def generate_signal(
        self,
        values: pd.Series,
        price: pd.Series
    ) -> Signal:
        """Generate signal based on OBV trend
        
        Args:
            values: OBV values
            price: Price series
            
        Returns:
            Signal based on OBV momentum
        """
        if len(values) < 10:
            return Signal.NEUTRAL
        
        # Check OBV trend
        current = values.iloc[-1]
        sma_10 = values.iloc[-10:].mean()
        
        if pd.isna(current) or pd.isna(sma_10):
            return Signal.NEUTRAL
        
        # Divergence: price up but OBV down (bearish), or vice versa
        price_trend = price.iloc[-1] > price.iloc[-10]
        obv_trend = current > sma_10
        
        if price_trend and obv_trend:
            return Signal.STRONG_BULLISH  # Confirmation
        elif not price_trend and not obv_trend:
            return Signal.STRONG_BEARISH  # Confirmation
        elif price_trend and not obv_trend:
            return Signal.BEARISH  # Bearish divergence
        elif not price_trend and obv_trend:
            return Signal.BULLISH  # Bullish divergence
        else:
            return Signal.NEUTRAL
    
    def calculate_strength(
        self,
        values: pd.Series,
        price: pd.Series
    ) -> float:
        """Calculate signal strength based on OBV momentum
        
        Args:
            values: OBV values
            price: Price series
            
        Returns:
            Strength (0.0 to 1.0)
        """
        if len(values) < 10:
            return 0.5
        
        current = values.iloc[-1]
        sma_10 = values.iloc[-10:].mean()
        
        if pd.isna(current) or pd.isna(sma_10) or sma_10 == 0:
            return 0.5
        
        # Strength based on distance from moving average
        diff_pct = abs((current - sma_10) / sma_10)
        strength = min(1.0, diff_pct * 2)  # Normalize
        
        return strength

