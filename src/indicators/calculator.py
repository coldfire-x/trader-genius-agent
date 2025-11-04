"""Indicator calculator for batch processing"""

from typing import Dict, List, Any, Optional
import pandas as pd
from .base import BaseIndicator, IndicatorResult
from .trend.ema import EMA
from .trend.sma import SMA
from .trend.macd import MACD
from .momentum.rsi import RSI
from .volume.obv import OBV
from .volatility.atr import ATR


class IndicatorCalculator:
    """Calculate technical indicators with batch processing support"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize calculator
        
        Args:
            config: Configuration dictionary with indicator parameters
        """
        self.config = config or {}
        
        # Registry of available indicators
        self._indicators = {
            "ema": EMA,
            "sma": SMA,
            "macd": MACD,
            "rsi": RSI,
            "obv": OBV,
            "atr": ATR
        }
        
        # Cache for indicator instances
        self._cache = {}
    
    def calculate(
        self,
        name: str,
        data: pd.DataFrame,
        **params
    ) -> pd.Series:
        """Calculate single indicator
        
        Args:
            name: Indicator name (e.g., "ema", "rsi", "macd")
            data: OHLCV dataframe
            **params: Indicator-specific parameters
            
        Returns:
            Series of indicator values
            
        Raises:
            ValueError: If indicator name is not supported
        """
        indicator = self._get_indicator(name, **params)
        return indicator.calculate(data, **params)
    
    def calculate_batch(
        self,
        data: pd.DataFrame,
        indicators: List[Dict[str, Any]]
    ) -> Dict[str, pd.Series]:
        """Calculate multiple indicators
        
        Args:
            data: OHLCV dataframe
            indicators: List of indicator specs
                Example: [
                    {"name": "ema", "period": 20},
                    {"name": "rsi", "period": 14}
                ]
                
        Returns:
            Dictionary mapping indicator keys to values
        """
        results = {}
        
        for spec in indicators:
            name = spec.get("name")
            if not name:
                continue
            
            # Extract parameters (exclude 'name')
            params = {k: v for k, v in spec.items() if k != "name"}
            
            # Create unique key for this indicator config
            key = self._make_indicator_key(name, params)
            
            try:
                values = self.calculate(name, data, **params)
                results[key] = values
            except Exception as e:
                print(f"⚠️  Error calculating {key}: {e}")
        
        return results
    
    def calculate_with_signals(
        self,
        name: str,
        data: pd.DataFrame,
        **params
    ) -> IndicatorResult:
        """Calculate indicator with trading signals
        
        Args:
            name: Indicator name
            data: OHLCV dataframe
            **params: Indicator-specific parameters
            
        Returns:
            IndicatorResult with values and signals
        """
        indicator = self._get_indicator(name, **params)
        return indicator.calculate_with_signal(data, **params)
    
    def calculate_multi_timeframe(
        self,
        symbol_data: Dict[str, pd.DataFrame],
        indicators: List[str],
        indicator_params: Optional[Dict[str, Dict[str, Any]]] = None
    ) -> Dict[str, Dict[str, pd.Series]]:
        """Calculate indicators across multiple timeframes
        
        Args:
            symbol_data: Dictionary mapping timeframes to OHLCV dataframes
                Example: {"3m": df_3m, "4h": df_4h}
            indicators: List of indicator names
            indicator_params: Optional parameters for each indicator
            
        Returns:
            Nested dict: {timeframe: {indicator: values}}
        """
        indicator_params = indicator_params or {}
        results = {}
        
        for timeframe, data in symbol_data.items():
            results[timeframe] = {}
            
            for indicator_name in indicators:
                params = indicator_params.get(indicator_name, {})
                try:
                    values = self.calculate(indicator_name, data, **params)
                    results[timeframe][indicator_name] = values
                except Exception as e:
                    print(f"⚠️  Error calculating {indicator_name} for {timeframe}: {e}")
        
        return results
    
    def calculate_all_for_timeframe(
        self,
        data: pd.DataFrame,
        include_signals: bool = False
    ) -> Dict[str, Any]:
        """Calculate all configured indicators for a single timeframe
        
        Args:
            data: OHLCV dataframe
            include_signals: Whether to include trading signals
            
        Returns:
            Dictionary of all indicator values
        """
        results = {}
        
        # Get enabled indicators from config
        enabled = self.config.get("enabled", list(self._indicators.keys()))
        
        for name in enabled:
            try:
                if include_signals:
                    result = self.calculate_with_signals(name, data)
                    results[name] = result
                else:
                    values = self.calculate(name, data)
                    results[name] = values
            except Exception as e:
                print(f"⚠️  Error calculating {name}: {e}")
        
        return results
    
    def _get_indicator(self, name: str, **params) -> BaseIndicator:
        """Get indicator instance (with caching)
        
        Args:
            name: Indicator name
            **params: Indicator parameters
            
        Returns:
            Indicator instance
            
        Raises:
            ValueError: If indicator not found
        """
        name_lower = name.lower()
        
        if name_lower not in self._indicators:
            raise ValueError(
                f"Unknown indicator: {name}. "
                f"Supported: {', '.join(self._indicators.keys())}"
            )
        
        # Create cache key
        cache_key = self._make_indicator_key(name_lower, params)
        
        # Check cache
        if cache_key not in self._cache:
            indicator_class = self._indicators[name_lower]
            self._cache[cache_key] = indicator_class(**params)
        
        return self._cache[cache_key]
    
    @staticmethod
    def _make_indicator_key(name: str, params: Dict[str, Any]) -> str:
        """Create unique key for indicator with parameters
        
        Args:
            name: Indicator name
            params: Parameters dictionary
            
        Returns:
            Unique key string
        """
        if not params:
            return name
        
        param_str = "_".join(f"{k}{v}" for k, v in sorted(params.items()))
        return f"{name}_{param_str}"
    
    def supported_indicators(self) -> List[str]:
        """Get list of supported indicators
        
        Returns:
            List of indicator names
        """
        return list(self._indicators.keys())
    
    def register_indicator(self, name: str, indicator_class: type) -> None:
        """Register custom indicator
        
        Args:
            name: Indicator name
            indicator_class: Indicator class (must inherit from BaseIndicator)
            
        Raises:
            ValueError: If indicator_class doesn't inherit from BaseIndicator
        """
        if not issubclass(indicator_class, BaseIndicator):
            raise ValueError("Indicator class must inherit from BaseIndicator")
        
        self._indicators[name.lower()] = indicator_class
        print(f"✅ Registered indicator: {name}")

