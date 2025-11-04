# Module Specifications

This document provides detailed specifications for each module in the trading system.

---

## 1. Configuration Module

### Location: `src/config/`

### Purpose
Centralized, type-safe configuration management with support for multiple environments and validation.

### Public API

```python
# Load configuration
config = Config.from_yaml("config.yaml")
config = Config.from_dict(data)
config = Config.from_env()

# Access configuration
config.trading.exchange  # "okx"
config.ai.provider       # "deepseek"
config.risk.max_leverage # 5

# Validate configuration
config.validate()
```

### Configuration Schema

```yaml
# Market Data Configuration
market_data:
  default_provider: "okx"
  cache_ttl: 60  # seconds
  providers:
    okx:
      testnet: false
      rate_limit: 10  # requests per second
    binance:
      testnet: false
      rate_limit: 20

# Indicators Configuration
indicators:
  default_timeframes: ["3m", "4h"]
  enabled:
    - macd
    - rsi
    - ema
    - obv
  parameters:
    macd:
      fast_period: 12
      slow_period: 26
      signal_period: 9
    rsi:
      period: 14
    ema:
      periods: [20, 50, 200]

# Trading Configuration
trading:
  exchange: "okx"
  api_key: "${OKX_API_KEY}"
  secret_key: "${OKX_SECRET_KEY}"
  passphrase: "${OKX_PASSPHRASE}"
  testnet: false
  order_types:
    - market
    - limit
    - stop_market
  
# Risk Management Configuration
risk:
  max_positions: 3
  max_leverage: 5
  btc_eth_leverage: 5
  altcoin_leverage: 5
  max_position_size_pct: 1.5
  min_risk_reward_ratio: 2.0
  max_margin_usage_pct: 90.0
  min_liquidity_usd: 15000000
  stop_loss_required: true
  take_profit_required: true

# AI Agent Configuration
ai:
  provider: "deepseek"  # openai, anthropic, deepseek, qwen
  api_key: "${DEEPSEEK_API_KEY}"
  model: "deepseek-chat"
  temperature: 0.5
  max_tokens: 4000
  enable_tools: true
  enable_memory: true
  max_retries: 3

# Prompts Configuration
prompts:
  template_dir: "src/prompts/templates"
  system_prompt: "trading_system.txt"
  include_performance: true
  include_risk_rules: true
  max_prompt_length: 100000

# Tracer Configuration
tracer:
  enabled: true
  storage_backend: "file"  # file, sqlite, postgres
  base_path: "traces"
  log_market_data: true
  log_ai_conversations: true
  log_decisions: true
  log_executions: true
  retention_days: 90
  rotation_policy: "daily"
  export_formats: ["json", "parquet"]

# Bot Configuration
bot:
  scan_interval_minutes: 3
  running_mode: "automatic"  # automatic, manual, paper
  initial_balance: 0.0
  enable_performance_tracking: true
  enable_learning: true

# Symbols Configuration
symbols:
  use_ai500: false
  use_oi_top: false
  default_symbols:
    - "BTC/USDT:USDT"
    - "ETH/USDT:USDT"
    - "SOL/USDT:USDT"

# Performance Tracking
performance:
  lookback_cycles: 20
  skip_after_losses: 3
  min_symbol_win_rate: 0.3
  calculate_sharpe: true
```

---

## 2. Market Data Module

### Location: `src/market_data/`

### Purpose
Fetch and normalize market data from various exchanges and asset types.

### Public API

```python
# Create provider
provider = MarketDataFactory.create("okx", config)

# Fetch data
ohlcv = await provider.fetch_ohlcv(
    symbol="BTC/USDT:USDT",
    timeframe="3m",
    limit=100
)

ticker = await provider.fetch_ticker("BTC/USDT:USDT")
orderbook = await provider.fetch_orderbook("BTC/USDT:USDT")
trades = await provider.fetch_trades("BTC/USDT:USDT", limit=50)

# Batch operations
symbols = ["BTC/USDT:USDT", "ETH/USDT:USDT"]
data = await provider.fetch_multi_symbol_data(symbols, timeframe="3m")

# Get top symbols
top_by_volume = await provider.get_top_symbols_by_volume(limit=20)
top_by_oi = await provider.get_top_symbols_by_oi(limit=20)

# Market metrics
liquidity = await provider.get_liquidity_metrics("BTC/USDT:USDT")
funding_rate = await provider.get_funding_rate("BTC/USDT:USDT")
open_interest = await provider.get_open_interest("BTC/USDT:USDT")

# Close connection
await provider.close()
```

### Data Models

