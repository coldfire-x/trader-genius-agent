"""Simple Moving Average indicator"""

import pandas as pd
from ..base import BaseIndicator, Signal


class SMA(BaseIndicator):
    """Simple Moving Average"""
    
    def __init__(self, period: int = 20):
        """Initialize SMA
        
        Args:
            period: SMA period (default: 20)
        """
        super().__init__(period=period)
    
    def calculate(self, data: pd.DataFrame, **params) -> pd.Series:
        """Calculate SMA
        
        Args:
            data: OHLCV dataframe with 'close' column
            **params: Additional parameters (override defaults)
            
        Returns:
            Series of SMA values
        """
        self.validate_data(data)
        
        period = params.get('period', self.params['period'])
        
        sma = data['close'].rolling(window=period).mean()
        return sma
    
    def generate_signal(
        self,
        values: pd.Series,
        price: pd.Series
    ) -> Signal:
        """Generate signal based on price vs SMA
        
        Args:
            values: SMA values
            price: Price series
            
        Returns:
            Signal (BULLISH if price > SMA, BEARISH otherwise)
        """
        if len(values) == 0 or len(price) == 0:
            return Signal.NEUTRAL
        
        current_price = price.iloc[-1]
        sma_value = values.iloc[-1]
        
        if pd.isna(sma_value):
            return Signal.NEUTRAL
        
        return Signal.BULLISH if current_price > sma_value else Signal.BEARISH

