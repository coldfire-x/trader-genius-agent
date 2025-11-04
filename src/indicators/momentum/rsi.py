"""RSI (Relative Strength Index) indicator"""

import pandas as pd
from ..base import BaseIndicator, Signal


class RSI(BaseIndicator):
    """Relative Strength Index"""
    
    def __init__(self, period: int = 14):
        """Initialize RSI
        
        Args:
            period: RSI period (default: 14)
        """
        super().__init__(period=period)
    
    def calculate(self, data: pd.DataFrame, **params) -> pd.Series:
        """Calculate RSI
        
        Args:
            data: OHLCV dataframe with 'close' column
            **params: Additional parameters (override defaults)
            
        Returns:
            Series of RSI values (0-100)
        """
        self.validate_data(data)
        
        period = params.get('period', self.params['period'])
        
        # Calculate price changes
        delta = data['close'].diff()
        
        # Separate gains and losses
        gain = delta.where(delta > 0, 0)
        loss = -delta.where(delta < 0, 0)
        
        # Calculate average gain and loss
        avg_gain = gain.rolling(window=period).mean()
        avg_loss = loss.rolling(window=period).mean()
        
        # Calculate RS
        rs = avg_gain / avg_loss
        
        # Calculate RSI
        rsi = 100 - (100 / (1 + rs))
        
        # Fill NaN values with 50 (neutral)
        rsi = rsi.fillna(50)
        
        return rsi
    
    def generate_signal(
        self,
        values: pd.Series,
        price: pd.Series
    ) -> Signal:
        """Generate signal based on RSI levels
        
        Args:
            values: RSI values
            price: Price series
            
        Returns:
            Signal based on overbought/oversold levels
        """
        if len(values) == 0:
            return Signal.NEUTRAL
        
        current_rsi = values.iloc[-1]
        
        if pd.isna(current_rsi):
            return Signal.NEUTRAL
        
        # Traditional RSI levels
        if current_rsi >= 80:
            return Signal.OVERBOUGHT  # Strong overbought
        elif current_rsi >= 70:
            return Signal.STRONG_BEARISH  # Overbought
        elif current_rsi <= 20:
            return Signal.OVERSOLD  # Strong oversold
        elif current_rsi <= 30:
            return Signal.STRONG_BULLISH  # Oversold
        elif current_rsi > 50:
            return Signal.BULLISH
        elif current_rsi < 50:
            return Signal.BEARISH
        else:
            return Signal.NEUTRAL
    
    def calculate_strength(
        self,
        values: pd.Series,
        price: pd.Series
    ) -> float:
        """Calculate signal strength based on RSI extremes
        
        Args:
            values: RSI values
            price: Price series
            
        Returns:
            Strength (0.0 to 1.0)
        """
        if len(values) == 0:
            return 0.5
        
        current_rsi = values.iloc[-1]
        
        if pd.isna(current_rsi):
            return 0.5
        
        # Strength increases as RSI approaches extremes
        if current_rsi > 50:
            # Bullish side: strength increases as RSI approaches 100
            strength = (current_rsi - 50) / 50
        else:
            # Bearish side: strength increases as RSI approaches 0
            strength = (50 - current_rsi) / 50
        
        return min(1.0, max(0.0, strength))
    
    def is_overbought(self, values: pd.Series, threshold: float = 70) -> bool:
        """Check if RSI indicates overbought conditions
        
        Args:
            values: RSI values
            threshold: Overbought threshold (default: 70)
            
        Returns:
            True if overbought
        """
        if len(values) == 0:
            return False
        return values.iloc[-1] >= threshold
    
    def is_oversold(self, values: pd.Series, threshold: float = 30) -> bool:
        """Check if RSI indicates oversold conditions
        
        Args:
            values: RSI values
            threshold: Oversold threshold (default: 30)
            
        Returns:
            True if oversold
        """
        if len(values) == 0:
            return False
        return values.iloc[-1] <= threshold