```python
@dataclass
class OHLCV:
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float

@dataclass
class Ticker:
    symbol: str
    timestamp: datetime
    last: float
    bid: float
    ask: float
    volume_24h: float
    change_24h_pct: float

@dataclass
class OrderBook:
    symbol: str
    timestamp: datetime
    bids: List[Tuple[float, float]]  # (price, quantity)
    asks: List[Tuple[float, float]]
    
@dataclass
class LiquidityMetrics:
    symbol: str
    open_interest: float
    oi_value_usd: float
    funding_rate: float
    volume_24h: float
    is_liquid: bool
```

---

## 3. Indicators Module

### Location: `src/indicators/`

### Purpose
Calculate technical indicators and generate trading signals.

### Public API

```python
# Create calculator
calculator = IndicatorCalculator(config)

# Calculate single indicator
ema_20 = calculator.calculate("ema", ohlcv_data, period=20)
rsi = calculator.calculate("rsi", ohlcv_data, period=14)
macd = calculator.calculate("macd", ohlcv_data)

# Calculate multiple indicators
indicators = calculator.calculate_batch(ohlcv_data, [
    {"name": "ema", "period": 20},
    {"name": "rsi", "period": 14},
    {"name": "macd"},
    {"name": "obv"}
])

# Get indicator with signals
result = calculator.calculate_with_signals("rsi", ohlcv_data, period=14)
# Returns: IndicatorResult(values=[...], signal="oversold", strength=0.8)

# Multi-timeframe calculation
mtf_indicators = calculator.calculate_multi_timeframe(
    symbol="BTC/USDT:USDT",
    timeframes=["3m", "15m", "1h", "4h"],
    indicators=["ema", "rsi", "macd"]
)
```

### Indicator Classes

Each indicator inherits from `BaseIndicator`:

```python
class BaseIndicator(ABC):
    @abstractmethod
    def calculate(self, data: pd.DataFrame, **params) -> pd.Series:
        """Calculate indicator values"""
        pass
    
    @abstractmethod
    def generate_signal(self, values: pd.Series) -> Signal:
        """Generate trading signal"""
        pass

class EMA(BaseIndicator):
    def calculate(self, data: pd.DataFrame, period: int = 20) -> pd.Series:
        return data['close'].ewm(span=period, adjust=False).mean()
    
    def generate_signal(self, values: pd.Series) -> Signal:
        # Bullish if price > EMA
        current_price = values.index[-1]
        ema_value = values.iloc[-1]
        return Signal.BULLISH if current_price > ema_value else Signal.BEARISH
```

### Supported Indicators

**Trend:**
- EMA (Exponential Moving Average)
- SMA (Simple Moving Average)
- MACD (Moving Average Convergence Divergence)
- ADX (Average Directional Index)

**Momentum:**
- RSI (Relative Strength Index)
- Stochastic Oscillator
- CCI (Commodity Channel Index)
- Williams %R

**Volume:**
- OBV (On-Balance Volume)
- VWAP (Volume Weighted Average Price)
- Volume Profile
- Money Flow Index (MFI)

**Volatility:**
- ATR (Average True Range)
- Bollinger Bands
- Keltner Channels
- Standard Deviation

---

## 4. Trader Module

### Location: `src/trader/`

### Purpose
Execute trades and manage positions across different exchanges.

### Public API

```python
# Create trader
trader = TraderFactory.create("okx", config)

# Account operations
balance = await trader.get_balance()
positions = await trader.get_positions()
orders = await trader.get_open_orders()

# Place orders
order = await trader.place_market_order(
    symbol="BTC/USDT:USDT",
    side="buy",
    quantity=0.001,
    leverage=5
)

order = await trader.place_limit_order(
    symbol="BTC/USDT:USDT",
    side="buy",
    price=50000.0,
    quantity=0.001,
    leverage=5
)

# Advanced orders
order = await trader.place_stop_loss_order(
    symbol="BTC/USDT:USDT",
    side="sell",
    stop_price=49000.0,
    quantity=0.001
)

order = await trader.place_take_profit_order(
    symbol="BTC/USDT:USDT",
    side="sell",
    price=52000.0,
    quantity=0.001
)

# Position management
await trader.close_position("BTC/USDT:USDT", side="long")
await trader.set_leverage("BTC/USDT:USDT", leverage=5)
await trader.modify_position(
    symbol="BTC/USDT:USDT",
    stop_loss=49500.0,
    take_profit=51500.0
)

# Order management
await trader.cancel_order(order_id)
await trader.cancel_all_orders("BTC/USDT:USDT")
order_status = await trader.get_order_status(order_id)

# Risk checks
can_trade = trader.risk_manager.can_open_position(
    symbol="BTC/USDT:USDT",
    size_usd=1000,
    leverage=5,
    account=balance
)
```

