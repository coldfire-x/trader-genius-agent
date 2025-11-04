"""Main trading bot orchestrator"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import traceback

from ..config.config_schema import Config
from ..config.config_loader import ConfigLoader
from ..market_data.factory import MarketDataFactory
from ..market_data.base import MarketDataProvider
from ..indicators.calculator import IndicatorCalculator
from ..trader.factory import TraderFactory
from ..trader.base import Trader
from ..trader.models import Balance, Position, ExecutionResult
from ..ai.agent import TradingAgent, AIDecisionResponse
from ..tracer.factory import TracerFactory
from ..tracer.base import Tracer
from ..tracer.models import (
    DecisionTrace, ExecutionTrace, MarketDataTrace,
    PerformanceTrace, AIConversationTrace
)
from .display import TerminalDisplay


class TradingBot:
    """
    Main trading bot orchestrator
    
    Coordinates all modules to run the complete trading cycle:
    1. Fetch market data
    2. Analyze with indicators
    3. Get AI decision
    4. Validate and execute trades
    5. Log everything
    """
    
    def __init__(self, config: Config):
        """
        Initialize trading bot
        
        Args:
            config: Complete bot configuration
        """
        self.config = config
        self.is_running = False
        self.cycle_count = 0
        self.start_time = datetime.now()
        self.initial_balance: Optional[float] = None  # Will be set on first run
        
        # Components (to be initialized)
        self.market_data: Optional[MarketDataProvider] = None
        self.indicator_calc: Optional[IndicatorCalculator] = None
        self.trader: Optional[Trader] = None
        self.agent: Optional[TradingAgent] = None
        self.tracer: Optional[Tracer] = None
        
        # Terminal display
        self.display = TerminalDisplay()
    
    async def initialize(self):
        """Initialize all components"""
        self.display.print_info("🚀 Initializing trading bot...")
        
        # Create market data provider
        self.display.print_info(f"Creating market data provider ({self.config.trading.exchange})...")
        self.market_data = MarketDataFactory.create(
            self.config.trading.exchange,
            {
                "api_key": self.config.trading.api_key,
                "secret_key": self.config.trading.secret_key,
                "passphrase": self.config.trading.passphrase,
                "testnet": self.config.trading.testnet
            }
        )
        
        # Create indicator calculator
        self.display.print_info("Creating indicator calculator...")
        self.indicator_calc = IndicatorCalculator()
        
        # Create trader
        self.display.print_info(f"Creating trader ({self.config.trading.exchange})...")
        self.trader = TraderFactory.create(
            self.config.trading.exchange,
            {
                "api_key": self.config.trading.api_key,
                "secret_key": self.config.trading.secret_key,
                "passphrase": self.config.trading.passphrase,
                "testnet": self.config.trading.testnet,
                "risk_config": self.config.risk.model_dump()
            }
        )
        
        # Create AI agent with tools
        self.display.print_info(f"Creating AI agent ({self.config.ai.provider}/{self.config.ai.model})...")
        self.agent = TradingAgent(
            ai_config=self.config.ai,
            risk_config=self.config.risk,
            bot_config=self.config.bot,
            market_data_provider=self.market_data,
            indicator_calculator=self.indicator_calc,
            trader=self.trader,
            tracer=self.tracer
        )
        
        # Create tracer
        self.display.print_info("Creating tracer...")
        bot_name = "trader-bot"  # Default name since BotConfig doesn't have name field
        self.tracer = TracerFactory.create(
            "file",  # For now, always use file storage
            {
                "base_dir": f"traces/{bot_name}",
                "bot_name": bot_name
            }
        )
        
        self.display.print_success("Bot initialized successfully!")
    
    async def start(self):
        """Start the trading bot"""
        await self.initialize()
        
        bot_name = getattr(self.config.bot, 'name', 'Trading Bot')
        
        from rich.panel import Panel
        from rich.text import Text
        
        info_text = Text()
        info_text.append(f"🤖 {bot_name} Starting\n\n", style="bold white")
        info_text.append(f"Exchange: {self.config.trading.exchange}\n")
        info_text.append(f"Testnet: {'Yes' if self.config.trading.testnet else 'No'}\n")
        info_text.append(f"AI: {self.config.ai.provider} / {self.config.ai.model}\n")
        info_text.append(f"Interval: {self.config.bot.scan_interval_minutes} minutes\n")
        
        panel = Panel(info_text, border_style="bold blue", padding=(1, 2))
        self.display.console.print("\n")
        self.display.console.print(panel)
        
        self.is_running = True
        
        try:
            while self.is_running:
                try:
                    await self.run_cycle()
                except KeyboardInterrupt:
                    self.display.print_warning("\nKeyboard interrupt received")
                    break
                except Exception as e:
                    self.display.print_error(f"Error in trading cycle: {e}")
                    self.display.console.print(traceback.format_exc())
                    # Continue running despite errors
                
                # Wait for next cycle (in smaller chunks to allow graceful shutdown)
                if self.is_running:
                    wait_seconds = self.config.bot.scan_interval_minutes * 60
                    self.display.print_info(f"\n⏰ Waiting {self.config.bot.scan_interval_minutes} minutes for next cycle... (Ctrl+C to stop)")
                    
                    # Sleep in 1-second intervals to allow graceful shutdown
                    for _ in range(wait_seconds):
                        if not self.is_running:
                            break
                        await asyncio.sleep(1)
        
        finally:
            await self.shutdown()
    
    async def run_cycle(self):
        """Execute one trading cycle"""
        self.cycle_count += 1
        cycle_start_time = datetime.now()
        runtime_minutes = int((cycle_start_time - self.start_time).total_seconds() / 60)
        
        # Print cycle header
        self.display.print_cycle_header(self.cycle_count, runtime_minutes)
        
        # Step 1: Get candidate symbols
        self.display.print_step(1, "Getting candidate symbols")
        symbols = await self._get_candidate_symbols()
        self.display.print_info(f"Found {len(symbols)} symbols to analyze: {', '.join(symbols)}")
        
        # Step 2: Fetch market data for all symbols
        self.display.print_step(2, "Fetching market data")
        market_data_dict = {}
        
        for symbol in symbols:
            try:
                data = await self.market_data.fetch_market_data(
                    symbol=symbol,
                    timeframes=self.config.market_data.default_timeframes
                )
                
                # Check liquidity
                if data.open_interest_value < self.config.risk.min_liquidity_usd:
                    self.display.print_warning(f"Skipping {symbol}: Low liquidity (OI: ${data.open_interest_value:,.0f})")
                    continue
                
                market_data_dict[symbol] = data
                # Get price from first available timeframe
                first_tf = list(data.timeframes.keys())[0] if data.timeframes else None
                price = data.timeframes[first_tf].ohlcv[-1].close if first_tf and data.timeframes[first_tf].ohlcv else 0
                self.display.print_success(f"{symbol}: Price ${price:.2f}, OI ${data.open_interest_value:,.0f}")
                
            except Exception as e:
                self.display.print_error(f"Failed to fetch {symbol}: {e}")
        
        if not market_data_dict:
            self.display.print_warning("No valid market data, skipping cycle")
            return
        
        # Step 3: Calculate indicators
        self.display.print_step(3, "Calculating indicators")
        for symbol, data in market_data_dict.items():
            for timeframe, tf_data in data.timeframes.items():
                # Convert OHLCV to DataFrame
                import pandas as pd
                if not tf_data.ohlcv:
                    continue
                    
                df = pd.DataFrame([
                    {
                        'timestamp': candle.timestamp,
                        'open': candle.open,
                        'high': candle.high,
                        'low': candle.low,
                        'close': candle.close,
                        'volume': candle.volume
                    }
                    for candle in tf_data.ohlcv
                ])
                
                # Calculate all indicators
                indicators = self.indicator_calc.calculate_batch(
                    df,
                    self.config.indicators.indicators
                )
                # Store back in timeframe data
                tf_data.indicators = indicators
        
        self.display.print_success(f"Indicators calculated for {len(market_data_dict)} symbols")
        
        # Step 4: Get current state
        self.display.print_step(4, "Getting account state")
        
        # Set initial balance on first cycle
        if self.initial_balance is None:
            if self.config.bot.initial_balance > 0:
                self.initial_balance = self.config.bot.initial_balance
                self.display.print_info(f"Using configured initial balance: ${self.initial_balance:,.2f}")
            else:
                # Fetch current balance to use as initial
                temp_balance = await self.trader.get_balance()
                self.initial_balance = temp_balance.total_equity
                self.display.print_info(f"Using current balance as initial: ${self.initial_balance:,.2f}")
        
        balance = await self.trader.get_balance(initial_balance=self.initial_balance)
        positions = await self.trader.get_positions()
        
        # Display account balance table
        print()  # Add spacing
        self.display.print_account_balance(balance, self.initial_balance)
        
        # Display positions table
        print()  # Add spacing
        self.display.print_positions(positions)
        
        # Step 5: Get performance history
        self.display.print_step(5, "Loading performance history")
        # TODO: Implement tracer.get_performance_history()
        performance_history = {
            "total_trades": 0,
            "win_rate": 0.0,
            "sharpe_ratio": 0.0
        }
        
        # Display performance table
        print()  # Add spacing
        self.display.print_performance(performance_history)
        
        # Step 6: Build context for AI
        self.display.print_step(6, "Building AI context")
        context = {
            "market_data": market_data_dict,
            "account": balance,
            "positions": positions,
            "performance_history": performance_history,
            "cycle_number": self.cycle_count,
            "runtime_minutes": runtime_minutes,
            "timestamp": cycle_start_time
        }
        self.display.print_success("Context built successfully")
        
        # Step 7: Get AI decision
        self.display.print_step(7, "Getting AI decision")
        ai_response = await self.agent.decide(context)
        
        # Display chain of thought
        print()  # Add spacing
        self.display.print_cot(ai_response.cot_trace)
        
        # Log AI conversation
        await self.tracer.log_ai_conversation(
            cycle_number=self.cycle_count,
            prompt=ai_response.user_prompt[:1000] if ai_response.user_prompt else "",
            response=ai_response.cot_trace[:1000] if ai_response.cot_trace else "",
            tool_calls=[],  # Tools calls will be tracked by agno
            duration_ms=0,  # TODO: Track duration
            tokens_used=0,  # TODO: Track tokens
            model=self.config.ai.model
        )
        
        # Step 8: Validate and execute decisions
        self.display.print_step(8, "Executing decisions")
        
        # Display decisions table
        print()  # Add spacing
        self.display.print_decisions(ai_response.decisions)
        
        execution_results = []
        
        for decision in ai_response.decisions:
            
            # Log decision
            await self.tracer.log_decision(
                cycle_number=self.cycle_count,
                decisions=[{
                    "symbol": decision.symbol,
                    "action": decision.action.value,
                    "confidence": decision.confidence,
                    "reasoning": decision.reasoning
                }],
                chain_of_thought=ai_response.cot_trace[:500] if ai_response.cot_trace else "",
                context={},
                validation_results=[]
            )
            
            # Execute if action requires it
            if decision.action.value in ["open_long", "open_short", "close_long", "close_short"]:
                try:
                    result = await self.trader.execute_decision(decision, balance, positions)
                    
                    # Log execution
                    await self.tracer.log_execution(
                        cycle_number=self.cycle_count,
                        order={"symbol": decision.symbol, "action": decision.action.value},
                        result={"success": result.success, "message": result.message},
                        decision={"symbol": decision.symbol, "action": decision.action.value},
                        latency_ms=0
                    )
                    
                    execution_results.append(result)
                    
                except Exception as e:
                    self.display.print_error(f"Execution failed: {e}")
                    await self.tracer.log_execution(
                        cycle_number=self.cycle_count,
                        order={"symbol": decision.symbol, "action": decision.action.value},
                        result={"success": False, "message": str(e)},
                        decision={"symbol": decision.symbol, "action": decision.action.value},
                        latency_ms=0
                    )
        
        # Display execution results
        if execution_results:
            print()  # Add spacing
            self.display.print_execution_results(execution_results)
        
        # Step 9: Log performance
        self.display.print_step(9, "Logging performance")
        await self.tracer.log_performance(
            cycle_number=self.cycle_count,
            metrics={
                "initial_balance": self.initial_balance,
                "total_equity": balance.total_equity,
                "available_balance": balance.available_balance,
                "total_pnl": balance.total_pnl,
                "unrealized_pnl": balance.unrealized_pnl,
                "realized_pnl": balance.realized_pnl,
                "profit_loss_pct": balance.get_profit_loss_pct(),
                "open_positions": len(positions)
            }
        )
        
        cycle_duration = (datetime.now() - cycle_start_time).total_seconds()
        print()  # Add spacing
        self.display.print_success(f"Cycle #{self.cycle_count} completed in {cycle_duration:.1f}s")
        self.display.print_separator()
    
    async def _get_candidate_symbols(self) -> List[str]:
        """Get list of candidate symbols to trade"""
        # If static list provided, use it
        if hasattr(self.config.symbols, 'default_symbols') and self.config.symbols.default_symbols:
            return self.config.symbols.default_symbols
        
        # Otherwise, get top symbols by open interest
        try:
            top_symbols = await self.market_data.get_top_symbols_by_oi(
                limit=self.config.symbols.max_symbols
            )
            return [s.symbol for s in top_symbols]
        except Exception as e:
            self.display.print_warning(f"Failed to get top symbols: {e}")
            # Fallback to default symbols
            return ["BTC/USDT:USDT", "ETH/USDT:USDT"]
    
    async def shutdown(self):
        """Shutdown bot gracefully"""
        self.display.print_info("\n🛑 Shutting down bot...")
        self.is_running = False
        
        if self.market_data:
            await self.market_data.close()
        
        if self.trader:
            # Cleanup old orders from database
            if hasattr(self.trader, 'order_db'):
                try:
                    deleted = self.trader.order_db.cleanup_old_orders(days=30)
                    if deleted > 0:
                        self.display.print_success(f"Cleaned up {deleted} old order(s) from database")
                except Exception as e:
                    self.display.print_warning(f"Failed to cleanup old orders: {e}")
            
            await self.trader.close()
        
        self.display.print_success("Bot shutdown complete")

