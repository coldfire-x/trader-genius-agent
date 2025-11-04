# AI Agent Module (Pending Implementation)

## Overview

This module will implement the AI trading agent using the `agno` framework with tool support.

## Status: ⏳ Not Started

**Estimated Time:** 3-4 hours

## Why Not Implemented Yet

- Requires `agno` framework installation and testing
- Needs integration testing with other modules
- Old `ai_client.py` and `ai_engine.py` can be used as reference

## What Needs to Be Implemented

### 1. Main Agent (`agent.py`)

```python
class TradingAgent:
    """AI-powered trading agent using agno"""
    
    def __init__(self, config, market_data, trader, tracer):
        # Initialize agno agent
        # Register tools
        # Set up memory
        pass
    
    async def decide(self, context):
        """Make trading decision"""
        # Use agno to call AI with tools
        # Parse response
        # Return decision
        pass
```

### 2. Tools (`tools/`)

Each tool provides specific functionality to the AI agent:

- **market_data_tool.py** - Query market data
- **indicator_tool.py** - Calculate indicators
- **position_tool.py** - Check current positions
- **risk_calculator_tool.py** - Calculate position sizing
- **trade_executor_tool.py** - Execute trades
- **performance_tool.py** - Get performance metrics

### 3. Response Parser (`parser.py`)

Parse AI responses into structured decisions:

```python
class ResponseParser:
    def parse_decision(self, response: str) -> List[Decision]:
        # Extract JSON from response
        # Parse into Decision objects
        # Validate
        pass
```

### 4. Memory (`memory.py`)

Manage conversation history for learning:

```python
class ConversationMemory:
    def add_message(self, role, content):
        pass
    
    def get_history(self, limit=10):
        pass
```

## Implementation Steps

### Step 1: Install agno

```bash
pip install agno
```

### Step 2: Study agno Documentation

- Read: https://docs.agno.dev
- Understand tool registration
- Learn agent patterns

### Step 3: Implement Tools

Start with the simplest tools first:

1. `market_data_tool.py` - Just wrap existing market data module
2. `indicator_tool.py` - Wrap indicator calculator
3. `position_tool.py` - Wrap trader.get_positions()
4. `performance_tool.py` - Wrap tracer performance query
5. `risk_calculator_tool.py` - Use risk manager
6. `trade_executor_tool.py` - Wrap trader execution (with confirmation)

### Step 4: Create Agent

Wire everything together in `agent.py`:

```python
from agno import Agent
from .tools import all_tools

agent = Agent(
    name="TradingAgent",
    tools=all_tools,
    system_prompt=prompt_builder.build_system_prompt()
)
```

### Step 5: Test

Create test script to verify:
- Tools work correctly
- Agent can call tools
- Decisions are parsed
- Integration with other modules

## Reference Code

Old implementation to reference:
- `old/ai_client.py` - API calls
- `old/ai_engine.py` - Decision logic and prompts

## Dependencies on Other Modules

This module depends on:
- ✅ `src/config` - Configuration
- ✅ `src/market_data` - Market data access
- ✅ `src/indicators` - Indicator calculations
- ✅ `src/trader` - Trade execution
- ✅ `src/prompts` - Prompt templates
- ✅ `src/tracer` - Performance tracking

All dependencies are complete and ready!

## Example Usage (Once Implemented)

```python
from src.ai import TradingAgent
from src.prompts import PromptBuilder

# Create agent
agent = TradingAgent(
    config=config.ai,
    market_data=market_data_provider,
    trader=trader,
    tracer=tracer
)

# Make decision
context = build_trading_context()
decision = await agent.decide(context, enable_tools=True)

# Execute
for action in decision.actions:
    result = await trader.execute(action)
```

## Notes

- The prompt module is already complete with working prompts
- All tools can leverage existing modules
- Focus on clean integration with agno
- Test thoroughly before live trading

---

**To implement this module, see:**
- `docs/TODO.md` for detailed tasks
- `docs/MODULE_SPECIFICATIONS.md` for API specs
- `old/ai_engine.py` for reference implementation