### Data Models

```python
@dataclass
class Order:
    id: str
    symbol: str
    type: OrderType  # market, limit, stop_market
    side: OrderSide  # buy, sell
    price: Optional[float]
    quantity: float
    filled: float
    status: OrderStatus  # pending, open, filled, canceled
    timestamp: datetime
    leverage: int

@dataclass
class Position:
    symbol: str
    side: str  # long, short
    entry_price: float
    current_price: float
    quantity: float
    leverage: int
    unrealized_pnl: float
    unrealized_pnl_pct: float
    margin_used: float
    liquidation_price: float
    stop_loss: Optional[float]
    take_profit: Optional[float]
    entry_time: datetime

@dataclass
class Balance:
    total_equity: float
    available_balance: float
    margin_used: float
    margin_used_pct: float
    unrealized_pnl: float
    currency: str
```

---

## 5. Prompts Module

### Location: `src/prompts/`

### Purpose
Manage AI prompts and context building for trading decisions.

### Public API

```python
# Create prompt builder
builder = PromptBuilder(config)

# Build system prompt
system_prompt = builder.build_system_prompt(
    include_risk_rules=True,
    include_objectives=True
)

# Build trading context
context = builder.build_trading_context(
    market_data=market_data,
    positions=positions,
    account=balance,
    performance_history=performance,
    indicators=indicators
)

# Format market data for prompt
formatted = builder.format_market_data(
    symbol="BTC/USDT:USDT",
    ohlcv=ohlcv_data,
    indicators=indicators,
    timeframes=["3m", "4h"]
)

# Build complete prompt
full_prompt = builder.build_complete_prompt(
    system_prompt=system_prompt,
    market_context=context,
    performance_feedback=performance
)
```

### Template Structure

**System Prompt Template:**
- Core objective (maximize Sharpe ratio)
- Risk management rules
- Position sizing guidelines
- Output format specification
- Trading constraints

**Context Template:**
- Current time and cycle information
- Market data (multi-timeframe)
- Account information
- Current positions
- Performance history
- Symbol statistics

---

## 6. AI Agent Module

### Location: `src/ai/`

### Purpose
AI-powered trading decision making using agno framework with tool support.

### Public API

```python
# Create agent
agent = TradingAgent(config, market_data, trader, tracer)

# Make trading decision
decision = await agent.decide(
    context=trading_context,
    enable_tools=True
)

# Decision includes:
# - Chain of thought reasoning
# - List of trading actions
# - Confidence scores
# - Risk assessments

# Access conversation history
history = agent.get_conversation_history()

# Clear memory
agent.clear_memory()
```

### Tools for Agent

```python
# Tool 1: Get Market Data
@agent.tool
async def get_market_data(
    symbol: str,
    timeframe: str = "3m",
    limit: int = 100
) -> Dict:
    """Fetch OHLCV data for a symbol"""
    pass

# Tool 2: Calculate Indicators
@agent.tool
async def calculate_indicators(
    symbol: str,
    indicators: List[str],
    timeframe: str = "3m"
) -> Dict:
    """Calculate technical indicators"""
    pass

# Tool 3: Get Positions
@agent.tool
async def get_positions() -> List[Position]:
    """Get current open positions"""
    pass

# Tool 4: Calculate Risk
@agent.tool
async def calculate_risk(
    symbol: str,
    size_usd: float,
    leverage: int,
    stop_loss: float
) -> Dict:
    """Calculate risk metrics for a potential trade"""
    pass

# Tool 5: Execute Trade (with confirmation)
@agent.tool
async def execute_trade(
    symbol: str,
    action: str,
    size_usd: float,
    leverage: int,
    stop_loss: float,
    take_profit: float
) -> Dict:
    """Execute a trade (requires confirmation)"""
    pass

# Tool 6: Get Performance
@agent.tool
async def get_performance(lookback: int = 20) -> Dict:
    """Get historical performance metrics"""
    pass
```

### Decision Model

```python
@dataclass
class TradingDecision:
    timestamp: datetime
    cycle_number: int
    chain_of_thought: str
    actions: List[Action]
    confidence: float
    risk_assessment: RiskAssessment
    tool_calls: List[ToolCall]

@dataclass
class Action:
    symbol: str
    type: ActionType  # open_long, open_short, close, hold, wait
    size_usd: float
    leverage: int
    stop_loss: float
    take_profit: float
    confidence: float
    reasoning: str
```

---

## 7. Tracer Module

### Location: `src/tracer/`

### Purpose
Comprehensive logging and tracing of all system activities.

### Public API

