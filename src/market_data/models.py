"""Data models for market data"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Tuple, Dict, Any, Optional


@dataclass
class OHLCV:
    """OHLCV candle data"""
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            "timestamp": self.timestamp.isoformat(),
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'OHLCV':
        """Create from dictionary"""
        return cls(
            timestamp=datetime.fromisoformat(data["timestamp"]) if isinstance(data["timestamp"], str) else data["timestamp"],
            open=float(data["open"]),
            high=float(data["high"]),
            low=float(data["low"]),
            close=float(data["close"]),
            volume=float(data["volume"])
        )
    
    @classmethod
    def from_list(cls, data: List) -> 'OHLCV':
        """Create from list [timestamp, open, high, low, close, volume]"""
        return cls(
            timestamp=datetime.fromtimestamp(data[0] / 1000) if data[0] > 1e10 else datetime.fromtimestamp(data[0]),
            open=float(data[1]),
            high=float(data[2]),
            low=float(data[3]),
            close=float(data[4]),
            volume=float(data[5])
        )


@dataclass
class Ticker:
    """Ticker data"""
    symbol: str
    timestamp: datetime
    last: float
    bid: float
    ask: float
    bid_volume: float
    ask_volume: float
    volume_24h: float
    change_24h_pct: float
    high_24h: float
    low_24h: float
    
    def get_mid_price(self) -> float:
        """Calculate mid price"""
        return (self.bid + self.ask) / 2
    
    def get_spread(self) -> float:
        """Calculate bid-ask spread"""
        return self.ask - self.bid
    
    def get_spread_pct(self) -> float:
        """Calculate bid-ask spread percentage"""
        mid = self.get_mid_price()
        return (self.get_spread() / mid * 100) if mid > 0 else 0.0


@dataclass
class OrderBook:
    """Order book data"""
    symbol: str
    timestamp: datetime
    bids: List[Tuple[float, float]]  # [(price, size), ...]
    asks: List[Tuple[float, float]]
    
    def get_best_bid(self) -> Tuple[float, float]:
        """Get best bid (highest price)"""
        return self.bids[0] if self.bids else (0.0, 0.0)
    
    def get_best_ask(self) -> Tuple[float, float]:
        """Get best ask (lowest price)"""
        return self.asks[0] if self.asks else (0.0, 0.0)
    
    def get_mid_price(self) -> float:
        """Calculate mid price"""
        best_bid = self.get_best_bid()[0]
        best_ask = self.get_best_ask()[0]
        return (best_bid + best_ask) / 2 if best_bid > 0 and best_ask > 0 else 0.0
    
    def get_bid_ask_spread(self) -> float:
        """Calculate bid-ask spread"""
        best_bid = self.get_best_bid()[0]
        best_ask = self.get_best_ask()[0]
        return best_ask - best_bid if best_bid > 0 and best_ask > 0 else 0.0
    
    def get_depth(self, levels: int = 5) -> Dict[str, float]:
        """Calculate order book depth
        
        Args:
            levels: Number of levels to calculate
            
        Returns:
            Dictionary with bid_depth and ask_depth
        """
        bid_depth = sum(size for _, size in self.bids[:levels])
        ask_depth = sum(size for _, size in self.asks[:levels])
        return {"bid_depth": bid_depth, "ask_depth": ask_depth}


@dataclass
class Trade:
    """Trade data"""
    symbol: str
    timestamp: datetime
    price: float
    quantity: float
    side: str  # "buy" or "sell"
    trade_id: str


@dataclass
class LiquidityMetrics:
    """Liquidity metrics for a symbol"""
    symbol: str
    timestamp: datetime
    open_interest: float
    oi_value_usd: float
    funding_rate: float
    volume_24h: float
    avg_trade_size: float
    is_liquid: bool
    liquidity_score: float
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            "symbol": self.symbol,
            "timestamp": self.timestamp.isoformat(),
            "open_interest": self.open_interest,
            "oi_value_usd": self.oi_value_usd,
            "funding_rate": self.funding_rate,
            "volume_24h": self.volume_24h,
            "avg_trade_size": self.avg_trade_size,
            "is_liquid": self.is_liquid,
            "liquidity_score": self.liquidity_score
        }


@dataclass
class TimeframeData:
    """Market data for a specific timeframe"""
    timeframe: str
    ohlcv: List[OHLCV] = field(default_factory=list)
    indicators: Dict[str, Any] = field(default_factory=dict)
    
    def get_latest_close(self) -> float:
        """Get latest close price"""
        return self.ohlcv[-1].close if self.ohlcv else 0.0
    
    def get_price_change_pct(self, periods: int = 1) -> float:
        """Calculate price change percentage"""
        if len(self.ohlcv) < periods + 1:
            return 0.0
        
        old_price = self.ohlcv[-periods-1].close
        new_price = self.ohlcv[-1].close
        return ((new_price - old_price) / old_price * 100) if old_price > 0 else 0.0


@dataclass
class MarketData:
    """Complete market data for a symbol"""
    symbol: str
    timestamp: datetime
    timeframes: Dict[str, TimeframeData] = field(default_factory=dict)
    ticker: Optional[Ticker] = None
    orderbook: Optional[OrderBook] = None
    liquidity_metrics: Optional[LiquidityMetrics] = None
    open_interest: float = 0.0  # Open interest in contracts
    open_interest_value: float = 0.0  # Open interest in USD
    funding_rate: float = 0.0  # Current funding rate
    
    def get_timeframe(self, timeframe: str) -> Optional[TimeframeData]:
        """Get data for specific timeframe"""
        return self.timeframes.get(timeframe)
    
    def get_latest_price(self) -> float:
        """Get latest price from any available source"""
        if self.ticker:
            return self.ticker.last
        
        # Try to get from shortest timeframe
        for tf in ["1m", "3m", "5m", "15m", "1h"]:
            if tf in self.timeframes and self.timeframes[tf].ohlcv:
                return self.timeframes[tf].ohlcv[-1].close
        
        return 0.0
    
    @property
    def current_price(self) -> float:
        """Alias for get_latest_price()"""
        return self.get_latest_price()
    
    def is_liquid(self) -> bool:
        """Check if symbol has sufficient liquidity"""
        if self.liquidity_metrics:
            return self.liquidity_metrics.is_liquid
        return False

