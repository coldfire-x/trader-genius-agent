"""Factory for creating traders"""

from typing import Dict, Any, List
from .base import Trader
from .okx.trader import OKXTrader


class TraderFactory:
    """Factory for creating trader instances"""
    
    # Registry of available traders
    _traders = {
        "okx": OKXTrader,
        # Future traders:
        # "binance": BinanceTrader,
        # "bybit": BybitTrader,
    }
    
    @classmethod
    def create(
        cls,
        exchange: str,
        config: Dict[str, Any]
    ) -> Trader:
        """Create trader instance
        
        Args:
            exchange: Exchange name ("okx", "binance", etc.)
            config: Trader configuration
            
        Returns:
            Trader instance
            
        Raises:
            ValueError: If exchange is not supported
        """
        exchange_lower = exchange.lower()
        
        if exchange_lower not in cls._traders:
            raise ValueError(
                f"Unsupported exchange: {exchange}. "
                f"Supported exchanges: {', '.join(cls.supported_exchanges())}"
            )
        
        trader_class = cls._traders[exchange_lower]
        return trader_class(config)
    
    @classmethod
    def supported_exchanges(cls) -> List[str]:
        """Get list of supported exchanges
        
        Returns:
            List of exchange names
        """
        return list(cls._traders.keys())
    
    @classmethod
    def register_trader(
        cls,
        name: str,
        trader_class: type
    ) -> None:
        """Register a new trader (for extensions)
        
        Args:
            name: Exchange name
            trader_class: Trader class (must inherit from Trader)
        """
        if not issubclass(trader_class, Trader):
            raise ValueError("Trader class must inherit from Trader")
        
        cls._traders[name.lower()] = trader_class
        print(f"✅ Registered trader: {name}")

