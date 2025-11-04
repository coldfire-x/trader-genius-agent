# Trading Agent Architecture Design

## Overview

This document describes the modular architecture for the Trader Genius AI trading system. The system is designed to be extensible, maintainable, and follows clean code principles with clear separation of concerns.

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Main Bot (Orchestrator)                  │
│                      Coordinates all modules                     │
└──────────────┬──────────────────────────────────────────────────┘
               │
    ┌──────────┴──────────┬────────────┬──────────────┬──────────┐
    │                     │            │              │          │
┌───▼────┐    ┌──────────▼───┐    ┌───▼─────┐   ┌───▼────┐  ┌──▼────┐
│ Config │    │ Market Data  │    │ AI Agent│   │ Trader │  │Tracer │
└───┬────┘    │   Module     │    │ (agno)  │   │ Module │  └───────┘
    │         └──────┬───────┘    └────┬────┘   └───┬────┘
    │                │                 │            │
    │         ┌──────▼────────┐        │            │
    │         │  Indicators   │        │            │
    │         │   Module      │        │            │
    │         └───────────────┘        │            │
    │                                  │            │
    └──────────┬───────────────────────┴────────────┘
               │
        ┌──────▼────────┐
        │   Prompts     │
        │   Module      │
        └───────────────┘
```

## Module Breakdown

### 1. Configuration Module (`src/config/`)
**Purpose:** Centralized configuration management for all system components

**Components:**
- `config_schema.py`: Configuration data models using Pydantic
- `config_loader.py`: YAML/JSON config file loaders with environment variable support
- `validator.py`: Configuration validation logic

**Key Features:**
- Environment variable override support
- Multiple configuration profiles (dev, test, prod)
- Type-safe configuration using Pydantic
- Validation of API keys, trading parameters, risk limits

**Dependencies:** pydantic, pydantic-settings, PyYAML, python-dotenv

---

### 2. Market Data Module (`src/market_data/`)
**Purpose:** Abstract market data acquisition and normalization

**Components:**
- `base.py`: Abstract base classes for market data providers
- `crypto/`:
  - `okx_provider.py`: OKX exchange data provider
  - `binance_provider.py`: Binance data provider (future)
  - `factory.py`: Factory for creating crypto providers
- `stock/`:
  - `provider.py`: Stock market data providers (future)
  - `factory.py`: Factory for stock providers (future)
- `models.py`: Unified market data models (OHLCV, OrderBook, Ticker, etc.)
- `cache.py`: Market data caching layer

**Key Features:**
- Provider-agnostic interface
- Support for multiple timeframes (1m, 3m, 5m, 15m, 1h, 4h, 1d)
- Real-time and historical data
- WebSocket streaming support (future)
- Data normalization across different exchanges
- Built-in caching to reduce API calls

**Design Pattern:** Strategy Pattern + Factory Pattern

**Dependencies:** ccxt, pandas, asyncio

---

### 3. Indicators Module (`src/indicators/`)
**Purpose:** Technical analysis indicators and signal generation

**Components:**
- `base.py`: Base indicator class
- `trend/`:
  - `ema.py`: Exponential Moving Average
  - `sma.py`: Simple Moving Average
  - `macd.py`: Moving Average Convergence Divergence
- `momentum/`:
  - `rsi.py`: Relative Strength Index
  - `stochastic.py`: Stochastic Oscillator
  - `cci.py`: Commodity Channel Index
- `volume/`:
  - `obv.py`: On-Balance Volume
  - `vwap.py`: Volume Weighted Average Price
  - `volume_profile.py`: Volume Profile
- `volatility/`:
  - `atr.py`: Average True Range
  - `bollinger.py`: Bollinger Bands
- `calculator.py`: Indicator calculation engine
- `factory.py`: Indicator factory

**Key Features:**
- Vectorized calculations using pandas/numpy
- Configurable parameters
- Batch calculation for multiple indicators
- Real-time streaming indicator updates
- Signal generation (bullish/bearish)

**Design Pattern:** Strategy Pattern + Chain of Responsibility

**Dependencies:** pandas, numpy, ta-lib (optional), ta

---

### 4. Trader Module (`src/trader/`)
**Purpose:** Abstract trading execution and position management

**Components:**
- `base.py`: Abstract trader interface
- `okx/`:
  - `trader.py`: OKX trader implementation
  - `order_manager.py`: Order lifecycle management
  - `position_manager.py`: Position tracking and management
- `binance/`:
  - `trader.py`: Binance trader (future)
- `bybit/`:
  - `trader.py`: Bybit trader (future)
- `models.py`: Trading models (Order, Position, Balance)
- `risk_manager.py`: Risk management rules
- `factory.py`: Trader factory

**Key Features:**
- Exchange-agnostic interface
- Order types: market, limit, stop-loss, take-profit
- Position management with P&L tracking
- Automatic leverage management
- Risk controls: position sizing, margin checks
- Order status tracking and reconciliation
- Support for both testnet and live trading

**Design Pattern:** Strategy Pattern + Factory Pattern

**Dependencies:** ccxt, asyncio

---

### 5. Prompts Module (`src/prompts/`)
**Purpose:** AI prompt engineering and template management

**Components:**
- `base.py`: Base prompt template class
- `system_prompts.py`: System prompt templates
- `context_builders.py`: Trading context builders
- `formatters.py`: Data formatting for prompts
- `templates/`:
  - `trading_system.txt`: Main trading system prompt
  - `risk_management.txt`: Risk management instructions
  - `performance_feedback.txt`: Performance analysis template
  - `market_analysis.txt`: Market data formatting template

**Key Features:**
- Template-based prompt generation
- Dynamic context injection
- Multi-timeframe market data formatting
- Performance history integration
- Risk constraint specification
- Modular prompt composition

**Design Pattern:** Template Method Pattern + Builder Pattern

---

### 6. AI Agent Module (`src/ai/`)
**Purpose:** AI-powered trading decision making using agno

**Components:**
- `agent.py`: Main AI agent using agno
- `tools/`:
  - `market_data_tool.py`: Tool for querying market data
  - `indicator_tool.py`: Tool for calculating indicators
  - `position_tool.py`: Tool for checking positions
  - `risk_calculator_tool.py`: Tool for risk calculations
  - `trade_executor_tool.py`: Tool for executing trades
- `models.py`: AI decision models
- `parser.py`: Response parsing and validation
- `memory.py`: Conversation and decision memory

**Key Features:**
- Tool-based architecture using agno
- Multi-provider support (OpenAI, Anthropic, DeepSeek, Qwen)
- Structured output with JSON schema
- Chain-of-thought reasoning
- Tool calling for market analysis
- Memory for learning from past decisions
- Error handling and retry logic

**Design Pattern:** Agent Pattern + Tool Pattern

**Dependencies:** agno, pydantic, asyncio

**Tools Provided to Agent:**
1. `get_market_data`: Fetch OHLCV, indicators, order flow
2. `calculate_indicators`: Compute technical indicators on demand
3. `get_positions`: Query current positions and P&L
4. `calculate_risk`: Calculate position sizing and risk
5. `execute_trade`: Place orders (with confirmation)
6. `get_performance`: Query historical performance

---

### 7. Tracer Module (`src/tracer/`)
**Purpose:** Comprehensive logging and tracing of all system activities

**Components:**
- `base.py`: Base tracer interface
- `file_tracer.py`: File system tracer implementation
- `database_tracer.py`: Database tracer (future)
- `models.py`: Trace record models
- `storage/`:
  - `json_storage.py`: JSON file storage
  - `parquet_storage.py`: Parquet file storage (for analytics)
  - `sqlite_storage.py`: SQLite storage (future)
  - `postgres_storage.py`: PostgreSQL storage (future)
- `query.py`: Query interface for historical data

**Key Features:**
- Trace everything: market data snapshots, AI conversations, decisions, executions
- Structured logging with rich metadata
- Multiple storage backends
- Query interface for analysis
- Performance metrics tracking
- Automatic rotation and archival
- Export capabilities for analytics

**Storage Schema:**
```
traces/
  ├── market_data/
  │   ├── 2024-11-04/
  │   │   ├── BTC-USDT_20241104_120000.json
  │   │   └── ETH-USDT_20241104_120000.json
  ├── ai_conversations/
  │   ├── 2024-11-04/
  │   │   ├── conversation_20241104_120000.json
  ├── decisions/
  │   ├── 2024-11-04/
  │   │   ├── decision_20241104_120000.json
  ├── executions/
  │   ├── 2024-11-04/
  │   │   ├── execution_20241104_120000.json
  └── performance/
      ├── daily_summary.json
      └── symbol_stats.json
