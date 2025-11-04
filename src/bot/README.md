# Bot Orchestrator Module (Pending Implementation)

## Overview

This module coordinates all other modules to run the complete trading cycle.

## Status: ⏳ Not Started

**Estimated Time:** 2-3 hours

**Dependencies:** AI agent module must be completed first

## Why Not Implemented Yet

- Depends on AI agent module completion
- Needs integration testing
- Old `bot.py` can be used as reference

## What Needs to Be Implemented

### 1. Main Orchestrator (`orchestrator.py`)

```python
class TradingBot:
    """Main trading bot orchestrator"""
    
    def __init__(self, config):
        # Initialize all modules
        self.config = config
        self.market_data = MarketDataFactory.create(...)
        self.indicators = IndicatorCalculator(...)
        self.trader = TraderFactory.create(...)
        self.prompts = PromptBuilder(...)
        self.agent = TradingAgent(...)
        self.tracer = TracerFactory.create(...)
    
    async def start(self):
        """Start trading bot"""
        while self.is_running:
            await self.run_cycle()
            await asyncio.sleep(interval)
    
    async def run_cycle(self):
        """Execute one trading cycle"""
        # 1. Fetch market data
        # 2. Calculate indicators
        # 3. Get current state
        # 4. Build context
        # 5. Get AI decision
        # 6. Validate decisions
        # 7. Execute trades
        # 8. Log everything
        pass
```

### 2. Lifecycle Management (`lifecycle.py`)

```python
class LifecycleManager:
    """Manage bot startup and shutdown"""
    
    async def startup(self):
        # Connect to exchange
        # Initialize components
        # Health checks
        pass
    
    async def shutdown(self):
        # Close connections
        # Save state
        # Cleanup
        pass
```

### 3. Scheduler (`scheduler.py`)

```python
class CycleScheduler:
    """Schedule trading cycles"""
    
    def __init__(self, interval_minutes):
        self.interval = interval_minutes
    
    async def run(self, callback):
        # Run callback on schedule
        pass
```

### 4. Error Handler (`error_handler.py`)

```python
class ErrorHandler:
    """Global error handling"""
    
    def handle_exception(self, exc):
        # Log error
        # Notify if critical
        # Decide on recovery
        pass
```

## Implementation Steps

### Step 1: Port from old/bot.py

Reference the old implementation:
- Copy trading cycle logic
- Adapt to new module interfaces
- Simplify with new abstractions

### Step 2: Initialize Modules

```python
async def initialize(self):
    # Load config
    self.config = ConfigLoader.from_yaml("config.yaml")
    
    # Create providers
    self.market_data = MarketDataFactory.create(
        self.config.trading.exchange,
        self.config.market_data.model_dump()
    )
    
    # Create calculator
    self.indicators = IndicatorCalculator(
        self.config.indicators.model_dump()
    )
    
    # Create trader
    self.trader = TraderFactory.create(
        self.config.trading.exchange,
        self.config.trading.model_dump()
    )
    
    # Create prompt builder
    self.prompts = PromptBuilder(
        self.config.prompts.model_dump()
    )
    
    # Create AI agent
    self.agent = TradingAgent(
        self.config.ai,
        self.market_data,
        self.trader,
        self.tracer
    )
    
    # Create tracer
    self.tracer = TracerFactory.create(
        self.config.tracer.storage_backend,
        self.config.tracer.model_dump()
    )
```

### Step 3: Implement Trading Cycle

```python
async def run_cycle(self):
    try:
        self.cycle_count += 1
        
        # 1. Fetch market data for all symbols
        symbols = await self._get_candidate_symbols()
        market_data = {}
        
        for symbol in symbols:
            data = await self.market_data.fetch_market_data(
                symbol,
                timeframes=["3m", "4h"],
                min_liquidity_usd=self.config.risk.min_liquidity_usd
            )
            if data and data.is_liquid():
                market_data[symbol] = data
        
        # 2. Calculate indicators for each symbol
        for symbol, data in market_data.items():
            for timeframe, tf_data in data.timeframes.items():
                indicators = self.indicators.calculate_all_for_timeframe(
                    tf_data.ohlcv_as_df()
                )
                tf_data.indicators = indicators
        
        # 3. Get current state
        balance = await self.trader.get_balance()
        positions = await self.trader.get_positions()
        
        # 4. Get performance history
        performance = await self.tracer.get_performance_history(
            self.config.performance.lookback_cycles
        )
        
        # 5. Build context
        context = self.prompts.build_trading_context(
            market_data=market_data,
            balance=balance,
            positions=positions,
            performance=performance,
            cycle_number=self.cycle_count
        )
        
        # 6. Get AI decision
        decision = await self.agent.decide(context)
        
        # 7. Validate and execute
        for action in decision.actions:
            # Validate
            can_execute, reason = self.trader.risk_manager.can_open_position(
                action.symbol,
                action.size_usd,
                action.leverage,
                balance,
                positions
            )
            
            if can_execute:
                # Execute
                result = await self.trader.execute_action(action)
                
                # Log
                await self.tracer.log_execution(
                    self.cycle_count,
                    action,
                    result
                )
        
        # 8. Log cycle
        await self.tracer.log_decision(
            self.cycle_count,
            decision,
            context
        )
        
    except Exception as e:
        self.error_handler.handle_exception(e)
```

### Step 4: Update main.py

```python
# main.py
import asyncio
from src.bot import TradingBot
from src.config import ConfigLoader

async def main():
    # Load config
    config = ConfigLoader.from_yaml("config.yaml")
    
    # Create bot
    bot = TradingBot(config)
    
    # Start
    await bot.start()

if __name__ == "__main__":
    asyncio.run(main())
```

## Reference Code

Old implementation to reference:
- `old/bot.py` - Main bot logic
- `old/main.py` - Entry point

## Dependencies

This module requires:
- ✅ `src/config` - Configuration
- ✅ `src/market_data` - Market data
- ✅ `src/indicators` - Indicators
- ✅ `src/trader` - Trading
- ✅ `src/prompts` - Prompts
- ⏳ `src/ai` - AI agent (pending)
- ✅ `src/tracer` - Tracing

## Testing

Once implemented, test:
1. Configuration loading
2. Module initialization
3. Trading cycle execution
4. Error handling
5. Graceful shutdown
6. Integration with all modules

## Notes

- Start with testnet mode
- Test thoroughly before live trading
- Monitor logs carefully
- Implement gradual rollout

---

**To implement this module, see:**
- `docs/TODO.md` for detailed tasks
- `docs/MODULE_SPECIFICATIONS.md` for API specs
- `old/bot.py` for reference implementation

