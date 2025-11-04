"""Base class for market data providers"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional, Dict, Any
from .models import OHLCV, Ticker, OrderBook, Trade, LiquidityMetrics, MarketData


class MarketDataProvider(ABC):
    """Abstract base class for market data providers"""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize provider with configuration
        
        Args:
            config: Provider-specific configuration
        """
        self.config = config
        self.testnet = config.get("testnet", False)
        self.rate_limit = config.get("rate_limit", 10)
        
        # API credentials (optional, for authenticated requests)
        self.api_key = config.get("api_key", "")
        self.secret = config.get("secret", "")
        self.password = config.get("password", "")
    
    @abstractmethod
    async def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        limit: int = 100,
        since: Optional[datetime] = None
    ) -> List[OHLCV]:
        """Fetch OHLCV data
        
        Args:
            symbol: Trading symbol (e.g., "BTC/USDT:USDT")
            timeframe: Timeframe (e.g., "1m", "3m", "1h", "4h")
            limit: Number of candles to fetch
            since: Start time for historical data
            
        Returns:
            List of OHLCV data points
            
        Raises:
            Exception: If fetch fails
        """
        pass
    
    @abstractmethod
    async def fetch_ticker(self, symbol: str) -> Ticker:
        """Fetch current ticker information
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Ticker data
        """
        pass
    
    @abstractmethod
    async def fetch_orderbook(
        self,
        symbol: str,
        depth: int = 20
    ) -> OrderBook:
        """Fetch order book
        
        Args:
            symbol: Trading symbol
            depth: Order book depth
            
        Returns:
            OrderBook data
        """
        pass
    
    @abstractmethod
    async def fetch_trades(
        self,
        symbol: str,
        limit: int = 50
    ) -> List[Trade]:
        """Fetch recent trades
        
        Args:
            symbol: Trading symbol
            limit: Number of trades to fetch
            
        Returns:
            List of recent trades
        """
        pass
    
    @abstractmethod
    async def get_open_interest(self, symbol: str) -> float:
        """Get open interest for futures
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Open interest value
        """
        pass
    
    @abstractmethod
    async def get_funding_rate(self, symbol: str) -> float:
        """Get current funding rate
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Funding rate
        """
        pass
    
    @abstractmethod
    async def get_top_symbols_by_volume(
        self,
        limit: int = 20
    ) -> List[str]:
        """Get top symbols by 24h volume
        
        Args:
            limit: Number of symbols to return
            
        Returns:
            List of symbol names
        """
        pass
    
    async def get_top_symbols_by_oi(
        self,
        limit: int = 20
    ) -> List[str]:
        """Get top symbols by open interest
        
        Args:
            limit: Number of symbols to return
            
        Returns:
            List of symbol names
        """
        # Default implementation: return by volume
        return await self.get_top_symbols_by_volume(limit)
    
    async def get_liquidity_metrics(
        self,
        symbol: str,
        min_liquidity_usd: float = 15_000_000
    ) -> LiquidityMetrics:
        """Calculate liquidity metrics for a symbol
        
        Args:
            symbol: Trading symbol
            min_liquidity_usd: Minimum liquidity threshold
            
        Returns:
            LiquidityMetrics
        """
        # Fetch required data
        ticker = await self.fetch_ticker(symbol)
        oi = await self.get_open_interest(symbol)
        funding = await self.get_funding_rate(symbol)
        
        # Calculate metrics
        oi_value_usd = oi * ticker.last
        is_liquid = oi_value_usd >= min_liquidity_usd
        
        # Simple liquidity score (0-100)
        liquidity_score = min(100, (oi_value_usd / min_liquidity_usd) * 50 + 
                             min(50, (ticker.volume_24h / 1_000_000) * 5))
        
        return LiquidityMetrics(
            symbol=symbol,
            timestamp=datetime.now(),
            open_interest=oi,
            oi_value_usd=oi_value_usd,
            funding_rate=funding,
            volume_24h=ticker.volume_24h,
            avg_trade_size=ticker.volume_24h / 1000,  # Rough estimate
            is_liquid=is_liquid,
            liquidity_score=liquidity_score
        )
    
    async def fetch_multi_symbol_data(
        self,
        symbols: List[str],
        timeframe: str,
        limit: int = 100
    ) -> Dict[str, List[OHLCV]]:
        """Fetch OHLCV data for multiple symbols
        
        Args:
            symbols: List of trading symbols
            timeframe: Timeframe
            limit: Number of candles per symbol
            
        Returns:
            Dictionary mapping symbols to OHLCV lists
        """
        result = {}
        for symbol in symbols:
            try:
                ohlcv = await self.fetch_ohlcv(symbol, timeframe, limit)
                if ohlcv:
                    result[symbol] = ohlcv
            except Exception as e:
                print(f"⚠️  Failed to fetch {symbol}: {e}")
        return result
    
    async def fetch_market_data(
        self,
        symbol: str,
        timeframes: List[str],
        min_liquidity_usd: float = 15_000_000
    ) -> Optional[MarketData]:
        """Fetch complete market data for a symbol
        
        Args:
            symbol: Trading symbol
            timeframes: List of timeframes to fetch
            min_liquidity_usd: Minimum liquidity threshold
            
        Returns:
            MarketData or None if fails liquidity check
        """
        try:
            # Fetch ticker first to get current price
            ticker = await self.fetch_ticker(symbol)
            
            # Fetch open interest and funding rate
            oi = await self.get_open_interest(symbol)
            funding_rate = await self.get_funding_rate(symbol)
            
            # Calculate OI value in USD (OI contracts * current price)
            current_price = ticker.last if ticker else 0.0
            oi_value = oi * current_price
            
            # Check liquidity with OI value
            if oi_value < min_liquidity_usd:
                # Return MarketData with OI info so caller can see why it failed
                return MarketData(
                    symbol=symbol,
                    timestamp=datetime.now(),
                    timeframes={},
                    ticker=ticker,
                    open_interest=oi,
                    open_interest_value=oi_value,
                    funding_rate=funding_rate
                )
            
            # Fetch OHLCV for all timeframes
            from .models import TimeframeData
            timeframe_data = {}
            for tf in timeframes:
                ohlcv = await self.fetch_ohlcv(symbol, tf, limit=100)
                if ohlcv:
                    timeframe_data[tf] = TimeframeData(timeframe=tf, ohlcv=ohlcv)
            
            # Get liquidity metrics
            liquidity = await self.get_liquidity_metrics(symbol, min_liquidity_usd)
            
            return MarketData(
                symbol=symbol,
                timestamp=datetime.now(),
                timeframes=timeframe_data,
                ticker=ticker,
                liquidity_metrics=liquidity,
                open_interest=oi,
                open_interest_value=oi_value,
                funding_rate=funding_rate
            )
            
        except Exception as e:
            print(f"❌ Error fetching market data for {symbol}: {e}")
            return None
    
    @abstractmethod
    async def close(self) -> None:
        """Close connection and cleanup resources"""
        pass
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(testnet={self.testnet})"

