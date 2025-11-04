"""Exponential Moving Average indicator"""

import pandas as pd
from ..base import BaseIndicator, Signal


class EMA(BaseIndicator):
    """Exponential Moving Average"""
    
    def __init__(self, period: int = 20):
        """Initialize EMA
        
        Args:
            period: EMA period (default: 20)
        """
        super().__init__(period=period)
    
    def calculate(self, data: pd.DataFrame, **params) -> pd.Series:
        """Calculate EMA
        
        Args:
            data: OHLCV dataframe with 'close' column
            **params: Additional parameters (override defaults)
            
        Returns:
            Series of EMA values
        """
        self.validate_data(data)
        
        period = params.get('period', self.params['period'])
        
        ema = data['close'].ewm(span=period, adjust=False).mean()
        return ema
    
    def generate_signal(
        self,
        values: pd.Series,
        price: pd.Series
    ) -> Signal:
        """Generate signal based on price vs EMA
        
        Args:
            values: EMA values
            price: Price series
            
        Returns:
            Signal (BULLISH if price > EMA, BEARISH otherwise)
        """
        if len(values) == 0 or len(price) == 0:
            return Signal.NEUTRAL
        
        current_price = price.iloc[-1]
        ema_value = values.iloc[-1]
        
        # Calculate percentage difference
        diff_pct = ((current_price - ema_value) / ema_value * 100) if ema_value > 0 else 0
        
        # Strong signals if > 2% difference
        if diff_pct > 2:
            return Signal.STRONG_BULLISH
        elif diff_pct > 0:
            return Signal.BULLISH
        elif diff_pct < -2:
            return Signal.STRONG_BEARISH
        elif diff_pct < 0:
            return Signal.BEARISH
        else:
            return Signal.NEUTRAL
    
    def calculate_strength(
        self,
        values: pd.Series,
        price: pd.Series
    ) -> float:
        """Calculate signal strength
        
        Args:
            values: EMA values
            price: Price series
            
        Returns:
            Strength (0.0 to 1.0)
        """
        if len(values) == 0 or len(price) == 0:
            return 0.5
        
        current_price = price.iloc[-1]
        ema_value = values.iloc[-1]
        
        # Calculate percentage difference
        diff_pct = abs((current_price - ema_value) / ema_value * 100) if ema_value > 0 else 0
        
        # Strength based on distance from EMA
        strength = min(1.0, diff_pct / 5)  # Normalize to 0-1
        return strength

