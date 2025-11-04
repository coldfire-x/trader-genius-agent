"""AI trading agent using agno framework"""

from typing import Dict, Any, List
from datetime import datetime

from agno.agent import Agent
from agno.models.openai.chat import OpenAIChat
from agno.models.deepseek.deepseek import DeepSeek

from .parser import ResponseParser
from ..prompts.builder import PromptBuilder
from ..trader.models import Decision
from ..config.config_schema import AIConfig, RiskConfig, BotConfig


# Optional imports for other providers
try:
    from agno.models.google.gemini import Gemini
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


class AIDecisionResponse:
    """Container for AI decision response"""
    
    def __init__(self, timestamp: datetime, user_prompt: str, cot_trace: str, decisions: List[Decision]):
        self.timestamp = timestamp
        self.user_prompt = user_prompt
        self.cot_trace = cot_trace
        self.decisions = decisions


class TradingAgent:
    """
    AI-powered trading agent using agno framework with tools
    
    This agent uses agno to manage AI providers and make trading decisions.
    It supports multiple AI providers (DeepSeek, OpenAI, Gemini, etc.) through agno's
    unified interface, and can use tools to query data and calculate metrics.
    """
    
    def __init__(
        self,
        ai_config: AIConfig,
        risk_config: RiskConfig,
        bot_config: BotConfig,
        market_data_provider=None,
        indicator_calculator=None,
        trader=None,
        tracer=None
    ):
        """
        Initialize trading agent with agno
        
        Args:
            ai_config: AI configuration (provider, model, etc.)
            risk_config: Risk management configuration
            bot_config: Bot configuration (scan interval, etc.)
            market_data_provider: Market data provider for tools (optional)
            indicator_calculator: Indicator calculator for tools (optional)
            trader: Trader instance for position/risk tools (optional)
            tracer: Tracer for performance tool (optional)
        """
        # Store configs and components
        self.ai_config = ai_config
        self.risk_config = risk_config
        self.bot_config = bot_config
        self.market_data_provider = market_data_provider
        self.indicator_calculator = indicator_calculator
        self.trader = trader
        self.tracer = tracer
        
        # Create agno model based on provider
        model = self._create_model(ai_config)
        
        # Create prompt builder
        self.prompt_builder = PromptBuilder()
        
        # Build system prompt once
        system_prompt = self.prompt_builder.build_system_prompt(
            risk_config=risk_config.model_dump(),
            scan_interval=bot_config.scan_interval_minutes
        )
        
        # Create tools if components provided
        tools = self._create_tools()
        
        # Create agno agent
        self.agent = Agent(
            name="TradingAgent",
            model=model,
            description="AI-powered cryptocurrency trading agent that analyzes market data and makes trading decisions to maximize Sharpe ratio",
            instructions=[system_prompt],
            tools=tools if tools else None,  # Add tools if available
            markdown=False,  # We'll handle formatting ourselves
            debug_mode=self.ai_config.debug_mode
        )
        
        # Parser for responses
        self.parser = ResponseParser()
    
    def _create_tools(self) -> List:
        """
        Create agno tools from our tool classes
        
        Returns:
            List of tool functions for agno
        """
        from .tools import (
            MarketDataTool,
            IndicatorTool,
            PositionTool,
            RiskCalculatorTool,
            PerformanceTool
        )
        
        tools = []
        
        # Add market data tool
        if self.market_data_provider:
            market_tool = MarketDataTool(self.market_data_provider)
            tools.append(market_tool.to_agno_tool())
        
        # Add indicator tool
        if self.market_data_provider and self.indicator_calculator:
            indicator_tool = IndicatorTool(
                self.market_data_provider,
                self.indicator_calculator
            )
            tools.append(indicator_tool.to_agno_tool())
        
        # Add position tool
        if self.trader:
            position_tool = PositionTool(self.trader)
            tools.append(position_tool.to_agno_tool())
        
        # Add risk calculator tool
        if self.trader:
            risk_tool = RiskCalculatorTool(self.trader, self.risk_config)
            tools.append(risk_tool.to_agno_tool())
        
        # Add performance tool
        if self.tracer:
            performance_tool = PerformanceTool(self.tracer)
            tools.append(performance_tool.to_agno_tool())
        
        return tools if tools else None
    
    def _create_model(self, ai_config: AIConfig):
        """
        Create agno model based on provider configuration
        
        Args:
            ai_config: AI configuration
            
        Returns:
            agno model instance
        """
        provider = ai_config.provider.lower()
        
        if provider == "deepseek":
            return DeepSeek(
                id=ai_config.model or "deepseek-chat",
                api_key=ai_config.api_key,
                temperature=ai_config.temperature,
                max_tokens=ai_config.max_tokens
            )
        elif provider == "openai":
            return OpenAIChat(
                id=ai_config.model or "gpt-4o",
                api_key=ai_config.api_key,
                temperature=ai_config.temperature,
                max_tokens=ai_config.max_tokens
            )
        elif provider == "gemini" or provider == "google":
            if not GEMINI_AVAILABLE:
                raise ValueError(f"Gemini provider requested but google-genai not installed. Install with: uv add google-genai")
            return Gemini(
                id=ai_config.model or "gemini-2.0-flash-exp",
                api_key=ai_config.api_key,
                temperature=ai_config.temperature,
                max_tokens=ai_config.max_tokens
            )
        else:
            # Fallback to OpenAI-compatible endpoint if base_url is provided
            if ai_config.base_url:
                return OpenAIChat(
                    id=ai_config.model,
                    api_key=ai_config.api_key,
                    base_url=ai_config.base_url,
                    temperature=ai_config.temperature,
                    max_tokens=ai_config.max_tokens
                )
            else:
                raise ValueError(f"Unsupported AI provider: {provider}")
    
    async def decide(self, context: Dict[str, Any]) -> AIDecisionResponse:
        """
        Make trading decision based on context
        
        Args:
            context: Trading context with market data, account info, etc.
                Expected keys:
                - market_data: Dict of symbol -> MarketData
                - account: AccountInfo
                - positions: List[Position]
                - performance_history: Dict with metrics
                - cycle_number: int
                - runtime_minutes: int
                - timestamp: datetime
                
        Returns:
            AIDecisionResponse with decisions
        """
        # Build user prompt with current context
        user_prompt = self.prompt_builder.build_trading_context(
            market_data=context.get("market_data", {}),
            balance=context.get("account"),
            positions=context.get("positions", []),
            performance=context.get("performance_history"),
            cycle_number=context.get("cycle_number", 1),
            runtime_minutes=context.get("runtime_minutes", 0)
        )
        
        # Call AI using agno
        print(f"🤖 Calling AI model {self.ai_config.model} via agno...")
        
        try:
            # Run agent with the context (use arun for async tools)
            response = await self.agent.arun(user_prompt)
            
            # Extract content from agno response
            if hasattr(response, 'content'):
                response_text = response.content
            else:
                response_text = str(response)
            
            # Parse response into decisions
            cot_trace, decisions = self.parser.parse_decision(response_text)
            
            # Log parsing results
            if decisions:
                print(f"✅ Parsed {len(decisions)} decisions from AI response")
                for d in decisions:
                    print(f"   - {d.symbol}: {d.action.value} (confidence: {d.confidence}%)")
            else:
                print("ℹ️  No actionable decisions in AI response")
            
            return AIDecisionResponse(
                timestamp=datetime.now(),
                user_prompt=user_prompt,
                cot_trace=cot_trace,
                decisions=decisions
            )
            
        except Exception as e:
            print(f"❌ Error calling AI: {e}")
            # Return empty decision on error
            return AIDecisionResponse(
                timestamp=datetime.now(),
                user_prompt=user_prompt,
                cot_trace=f"Error: {str(e)}",
                decisions=[]
            )
    
    def print_response(self, response: AIDecisionResponse):
        """
        Print formatted response for debugging
        
        Args:
            response: AI decision response
        """
        print("\n" + "="*60)
        print("AI DECISION RESPONSE")
        print("="*60)
        print(f"\n📝 Chain of Thought:")
        print("-"*60)
        print(response.cot_trace[:500] + "..." if len(response.cot_trace) > 500 else response.cot_trace)
        print("-"*60)
        
        if response.decisions:
            print(f"\n🎯 Decisions ({len(response.decisions)}):")
            for i, decision in enumerate(response.decisions, 1):
                print(f"\n{i}. {decision.symbol}")
                print(f"   Action: {decision.action.value}")
                print(f"   Confidence: {decision.confidence}%")
                print(f"   Reasoning: {decision.reasoning}")
                if decision.action.value in ["open_long", "open_short"]:
                    print(f"   Size: ${decision.position_size_usd:,.0f} @ {decision.leverage}x leverage")
                    print(f"   Stop Loss: ${decision.stop_loss:,.2f}")
                    print(f"   Take Profit: ${decision.take_profit:,.2f}")
        else:
            print("\nℹ️  No decisions")
        
        print("\n" + "="*60 + "\n")
