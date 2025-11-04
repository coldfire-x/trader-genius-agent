"""MACD (Moving Average Convergence Divergence) indicator"""

import pandas as pd
from ..base import BaseIndicator, Signal


class MACD(BaseIndicator):
    """Moving Average Convergence Divergence"""
    
    def __init__(self, fast: int = 12, slow: int = 26, signal: int = 9):
        """Initialize MACD
        
        Args:
            fast: Fast EMA period (default: 12)
            slow: Slow EMA period (default: 26)
            signal: Signal line period (default: 9)
        """
        super().__init__(fast=fast, slow=slow, signal=signal)
    
    def calculate(self, data: pd.DataFrame, **params) -> pd.Series:
        """Calculate MACD line
        
        Args:
            data: OHLCV dataframe with 'close' column
            **params: Additional parameters (override defaults)
            
        Returns:
            Series of MACD line values
        """
        self.validate_data(data)
        
        fast = params.get('fast', self.params['fast'])
        slow = params.get('slow', self.params['slow'])
        
        # Calculate EMAs
        ema_fast = data['close'].ewm(span=fast, adjust=False).mean()
        ema_slow = data['close'].ewm(span=slow, adjust=False).mean()
        
        # MACD line
        macd_line = ema_fast - ema_slow
        
        return macd_line
    
    def calculate_full(self, data: pd.DataFrame, **params) -> tuple[pd.Series, pd.Series, pd.Series]:
        """Calculate full MACD (line, signal, histogram)
        
        Args:
            data: OHLCV dataframe
            **params: Additional parameters
            
        Returns:
            Tuple of (macd_line, signal_line, histogram)
        """
        self.validate_data(data)
        
        fast = params.get('fast', self.params['fast'])
        slow = params.get('slow', self.params['slow'])
        signal_period = params.get('signal', self.params['signal'])
        
        # Calculate EMAs
        ema_fast = data['close'].ewm(span=fast, adjust=False).mean()
        ema_slow = data['close'].ewm(span=slow, adjust=False).mean()
        
        # MACD line
        macd_line = ema_fast - ema_slow
        
        # Signal line
        signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()
        
        # Histogram
        histogram = macd_line - signal_line
        
        return macd_line, signal_line, histogram
    
    def generate_signal(
        self,
        values: pd.Series,
        price: pd.Series
    ) -> Signal:
        """Generate signal based on MACD
        
        Note: For full signal, use calculate_full() and analyze histogram
        
        Args:
            values: MACD line values
            price: Price series
            
        Returns:
            Signal (BULLISH if MACD > 0, BEARISH otherwise)
        """
        if len(values) < 2:
            return Signal.NEUTRAL
        
        current = values.iloc[-1]
        previous = values.iloc[-2]
        
        if pd.isna(current) or pd.isna(previous):
            return Signal.NEUTRAL
        
        # Check for crossover
        if current > 0 and previous <= 0:
            return Signal.STRONG_BULLISH
        elif current < 0 and previous >= 0:
            return Signal.STRONG_BEARISH
        elif current > 0:
            return Signal.BULLISH
        elif current < 0:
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
            values: MACD values
            price: Price series
            
        Returns:
            Strength (0.0 to 1.0)
        """
        if len(values) < 2:
            return 0.5
        
        current = values.iloc[-1]
        previous = values.iloc[-2]
        
        if pd.isna(current) or pd.isna(previous):
            return 0.5
        
        # Strength based on MACD momentum
        momentum = abs(current - previous)
        strength = min(1.0, momentum / price.iloc[-1] * 100)  # Normalize
        
        return strength