```

**Design Pattern:** Observer Pattern + Strategy Pattern

**Dependencies:** sqlalchemy (future), pandas

---

### 8. Main Bot Orchestrator (`src/bot.py`)
**Purpose:** Main application logic and coordination

**Components:**
- `orchestrator.py`: Main trading loop
- `lifecycle.py`: Startup/shutdown management
- `scheduler.py`: Cycle scheduling
- `error_handler.py`: Global error handling

**Key Responsibilities:**
1. Initialize all modules
2. Run trading cycles on schedule
3. Coordinate market data → AI → trading flow
4. Handle errors and recovery
5. Manage graceful shutdown
6. Monitor system health

---

## Data Flow

### Trading Cycle Flow

```
1. Trigger (scheduled or manual)
   ↓
2. Market Data Module
   - Fetch OHLCV for all symbols
   - Calculate liquidity metrics
   ↓
3. Indicators Module
   - Calculate technical indicators
   - Generate signals
   ↓
4. AI Agent
   - Receive market context via tools
   - Analyze using chain-of-thought
   - Make trading decisions
   ↓
5. Trader Module
   - Validate decisions against risk rules
   - Execute orders
   - Update positions
   ↓
6. Tracer Module
   - Log market data snapshot
   - Log AI conversation
   - Log decisions and executions
   - Update performance metrics
   ↓
