"""OKX market data provider implementation"""

import ccxt
from datetime import datetime
from typing import List, Optional, Dict, Any
from ..base import MarketDataProvider
from ..models import OHLCV, Ticker, OrderBook, Trade


class OKXMarketDataProvider(MarketDataProvider):
    """Market data provider for OKX exchange using CCXT"""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize OKX provider
        
        Args:
            config: Configuration dictionary
        """
        super().__init__(config)
        
        # Initialize CCXT exchange
        exchange_config = {
            'enableRateLimit': True,
            'options': {
                'defaultType': 'swap',  # Use perpetual swaps
            },
        }
        
        # Add API credentials if provided
        if self.api_key:
            exchange_config['apiKey'] = self.api_key
            exchange_config['secret'] = self.secret
            exchange_config['password'] = self.password
        
        self.exchange = ccxt.okx(exchange_config)
        
        if self.testnet:
            self.exchange.set_sandbox_mode(True)
        
        print(f"✅ Initialized OKX market data provider ({'Testnet' if self.testnet else 'Live'})")
    
    async def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        limit: int = 100,
        since: Optional[datetime] = None
    ) -> List[OHLCV]:
        """Fetch OHLCV data from OKX
        
        Args:
            symbol: Trading symbol (e.g., "BTC/USDT:USDT")
            timeframe: Timeframe (e.g., "1m", "3m", "1h", "4h")
            limit: Number of candles to fetch
            since: Start time for historical data
            
        Returns:
            List of OHLCV data points
        """
        try:
            since_ms = int(since.timestamp() * 1000) if since else None
            
            # Fetch from exchange
            ohlcv_data = self.exchange.fetch_ohlcv(
                symbol,
                timeframe,
                since=since_ms,
                limit=limit
            )
            
            # Convert to OHLCV objects
            result = []
            for candle in ohlcv_data:
                result.append(OHLCV.from_list(candle))
            
            return result
            
        except Exception as e:
            print(f"❌ Error fetching OHLCV for {symbol}: {e}")
            return []
    
    async def fetch_ticker(self, symbol: str) -> Ticker:
        """Fetch ticker data from OKX
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Ticker data
        """
        try:
            ticker_data = self.exchange.fetch_ticker(symbol)
            
            # Helper to safely convert to float
            def safe_float(value, default=0.0):
                return float(value) if value is not None else default
            
            return Ticker(
                symbol=symbol,
                timestamp=datetime.now(),
                last=safe_float(ticker_data.get('last')),
                bid=safe_float(ticker_data.get('bid')),
                ask=safe_float(ticker_data.get('ask')),
                bid_volume=safe_float(ticker_data.get('bidVolume')),
                ask_volume=safe_float(ticker_data.get('askVolume')),
                volume_24h=safe_float(ticker_data.get('quoteVolume')),
                change_24h_pct=safe_float(ticker_data.get('percentage')),
                high_24h=safe_float(ticker_data.get('high')),
                low_24h=safe_float(ticker_data.get('low'))
            )
            
        except Exception as e:
            print(f"❌ Error fetching ticker for {symbol}: {e}")
            raise
    
    async def fetch_orderbook(
        self,
        symbol: str,
        depth: int = 20
    ) -> OrderBook:
        """Fetch order book from OKX
        
        Args:
            symbol: Trading symbol
            depth: Order book depth
            
        Returns:
            OrderBook data
        """
        try:
            ob_data = self.exchange.fetch_order_book(symbol, limit=depth)
            
            # Convert to list of tuples
            bids = [(float(price), float(size)) for price, size in ob_data['bids']]
            asks = [(float(price), float(size)) for price, size in ob_data['asks']]
            
            return OrderBook(
                symbol=symbol,
                timestamp=datetime.now(),
                bids=bids,
                asks=asks
            )
            
        except Exception as e:
            print(f"❌ Error fetching orderbook for {symbol}: {e}")
            raise
    
    async def fetch_trades(
        self,
        symbol: str,
        limit: int = 50
    ) -> List[Trade]:
        """Fetch recent trades from OKX
        
        Args:
            symbol: Trading symbol
            limit: Number of trades to fetch
            
        Returns:
            List of recent trades
        """
        try:
            trades_data = self.exchange.fetch_trades(symbol, limit=limit)
            
            result = []
            for trade in trades_data:
                result.append(Trade(
                    symbol=symbol,
                    timestamp=datetime.fromtimestamp(trade['timestamp'] / 1000),
                    price=float(trade['price']),
                    quantity=float(trade['amount']),
                    side=trade['side'],
                    trade_id=str(trade['id'])
                ))
            
            return result
            
        except Exception as e:
            print(f"❌ Error fetching trades for {symbol}: {e}")
            return []
    
    async def get_open_interest(self, symbol: str) -> float:
        """Get open interest from OKX
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Open interest value
        """
        try:
            oi_data = self.exchange.fetch_open_interest(symbol)
            return float(oi_data.get('openInterestAmount', 0))
        except Exception as e:
            print(f"⚠️  Could not fetch OI for {symbol}: {e}")
            return 0.0
    
    async def get_funding_rate(self, symbol: str) -> float:
        """Get funding rate from OKX
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Current funding rate
        """
        try:
            funding_data = self.exchange.fetch_funding_rate(symbol)
            return float(funding_data.get('fundingRate', 0))
        except Exception as e:
            print(f"⚠️  Could not fetch funding rate for {symbol}: {e}")
            return 0.0
    
    async def get_top_symbols_by_volume(
        self,
        limit: int = 20
    ) -> List[str]:
        """Get top symbols by 24h volume from OKX
        
        Args:
            limit: Number of symbols to return
            
        Returns:
            List of symbol names
        """
        try:
            tickers = self.exchange.fetch_tickers()
            
            # Filter USDT perpetual swaps
            usdt_swaps = []
            for symbol, ticker in tickers.items():
                if "USDT" in symbol and "/USDT:USDT" in symbol:
                    usdt_swaps.append({
                        "symbol": symbol,
                        "volume": float(ticker.get('quoteVolume', 0))
                    })
            
            # Sort by volume and get top N
            usdt_swaps.sort(key=lambda x: x["volume"], reverse=True)
            return [item["symbol"] for item in usdt_swaps[:limit]]
            
        except Exception as e:
            print(f"❌ Error fetching top symbols: {e}")
            return []
    
    async def get_top_symbols_by_oi(
        self,
        limit: int = 20
    ) -> List[str]:
        """Get top symbols by open interest from OKX
        
        Args:
            limit: Number of symbols to return
            
        Returns:
            List of symbol names
        """
        try:
            # Get all tickers first
            tickers = self.exchange.fetch_tickers()
            
            # Get OI for USDT swaps
            usdt_swaps = []
            for symbol in tickers.keys():
                if "USDT" in symbol and "/USDT:USDT" in symbol:
                    try:
                        oi = await self.get_open_interest(symbol)
                        if oi > 0:
                            usdt_swaps.append({
                                "symbol": symbol,
                                "oi": oi
                            })
                    except:
                        continue
            
            # Sort by OI and get top N
            usdt_swaps.sort(key=lambda x: x["oi"], reverse=True)
            return [item["symbol"] for item in usdt_swaps[:limit]]
            
        except Exception as e:
            print(f"❌ Error fetching top symbols by OI: {e}")
            return await self.get_top_symbols_by_volume(limit)  # Fallback
    
    async def close(self) -> None:
        """Close exchange connection"""
        if hasattr(self.exchange, 'close'):
            await self.exchange.close()

