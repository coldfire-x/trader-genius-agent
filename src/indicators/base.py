"""Base indicator class and common types"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict
import pandas as pd


class Signal(Enum):
    """Trading signal types"""
    STRONG_BULLISH = "strong_bullish"
    BULLISH = "bullish"
    NEUTRAL = "neutral"
    BEARISH = "bearish"
    STRONG_BEARISH = "strong_bearish"
    OVERBOUGHT = "overbought"
    OVERSOLD = "oversold"


@dataclass
class IndicatorResult:
    """Result of indicator calculation with signals"""
    name: str
    values: pd.Series
    signal: Signal
    strength: float  # 0.0 to 1.0
    metadata: Dict[str, Any]
    
    def get_latest_value(self) -> float:
        """Get latest indicator value"""
        return float(self.values.iloc[-1]) if len(self.values) > 0 else 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "name": self.name,
            "latest_value": self.get_latest_value(),
            "signal": self.signal.value,
            "strength": self.strength,
            "metadata": self.metadata
        }


class BaseIndicator(ABC):
    """Abstract base class for all indicators"""
    
    def __init__(self, **params):
        """Initialize indicator with parameters
        
        Args:
            **params: Indicator-specific parameters
        """
        self.params = params
        self.name = self.__class__.__name__.lower()
    
    @abstractmethod
    def calculate(self, data: pd.DataFrame, **params) -> pd.Series:
        """Calculate indicator values
        
        Args:
            data: OHLCV dataframe with columns: open, high, low, close, volume
            **params: Additional parameters (override defaults)
            
        Returns:
            Series of indicator values
        """
        pass
    
    def generate_signal(
        self,
        values: pd.Series,
        price: pd.Series
    ) -> Signal:
        """Generate trading signal from indicator
        
        Args:
            values: Indicator values
            price: Price series
            
        Returns:
            Trading signal
        """
        # Default implementation: neutral
        return Signal.NEUTRAL
    
    def calculate_strength(
        self,
        values: pd.Series,
        price: pd.Series
    ) -> float:
        """Calculate signal strength (0.0 to 1.0)
        
        Args:
            values: Indicator values
            price: Price series
            
        Returns:
            Signal strength
        """
        # Default implementation: neutral strength
        return 0.5
    
    def calculate_with_signal(
        self,
        data: pd.DataFrame,
        **params
    ) -> IndicatorResult:
        """Calculate indicator with trading signal
        
        Args:
            data: OHLCV dataframe
            **params: Additional parameters
            
        Returns:
            IndicatorResult with values and signals
        """
        # Calculate indicator
        values = self.calculate(data, **params)
        
        # Generate signal
        signal = self.generate_signal(values, data['close'])
        
        # Calculate strength
        strength = self.calculate_strength(values, data['close'])
        
        # Metadata
        metadata = {
            "params": {**self.params, **params},
            "latest_value": float(values.iloc[-1]) if len(values) > 0 else 0.0
        }
        
        return IndicatorResult(
            name=self.name,
            values=values,
            signal=signal,
            strength=strength,
            metadata=metadata
        )
    
    def validate_data(self, data: pd.DataFrame) -> None:
        """Validate input data
        
        Args:
            data: OHLCV dataframe
            
        Raises:
            ValueError: If data is invalid
        """
        required_columns = ['open', 'high', 'low', 'close', 'volume']
        missing = [col for col in required_columns if col not in data.columns]
        
        if missing:
            raise ValueError(f"Missing required columns: {', '.join(missing)}")
        
        if len(data) == 0:
            raise ValueError("Empty dataframe")
    
    def __repr__(self) -> str:
        params_str = ', '.join(f"{k}={v}" for k, v in self.params.items())
        return f"{self.__class__.__name__}({params_str})"