7. Wait for next cycle
```

---

## Design Principles

### 1. Separation of Concerns
- Each module has a single, well-defined responsibility
- No cross-cutting concerns between modules
- Clean interfaces between components

### 2. Dependency Injection
- Modules receive dependencies through constructors
- Easy to test and mock
- Flexible configuration

### 3. Interface-Based Design
- Abstract base classes define contracts
- Multiple implementations can coexist
- Easy to swap implementations

### 4. Extensibility
- Plugin architecture for new exchanges
- Easy to add new indicators
- Support for multiple AI providers

### 5. Error Handling
- Graceful degradation
- Comprehensive error logging
- Automatic retry with backoff
- Circuit breaker pattern for external APIs

### 6. Performance
- Async/await for I/O operations
- Caching for repeated data
- Batch operations where possible
- Connection pooling

### 7. Testability
- Unit tests for each module
- Integration tests for workflows
- Mock objects for external dependencies
- Test fixtures for data

---

## Technology Stack

### Core
- **Language:** Python 3.11+
- **Async Runtime:** asyncio
- **Configuration:** Pydantic + PyYAML
- **AI Agent:** agno

### Data & Analysis
- **Data Processing:** pandas, numpy
- **Technical Analysis:** ta, ta-lib (optional)
- **Time Series:** pandas

### Trading & Market Data
- **Exchange API:** ccxt
- **WebSocket:** ccxt.pro (future)

### Storage & Logging
- **Logging:** structlog
- **File Storage:** JSON, Parquet
- **Database:** SQLAlchemy (future)

### Testing
- **Framework:** pytest, pytest-asyncio
- **Mocking:** pytest-mock
- **Coverage:** pytest-cov

### Development
- **Code Quality:** ruff, black, mypy
- **Documentation:** sphinx
- **API Docs:** pydantic → JSON schema

---

## Security Considerations

1. **API Keys:** Never hardcode; use environment variables or secure vaults
2. **Rate Limiting:** Respect exchange rate limits
3. **Input Validation:** Validate all external inputs
4. **Error Messages:** Don't leak sensitive information in errors
5. **Audit Trail:** Log all trading decisions and executions

---

## Future Enhancements

1. **Multi-Exchange Arbitrage:** Trade across multiple exchanges
2. **Machine Learning:** Train custom models on historical data
3. **Real-time Streaming:** WebSocket for real-time data
4. **Web Dashboard:** Real-time monitoring UI
5. **Backtesting Engine:** Historical strategy testing
6. **Paper Trading Mode:** Risk-free testing
7. **Portfolio Management:** Multi-strategy allocation
8. **Alert System:** Notifications for important events

---

## Migration Plan

1. Create new module structure
2. Implement base classes and interfaces
3. Migrate existing code module by module
4. Maintain backward compatibility during transition
5. Write tests for each migrated module
6. Update documentation
7. Deploy and monitor

---

## Conclusion

This architecture provides a solid foundation for a production-grade trading system. It balances flexibility with structure, making it easy to extend while maintaining clean code principles. The modular design allows for independent development and testing of each component.

