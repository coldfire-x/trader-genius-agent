"""ATR (Average True Range) indicator"""

import pandas as pd
from ..base import BaseIndicator, Signal


class ATR(BaseIndicator):
    """Average True Range"""
    
    def __init__(self, period: int = 14):
        """Initialize ATR
        
        Args:
            period: ATR period (default: 14)
        """
        super().__init__(period=period)
    
    def calculate(self, data: pd.DataFrame, **params) -> pd.Series:
        """Calculate ATR
        
        Args:
            data: OHLCV dataframe with 'high', 'low', 'close' columns
            **params: Additional parameters (override defaults)
            
        Returns:
            Series of ATR values
        """
        self.validate_data(data)
        
        period = params.get('period', self.params['period'])
        
        # Calculate True Range
        high = data['high']
        low = data['low']
        close = data['close']
        
        # True Range components
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        
        # True Range is the maximum of the three
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        # Calculate ATR as rolling mean of True Range
        atr = tr.rolling(window=period).mean()
        
        # Fill NaN values
        atr = atr.fillna(0)
        
        return atr
    
    def generate_signal(
        self,
        values: pd.Series,
        price: pd.Series
    ) -> Signal:
        """Generate signal based on ATR (volatility)
        
        Note: ATR doesn't directly indicate direction, but high ATR can signal
        strong moves or potential reversals
        
        Args:
            values: ATR values
            price: Price series
            
        Returns:
            Signal (NEUTRAL by default, ATR is non-directional)
        """
        # ATR doesn't provide directional signals
        return Signal.NEUTRAL
    
    def calculate_strength(
        self,
        values: pd.Series,
        price: pd.Series
    ) -> float:
        """Calculate volatility strength
        
        Args:
            values: ATR values
            price: Price series
            
        Returns:
            Strength (0.0 to 1.0) based on relative volatility
        """
        if len(values) < 2:
            return 0.5
        
        current_atr = values.iloc[-1]
        avg_atr = values.iloc[-20:].mean() if len(values) >= 20 else values.mean()
        
        if pd.isna(current_atr) or pd.isna(avg_atr) or avg_atr == 0:
            return 0.5
        
        # Strength based on current ATR relative to average
        ratio = current_atr / avg_atr
        
        # Normalize to 0-1 (ratio > 1.5 = high volatility)
        strength = min(1.0, (ratio - 0.5) / 1.0)
        
        return max(0.0, strength)
    
    def is_high_volatility(self, values: pd.Series, threshold: float = 1.5) -> bool:
        """Check if current volatility is high
        
        Args:
            values: ATR values
            threshold: Multiplier of average ATR to consider high (default: 1.5)
            
        Returns:
            True if current ATR is significantly higher than average
        """
        if len(values) < 20:
            return False
        
        current_atr = values.iloc[-1]
        avg_atr = values.iloc[-20:].mean()
        
        if pd.isna(current_atr) or pd.isna(avg_atr) or avg_atr == 0:
            return False
        
        return current_atr / avg_atr >= threshold
    
    def calculate_atr_percentage(self, data: pd.DataFrame, **params) -> pd.Series:
        """Calculate ATR as percentage of price
        
        Args:
            data: OHLCV dataframe
            **params: Additional parameters
            
        Returns:
            Series of ATR percentage values
        """
        atr = self.calculate(data, **params)
        atr_pct = (atr / data['close']) * 100
        return atr_pct