```python
# Create tracer
tracer = TracerFactory.create(config)

# Log market data
await tracer.log_market_data(
    symbol="BTC/USDT:USDT",
    data=market_data,
    indicators=indicators
)

# Log AI conversation
await tracer.log_ai_conversation(
    cycle_number=1,
    prompt=prompt,
    response=response,
    tool_calls=tool_calls,
    duration_ms=1500
)

# Log decision
await tracer.log_decision(
    decision=decision,
    context=trading_context
)

# Log execution
await tracer.log_execution(
    order=order,
    result=result,
    decision=decision
)

# Log performance
await tracer.log_performance(
    cycle_number=1,
    metrics=performance_metrics
)

# Query traces
market_traces = await tracer.query_market_data(
    symbol="BTC/USDT:USDT",
    start_time=start,
    end_time=end
)

decisions = await tracer.query_decisions(
    start_time=start,
    end_time=end,
    symbol="BTC/USDT:USDT"
)

# Export for analysis
await tracer.export_to_parquet(
    output_dir="exports",
    start_date="2024-11-01",
    end_date="2024-11-04"
)
```

### Trace Models

```python
@dataclass
class MarketDataTrace:
    timestamp: datetime
    symbol: str
    timeframe: str
    ohlcv: List[OHLCV]
    indicators: Dict[str, Any]
    liquidity_metrics: LiquidityMetrics

@dataclass
class AIConversationTrace:
    timestamp: datetime
    cycle_number: int
    prompt: str
    response: str
    tool_calls: List[Dict]
    duration_ms: int
    tokens_used: int
    model: str

@dataclass
class DecisionTrace:
    timestamp: datetime
    cycle_number: int
    decision: TradingDecision
    context: TradingContext
    validation_results: List[str]

@dataclass
class ExecutionTrace:
    timestamp: datetime
    cycle_number: int
    order: Order
    result: ExecutionResult
    decision: Action
    latency_ms: int
```

---

## 8. Main Bot Orchestrator

### Location: `src/bot/orchestrator.py`

### Purpose
Coordinate all modules and run the main trading loop.

### Public API

```python
# Create bot
bot = TradingBot(config)

# Start bot
await bot.start()

# Stop bot
bot.stop()

# Run single cycle (for testing)
await bot.run_cycle()

# Get status
status = bot.get_status()
```

### Orchestration Flow

```python
class TradingBot:
    async def run_cycle(self):
        """Execute one trading cycle"""
        # 1. Fetch market data
        market_data = await self.market_data.fetch_all_symbols()
        
        # 2. Calculate indicators
        indicators = await self.indicators.calculate_all(market_data)
        
        # 3. Get current state
        balance = await self.trader.get_balance()
        positions = await self.trader.get_positions()
        
        # 4. Get performance history
        performance = await self.tracer.get_performance_history()
        
        # 5. Build context
        context = self.prompts.build_context(
            market_data, indicators, balance, positions, performance
        )
        
        # 6. Get AI decision
        decision = await self.ai_agent.decide(context)
        
        # 7. Validate decision
        validated = self.validate_decision(decision, balance)
        
        # 8. Execute trades
        results = await self.trader.execute_decisions(validated)
        
        # 9. Log everything
        await self.tracer.log_cycle(
            market_data, context, decision, results
        )
        
        # 10. Update performance metrics
        await self.update_metrics(results)
```

---

## Integration Points

### Module Dependencies

```
Config → All modules (configuration)
Market Data → Indicators, AI Agent (data)
Indicators → AI Agent (analysis)
Trader → AI Agent (execution), Tracer (logging)
Prompts → AI Agent (context)
AI Agent → Trader (decisions), Tracer (logging)
Tracer → All modules (logging)
```

### Error Handling

Each module should:
1. Define custom exceptions
2. Implement retry logic for transient failures
3. Log errors with context
4. Fail gracefully with fallbacks
5. Propagate critical errors to orchestrator

### Testing Strategy

Each module should have:
1. **Unit tests:** Test individual functions
2. **Integration tests:** Test with real APIs (testnet)
3. **Mock tests:** Test with mocked dependencies
4. **Performance tests:** Benchmark critical paths
5. **End-to-end tests:** Full workflow testing

---

## Deployment Considerations

1. **Environment Variables:** API keys, secrets
2. **Configuration Files:** YAML for each environment
3. **Logging:** Structured logging with rotation
4. **Monitoring:** Health checks, metrics
5. **Alerting:** Critical error notifications
6. **Backup:** Regular backup of traces and configs
7. **Graceful Shutdown:** Proper cleanup on exit

---

This specification provides a comprehensive blueprint for implementing each module with clear interfaces and responsibilities.

