"""Factory for creating market data providers"""

from typing import Dict, Any, List
from .base import MarketDataProvider
from .crypto.okx_provider import OKXMarketDataProvider


class MarketDataFactory:
    """Factory for creating market data providers"""
    
    # Registry of available providers
    _providers = {
        "okx": OKXMarketDataProvider,
        # Future providers:
        # "binance": BinanceMarketDataProvider,
        # "bybit": BybitMarketDataProvider,
        # "alpaca": AlpacaMarketDataProvider,  # Stock
        # "yahoo": YahooMarketDataProvider,    # Stock
    }
    
    @classmethod
    def create(
        cls,
        provider: str,
        config: Dict[str, Any]
    ) -> MarketDataProvider:
        """Create market data provider
        
        Args:
            provider: Provider name ("okx", "binance", etc.)
            config: Provider configuration
            
        Returns:
            MarketDataProvider instance
            
        Raises:
            ValueError: If provider is not supported
        """
        provider_lower = provider.lower()
        
        if provider_lower not in cls._providers:
            raise ValueError(
                f"Unsupported provider: {provider}. "
                f"Supported providers: {', '.join(cls.supported_providers())}"
            )
        
        provider_class = cls._providers[provider_lower]
        return provider_class(config)
    
    @classmethod
    def supported_providers(cls) -> List[str]:
        """Get list of supported providers
        
        Returns:
            List of provider names
        """
        return list(cls._providers.keys())
    
    @classmethod
    def register_provider(
        cls,
        name: str,
        provider_class: type
    ) -> None:
        """Register a new provider (for extensions)
        
        Args:
            name: Provider name
            provider_class: Provider class (must inherit from MarketDataProvider)
        """
        if not issubclass(provider_class, MarketDataProvider):
            raise ValueError(
                f"Provider class must inherit from MarketDataProvider"
            )
        
        cls._providers[name.lower()] = provider_class
        print(f"✅ Registered market data provider: {name}")

