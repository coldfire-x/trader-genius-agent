# API Reference

This document provides detailed API reference for all public interfaces in the trading system.

---

## Table of Contents

1. [Configuration API](#configuration-api)
2. [Market Data API](#market-data-api)
3. [Indicators API](#indicators-api)
4. [Trader API](#trader-api)
5. [Prompts API](#prompts-api)
6. [AI Agent API](#ai-agent-api)
7. [Tracer API](#tracer-api)
8. [Bot API](#bot-api)

---

## Configuration API

### `Config`

Main configuration class.

```python
class Config:
    """Main configuration container"""
    
    @classmethod
    def from_yaml(cls, path: str) -> 'Config':
        """Load configuration from YAML file
        
        Args:
            path: Path to YAML configuration file
            
        Returns:
            Config instance
            
        Raises:
            FileNotFoundError: If config file doesn't exist
            ValidationError: If configuration is invalid
        """
        
    @classmethod
    def from_dict(cls, data: dict) -> 'Config':
        """Load configuration from dictionary"""
        
    @classmethod
    def from_env(cls) -> 'Config':
        """Load configuration from environment variables"""
        
    def validate(self) -> None:
        """Validate configuration
        
        Raises:
            ValidationError: If any validation fails
        """
    
    # Properties
    market_data: MarketDataConfig
    indicators: IndicatorsConfig
    trading: TradingConfig
    risk: RiskConfig
    ai: AIConfig
    prompts: PromptsConfig
    tracer: TracerConfig
    bot: BotConfig
```

---

## Market Data API

### `MarketDataProvider`

Abstract base class for market data providers.

```python
class MarketDataProvider(ABC):
    """Abstract market data provider"""
    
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
        """
        
    @abstractmethod
    async def fetch_ticker(self, symbol: str) -> Ticker:
        """Fetch current ticker information"""
        
    @abstractmethod
    async def fetch_orderbook(
        self,
        symbol: str,
        depth: int = 20
    ) -> OrderBook:
        """Fetch order book"""
        
    @abstractmethod
    async def fetch_trades(
        self,
        symbol: str,
        limit: int = 50
    ) -> List[Trade]:
        """Fetch recent trades"""
        
    @abstractmethod
    async def get_open_interest(self, symbol: str) -> float:
        """Get open interest for futures"""
        
    @abstractmethod
    async def get_funding_rate(self, symbol: str) -> float:
        """Get current funding rate"""
        
    @abstractmethod
    async def get_top_symbols_by_volume(
        self,
        limit: int = 20
    ) -> List[str]:
        """Get top symbols by 24h volume"""
        
    @abstractmethod
    async def close(self) -> None:
        """Close connection and cleanup resources"""
```

### `MarketDataFactory`

Factory for creating market data providers.

```python
class MarketDataFactory:
    """Factory for creating market data providers"""
    
    @staticmethod
    def create(
        provider: str,
        config: MarketDataConfig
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
        
    @staticmethod
    def supported_providers() -> List[str]:
        """Get list of supported providers"""
```

### Data Models

```python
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
        
    @classmethod
    def from_dict(cls, data: dict) -> 'OHLCV':
        """Create from dictionary"""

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

@dataclass
class OrderBook:
    """Order book data"""
    symbol: str
    timestamp: datetime
    bids: List[Tuple[float, float]]  # [(price, size), ...]
    asks: List[Tuple[float, float]]
    
    def get_bid_ask_spread(self) -> float:
        """Calculate bid-ask spread"""
        
    def get_mid_price(self) -> float:
        """Calculate mid price"""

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
```

---

## Indicators API

### `IndicatorCalculator`

Main calculator for technical indicators.

```python
class IndicatorCalculator:
    """Calculate technical indicators"""
    
    def __init__(self, config: IndicatorsConfig):
        """Initialize calculator with configuration"""
        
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
            Dictionary mapping indicator names to values
        """
        
    def calculate_with_signals(
        self,
        name: str,
        data: pd.DataFrame,
        **params
    ) -> IndicatorResult:
        """Calculate indicator with trading signals
        
        Returns:
            IndicatorResult with values and signals
        """
        
    def calculate_multi_timeframe(
        self,
        symbol: str,
        timeframes: List[str],
        indicators: List[str],
        market_data_provider: MarketDataProvider
    ) -> Dict[str, Dict[str, pd.Series]]:
        """Calculate indicators across multiple timeframes
        
        Returns:
            Nested dict: {timeframe: {indicator: values}}
        """
```

### Indicator Classes

```python
class BaseIndicator(ABC):
    """Base class for all indicators"""
    
    @abstractmethod
    def calculate(
        self,
        data: pd.DataFrame,
        **params
    ) -> pd.Series:
        """Calculate indicator values"""
        
    @abstractmethod
    def generate_signal(
        self,
        values: pd.Series,
        price: pd.Series
    ) -> Signal:
        """Generate trading signal from indicator"""
        
    def validate_data(self, data: pd.DataFrame) -> None:
        """Validate input data"""

class EMA(BaseIndicator):
    """Exponential Moving Average"""
    
    def calculate(
        self,
        data: pd.DataFrame,
        period: int = 20
    ) -> pd.Series:
        """Calculate EMA
        
        Args:
            data: OHLCV dataframe with 'close' column
            period: EMA period
            
        Returns:
            Series of EMA values
        """

class RSI(BaseIndicator):
    """Relative Strength Index"""
    
    def calculate(
        self,
        data: pd.DataFrame,
        period: int = 14
    ) -> pd.Series:
        """Calculate RSI"""
        
    def generate_signal(
        self,
        values: pd.Series,
        price: pd.Series
    ) -> Signal:
        """Generate signal (overbought/oversold)"""

class MACD(BaseIndicator):
    """Moving Average Convergence Divergence"""
    
    def calculate(
        self,
        data: pd.DataFrame,
        fast: int = 12,
        slow: int = 26,
        signal: int = 9
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """Calculate MACD
        
        Returns:
            Tuple of (macd_line, signal_line, histogram)
        """
```

### Data Models

```python
class Signal(Enum):
    """Trading signal types"""
    STRONG_BULLISH = "strong_bullish"
    BULLISH = "bullish"
    NEUTRAL = "neutral"
    BEARISH = "bearish"
    STRONG_BEARISH = "strong_bearish"

@dataclass
class IndicatorResult:
    """Result of indicator calculation with signals"""
    name: str
    values: pd.Series
    signal: Signal
    strength: float  # 0.0 to 1.0
    metadata: Dict[str, Any]
```

---

## Trader API

### `Trader`

Abstract base class for trading execution.

```python
class Trader(ABC):
    """Abstract trader interface"""
    
    @abstractmethod
    async def get_balance(self) -> Balance:
        """Get account balance"""
        
    @abstractmethod
    async def get_positions(self) -> List[Position]:
        """Get open positions"""
        
    @abstractmethod
    async def get_open_orders(
        self,
        symbol: Optional[str] = None
    ) -> List[Order]:
        """Get open orders"""
        
    @abstractmethod
    async def place_market_order(
        self,
        symbol: str,
        side: OrderSide,
        quantity: float,
        leverage: int = 1,
        **params
    ) -> Order:
        """Place market order"""
        
    @abstractmethod
    async def place_limit_order(
        self,
        symbol: str,
        side: OrderSide,
        price: float,
        quantity: float,
        leverage: int = 1,
        **params
    ) -> Order:
        """Place limit order"""
        
    @abstractmethod
    async def place_stop_loss_order(
        self,
        symbol: str,
        side: OrderSide,
        stop_price: float,
        quantity: float,
        **params
    ) -> Order:
        """Place stop loss order"""
        
    @abstractmethod
    async def place_take_profit_order(
        self,
        symbol: str,
        side: OrderSide,
        price: float,
        quantity: float,
        **params
    ) -> Order:
        """Place take profit order"""
        
    @abstractmethod
    async def cancel_order(self, order_id: str) -> bool:
        """Cancel order"""
        
    @abstractmethod
    async def cancel_all_orders(
        self,
        symbol: Optional[str] = None
    ) -> int:
        """Cancel all orders, returns count"""
        
    @abstractmethod
    async def close_position(
        self,
        symbol: str,
        side: str
    ) -> Order:
        """Close position"""
        
    @abstractmethod
    async def set_leverage(
        self,
        symbol: str,
        leverage: int
    ) -> None:
        """Set leverage for symbol"""
        
    @abstractmethod
    async def close(self) -> None:
        """Close connection"""
```

### `RiskManager`

Risk management validation.

```python
class RiskManager:
    """Validate trades against risk rules"""
    
    def __init__(self, config: RiskConfig):
        """Initialize with risk configuration"""
        
    def can_open_position(
        self,
        symbol: str,
        size_usd: float,
        leverage: int,
        balance: Balance,
        positions: List[Position]
    ) -> Tuple[bool, Optional[str]]:
        """Check if position can be opened
        
        Returns:
            Tuple of (can_open, reason_if_not)
        """
        
    def validate_order(
        self,
        order: Order,
        balance: Balance,
        positions: List[Position]
    ) -> Tuple[bool, Optional[str]]:
        """Validate order against risk rules"""
        
    def calculate_position_size(
        self,
        risk_pct: float,
        stop_loss_pct: float,
        balance: Balance
    ) -> float:
        """Calculate position size based on risk"""
        
    def calculate_leverage(
        self,
        symbol: str,
        target_size_usd: float,
        balance: Balance
    ) -> int:
        """Calculate appropriate leverage"""
```

### Data Models

```python
class OrderType(Enum):
    """Order types"""
    MARKET = "market"
    LIMIT = "limit"
    STOP_MARKET = "stop_market"
    STOP_LIMIT = "stop_limit"
    TAKE_PROFIT = "take_profit"
    TAKE_PROFIT_LIMIT = "take_profit_limit"

class OrderSide(Enum):
    """Order side"""
    BUY = "buy"
    SELL = "sell"

class OrderStatus(Enum):
    """Order status"""
    PENDING = "pending"
    OPEN = "open"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELED = "canceled"
    REJECTED = "rejected"

@dataclass
class Order:
    """Order data"""
    id: str
    symbol: str
    type: OrderType
    side: OrderSide
    price: Optional[float]
    quantity: float
    filled: float
    remaining: float
    status: OrderStatus
    timestamp: datetime
    leverage: int
    fees: float
    average_fill_price: Optional[float]

@dataclass
class Position:
    """Position data"""
    symbol: str
    side: str  # "long" or "short"
    entry_price: float
    current_price: float
    quantity: float
    leverage: int
    unrealized_pnl: float
    unrealized_pnl_pct: float
    realized_pnl: float
    margin_used: float
    liquidation_price: float
    stop_loss: Optional[float]
    take_profit: Optional[float]
    entry_time: datetime
    update_time: datetime

@dataclass
class Balance:
    """Account balance"""
    total_equity: float
    available_balance: float
    margin_used: float
    margin_used_pct: float
    unrealized_pnl: float
    realized_pnl: float
    currency: str
    timestamp: datetime
```

---

## Prompts API

### `PromptBuilder`

Build AI prompts from trading context.

```python
class PromptBuilder:
    """Build prompts for AI trading agent"""
    
    def __init__(self, config: PromptsConfig):
        """Initialize with configuration"""
        
    def build_system_prompt(
        self,
        include_risk_rules: bool = True,
        include_objectives: bool = True,
        include_constraints: bool = True
    ) -> str:
        """Build system prompt"""
        
    def build_trading_context(
        self,
        market_data: Dict[str, Any],
        indicators: Dict[str, Any],
        balance: Balance,
        positions: List[Position],
        performance: Optional[PerformanceHistory] = None
    ) -> str:
        """Build trading context prompt"""
        
    def format_market_data(
        self,
        symbol: str,
        ohlcv: List[OHLCV],
        indicators: Dict[str, pd.Series],
        timeframes: List[str]
    ) -> str:
        """Format market data for prompt"""
        
    def format_positions(
        self,
        positions: List[Position]
    ) -> str:
        """Format positions for prompt"""
        
    def format_performance_history(
        self,
        history: PerformanceHistory
    ) -> str:
        """Format performance history for prompt"""
        
    def build_complete_prompt(
        self,
        system_prompt: str,
        context: str
    ) -> Tuple[str, str]:
        """Build complete prompt
        
        Returns:
            Tuple of (system_prompt, user_prompt)
        """
```

---

## AI Agent API

### `TradingAgent`

AI agent for trading decisions.

```python
class TradingAgent:
    """AI-powered trading agent using agno"""
    
    def __init__(
        self,
        config: AIConfig,
        market_data_provider: MarketDataProvider,
        trader: Trader,
        tracer: Tracer
    ):
        """Initialize agent with dependencies"""
        
    async def decide(
        self,
        context: TradingContext,
        enable_tools: bool = True
    ) -> TradingDecision:
        """Make trading decision
        
        Args:
            context: Current trading context
            enable_tools: Whether to enable tool usage
            
        Returns:
            TradingDecision with actions and reasoning
        """
        
    async def analyze_market(
        self,
        symbol: str,
        timeframes: List[str]
    ) -> MarketAnalysis:
        """Analyze market using AI"""
        
    def get_conversation_history(
        self,
        limit: int = 10
    ) -> List[Message]:
        """Get recent conversation history"""
        
    def clear_memory(self) -> None:
        """Clear conversation memory"""
        
    async def close(self) -> None:
        """Cleanup resources"""
```

### Data Models

```python
@dataclass
class TradingContext:
    """Complete trading context"""
    timestamp: datetime
    cycle_number: int
    runtime_minutes: int
    account: Balance
    positions: List[Position]
    market_data: Dict[str, MarketData]
    indicators: Dict[str, Dict[str, pd.Series]]
    performance_history: Optional[PerformanceHistory]

@dataclass
class TradingDecision:
    """AI trading decision"""
    timestamp: datetime
    cycle_number: int
    chain_of_thought: str
    actions: List[Action]
    confidence: float
    risk_assessment: RiskAssessment
    tool_calls: List[ToolCall]
    processing_time_ms: int

@dataclass
class Action:
    """Trading action"""
    symbol: str
    type: ActionType
    size_usd: float
    leverage: int
    stop_loss: float
    take_profit: float
    confidence: float
    reasoning: str
    risk_reward_ratio: float

class ActionType(Enum):
    """Action types"""
    OPEN_LONG = "open_long"
    OPEN_SHORT = "open_short"
    CLOSE_LONG = "close_long"
    CLOSE_SHORT = "close_short"
    HOLD = "hold"
    WAIT = "wait"
    MODIFY_POSITION = "modify_position"

@dataclass
class RiskAssessment:
    """Risk assessment for decision"""
    total_risk_usd: float
    risk_pct: float
    max_drawdown_pct: float
    margin_safety: float
    position_correlation: float
```

---

## Tracer API

### `Tracer`

Comprehensive system tracing.

```python
class Tracer(ABC):
    """Abstract tracer interface"""
    
    @abstractmethod
    async def log_market_data(
        self,
        symbol: str,
        data: MarketData,
        indicators: Dict[str, Any]
    ) -> None:
        """Log market data snapshot"""
        
    @abstractmethod
    async def log_ai_conversation(
        self,
        cycle_number: int,
        prompt: str,
        response: str,
        tool_calls: List[Dict],
        duration_ms: int
    ) -> None:
        """Log AI conversation"""
        
    @abstractmethod
    async def log_decision(
        self,
        decision: TradingDecision,
        context: TradingContext
    ) -> None:
        """Log trading decision"""
        
    @abstractmethod
    async def log_execution(
        self,
        order: Order,
        result: ExecutionResult,
        decision: Action
    ) -> None:
        """Log trade execution"""
        
    @abstractmethod
    async def log_performance(
        self,
        cycle_number: int,
        metrics: PerformanceMetrics
    ) -> None:
        """Log performance metrics"""
        
    @abstractmethod
    async def query_market_data(
        self,
        symbol: str,
        start_time: datetime,
        end_time: datetime
    ) -> List[MarketDataTrace]:
        """Query historical market data"""
        
    @abstractmethod
    async def query_decisions(
        self,
        start_time: datetime,
        end_time: datetime,
        symbol: Optional[str] = None
    ) -> List[DecisionTrace]:
        """Query historical decisions"""
        
    @abstractmethod
    async def export_to_parquet(
        self,
        output_dir: str,
        start_date: str,
        end_date: str
    ) -> None:
        """Export traces to Parquet for analysis"""
```

---

## Bot API

### `TradingBot`

Main bot orchestrator.

```python
class TradingBot:
    """Main trading bot orchestrator"""
    
    def __init__(self, config: Config):
        """Initialize bot with configuration"""
        
    async def start(self) -> None:
        """Start the trading bot
        
        Runs continuously until stopped
        """
        
    def stop(self) -> None:
        """Stop the trading bot gracefully"""
        
    async def run_cycle(self) -> CycleResult:
        """Run single trading cycle
        
        Returns:
            CycleResult with cycle statistics
        """
        
    def get_status(self) -> BotStatus:
        """Get current bot status"""
        
    async def close(self) -> None:
        """Cleanup and close all resources"""

@dataclass
class BotStatus:
    """Bot status information"""
    is_running: bool
    start_time: datetime
    uptime_seconds: int
    cycle_count: int
    last_cycle_time: Optional[datetime]
    current_balance: float
    total_pnl: float
    total_pnl_pct: float
    active_positions: int
    errors_count: int

@dataclass
class CycleResult:
    """Result of a trading cycle"""
    cycle_number: int
    start_time: datetime
    end_time: datetime
    duration_seconds: float
    decisions_made: int
    trades_executed: int
    errors: List[str]
    success: bool
```

---

## Error Handling

### Custom Exceptions

```python
class TradingError(Exception):
    """Base exception for trading system"""

class ConfigurationError(TradingError):
    """Configuration validation error"""

class MarketDataError(TradingError):
    """Market data fetch error"""

class OrderExecutionError(TradingError):
    """Order execution error"""

class RiskViolationError(TradingError):
    """Risk rule violation"""

class AIError(TradingError):
    """AI agent error"""

class StorageError(TradingError):
    """Storage/trace error"""
```

---

## Usage Examples

### Complete Trading Cycle

```python
# Initialize components
config = Config.from_yaml("config.yaml")
market_data = MarketDataFactory.create("okx", config.market_data)
indicators = IndicatorCalculator(config.indicators)
trader = TraderFactory.create("okx", config.trading)
tracer = TracerFactory.create(config.tracer)
prompts = PromptBuilder(config.prompts)
agent = TradingAgent(config.ai, market_data, trader, tracer)

# Run trading cycle
try:
    # 1. Fetch market data
    symbols = await market_data.get_top_symbols_by_volume(20)
    ohlcv_data = await market_data.fetch_multi_symbol_data(
        symbols,
        timeframe="3m"
    )
    
    # 2. Calculate indicators
    all_indicators = {}
    for symbol, data in ohlcv_data.items():
        all_indicators[symbol] = indicators.calculate_batch(data, [
            {"name": "ema", "period": 20},
            {"name": "rsi", "period": 14},
            {"name": "macd"}
        ])
    
    # 3. Get current state
    balance = await trader.get_balance()
    positions = await trader.get_positions()
    
    # 4. Build context
    context = TradingContext(
        timestamp=datetime.now(),
        cycle_number=1,
        runtime_minutes=0,
        account=balance,
        positions=positions,
        market_data=ohlcv_data,
        indicators=all_indicators,
        performance_history=None
    )
    
    # 5. Get AI decision
    decision = await agent.decide(context)
    
    # 6. Execute trades
    for action in decision.actions:
        if action.type in [ActionType.OPEN_LONG, ActionType.OPEN_SHORT]:
            order = await trader.place_market_order(
                symbol=action.symbol,
                side=OrderSide.BUY if action.type == ActionType.OPEN_LONG else OrderSide.SELL,
                quantity=action.size_usd / ohlcv_data[action.symbol][-1].close,
                leverage=action.leverage
            )
            await tracer.log_execution(order, result, action)
    
    # 7. Log everything
    await tracer.log_decision(decision, context)
    
finally:
    await market_data.close()
    await trader.close()
```

---

This API reference provides comprehensive documentation for all public interfaces in the trading system.

