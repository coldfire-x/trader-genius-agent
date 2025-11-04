"""Prompt builder for AI trading agent"""

from pathlib import Path
from typing import Dict, Any, Optional, List
from .formatters import MarketDataFormatter, PerformanceFormatter


class PromptBuilder:
    """Build prompts for AI trading agent"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize prompt builder
        
        Args:
            config: Prompts configuration
        """
        self.config = config or {}
        self.template_dir = Path(self.config.get("template_dir", "src/prompts/templates"))
        self.market_formatter = MarketDataFormatter()
        self.performance_formatter = PerformanceFormatter()
    
    def build_system_prompt(
        self,
        risk_config: Dict[str, Any],
        include_risk_rules: bool = True,
        scan_interval: int = 3
    ) -> str:
        """Build system prompt
        
        Args:
            risk_config: Risk configuration
            include_risk_rules: Whether to include risk rules
            scan_interval: Scan interval in minutes
            
        Returns:
            System prompt string
        """
        # Load base template
        template_path = self.template_dir / "trading_system.txt"
        
        if template_path.exists():
            with open(template_path, 'r') as f:
                template = f.read()
        else:
            # Fallback to simple prompt
            template = "You are a professional cryptocurrency trading AI."
            
        # Replace variables
        if include_risk_rules:
            risk_rules = self._build_risk_rules(risk_config)
            template = template.replace("{{RISK_RULES}}", risk_rules)
        else:
            template = template.replace("{{RISK_RULES}}", "")
        
        template = template.replace("{{MIN_RISK_REWARD}}", str(risk_config.get("min_risk_reward_ratio", 2.0)))
        template = template.replace("{{SCAN_INTERVAL}}", str(scan_interval))
        
        return template
    
    def build_trading_context(
        self,
        market_data: Dict[str, Any],
        balance: Any,
        positions: List[Any],
        performance: Optional[Any] = None,
        cycle_number: int = 1,
        runtime_minutes: int = 0
    ) -> str:
        """Build trading context prompt
        
        Args:
            market_data: Market data dictionary
            balance: Account balance
            positions: Current positions
            performance: Performance history
            cycle_number: Current cycle number
            runtime_minutes: Runtime in minutes
            
        Returns:
            Context prompt string
        """
        prompt = []
        
        # Header
        from datetime import datetime
        timestamp = datetime.now()
        
        prompt.append(f"It has been {runtime_minutes} minutes since you started trading. ")
        prompt.append(f"The current time is {timestamp.strftime('%Y-%m-%d %H:%M:%S')} ")
        prompt.append(f"and you've been invoked {cycle_number} times. ")
        prompt.append("Below, we are providing you with a variety of state data, price data, and predictive signals ")
        prompt.append("so you can discover alpha. Below that is your current account information, value, performance, positions, etc.\n\n")
        
        prompt.append("**ALL OF THE PRICE OR SIGNAL DATA BELOW IS ORDERED: OLDEST → NEWEST**\n\n")
        prompt.append("**Timeframes note:** Unless stated otherwise in a section title, intraday series are provided at ")
        prompt.append("**3‑minute intervals**. If a coin uses a different interval, it is explicitly stated in that coin's section.\n\n")
        prompt.append("---\n\n")
        
        # Market data
        prompt.append("### CURRENT MARKET STATE FOR ALL COINS\n\n")
        
        for symbol, data in market_data.items():
            formatted = self.market_formatter.format_symbol_data(symbol, data)
            prompt.append(formatted)
            prompt.append("---\n\n")
        
        # Account information
        prompt.append("### HERE IS YOUR ACCOUNT INFORMATION & PERFORMANCE\n\n")
        
        prompt.append(f"Current Total Return (percent): {balance.get_profit_loss_pct():.2f}%\n\n")
        prompt.append(f"Available Cash: {balance.available_balance:.2f}\n\n")
        prompt.append(f"**Current Account Value:** {balance.total_equity:.2f}\n\n")
        if balance.initial_balance:
            prompt.append(f"**Initial Balance:** {balance.initial_balance:.2f}\n\n")
        
        # Current positions
        if positions:
            prompt.append("Current live positions & performance:\n")
            for pos in positions:
                coin_name = pos.symbol.split('/')[0] if '/' in pos.symbol else pos.symbol
                pos_dict = {
                    'symbol': coin_name,
                    'side': pos.side,
                    'quantity': pos.quantity,
                    'entry_price': pos.entry_price,
                    'current_price': pos.current_price,
                    'liquidation_price': pos.liquidation_price,
                    'unrealized_pnl': pos.unrealized_pnl,
                    'leverage': pos.leverage,
                    'notional_usd': pos.quantity * pos.entry_price
                }
                prompt.append(f"{pos_dict}\n")
            prompt.append("\n")
        else:
            prompt.append("No open positions.\n\n")
        
        # Performance metrics
        if performance and hasattr(performance, 'total_trades') and performance.total_trades > 0:
            perf_text = self.performance_formatter.format_performance(performance)
            prompt.append(perf_text)
        
        prompt.append("---\n\n")
        prompt.append("Now analyze and output your decision (Chain of Thought + JSON)\n")
        
        return "".join(prompt)
    
    def _build_risk_rules(self, risk_config: Dict[str, Any]) -> str:
        """Build risk rules section
        
        Args:
            risk_config: Risk configuration
            
        Returns:
            Risk rules text
        """
        template_path = self.template_dir / "risk_rules.txt"
        
        if template_path.exists():
            with open(template_path, 'r') as f:
                template = f.read()
        else:
            # Fallback
            return "Follow risk management rules."
        
        # Replace variables
        replacements = {
            "{{MIN_RISK_REWARD}}": str(risk_config.get("min_risk_reward_ratio", 2.0)),
            "{{MAX_POSITIONS}}": str(risk_config.get("max_positions", 3)),
            "{{MAX_POSITION_SIZE_PCT}}": str(risk_config.get("max_position_size_pct", 1.5) * 100),
            "{{ALTCOIN_LEVERAGE}}": str(risk_config.get("altcoin_leverage", 5)),
            "{{BTC_ETH_LEVERAGE}}": str(risk_config.get("btc_eth_leverage", 5)),
            "{{MAX_MARGIN_PCT}}": str(risk_config.get("max_margin_usage_pct", 90)),
            "{{MIN_LIQUIDITY_M}}": str(risk_config.get("min_liquidity_usd", 15_000_000) / 1_000_000)
        }
        
        for key, value in replacements.items():
            template = template.replace(key, value)
        
        return template
    
    def build_complete_prompt(
        self,
        system_prompt: str,
        context: str
    ) -> tuple[str, str]:
        """Build complete prompt
        
        Args:
            system_prompt: System prompt
            context: User context
            
        Returns:
            Tuple of (system_prompt, user_prompt)
        """
        return system_prompt, context

