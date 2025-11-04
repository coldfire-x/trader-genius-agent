"""Risk calculation tool for AI agent"""

from typing import Dict, Any
from .base import AgentTool


class RiskCalculatorTool(AgentTool):
    """Tool for calculating risk metrics"""
    
    def __init__(self, trader, risk_config):
        super().__init__(
            name="calculate_risk",
            description="""Calculate risk metrics for a potential trade.
            
            Parameters:
            - symbol: Trading symbol
            - size_usd: Position size in USD
            - leverage: Leverage to use (1-10x)
            - entry_price: Expected entry price
            - stop_loss: Stop loss price
            - take_profit: Take profit price (optional)
            
            Returns:
            - Risk amount in USD
            - Reward amount in USD
            - Risk/reward ratio
            - Margin required
            - Whether trade passes risk checks
            - Maximum recommended position size
            """
        )
        self.trader = trader
        self.risk_config = risk_config
    
    async def execute(
        self,
        symbol: str,
        size_usd: float,
        leverage: int,
        entry_price: float,
        stop_loss: float,
        take_profit: float = None
    ) -> Dict[str, Any]:
        """
        Calculate risk metrics for a trade
        
        Args:
            symbol: Trading symbol
            size_usd: Position size in USD
            leverage: Leverage multiplier
            entry_price: Entry price
            stop_loss: Stop loss price
            take_profit: Take profit price (optional)
            
        Returns:
            Risk metrics dictionary
        """
        try:
            # Get current account state
            balance = await self.trader.get_balance()
            positions = await self.trader.get_positions()
            
            # Determine side from prices
            side = "long" if stop_loss < entry_price else "short"
            
            # Calculate risk
            if side == "long":
                risk_per_unit = entry_price - stop_loss
                reward_per_unit = (take_profit - entry_price) if take_profit else 0
            else:
                risk_per_unit = stop_loss - entry_price
                reward_per_unit = (entry_price - take_profit) if take_profit else 0
            
            # Calculate quantities
            quantity = size_usd / entry_price
            risk_usd = risk_per_unit * quantity
            reward_usd = reward_per_unit * quantity if take_profit else 0
            
            # Risk/reward ratio
            risk_reward_ratio = reward_usd / risk_usd if risk_usd > 0 else 0
            
            # Margin required
            margin_required = size_usd / leverage
            
            # Check against risk rules (simplified, no risk_manager needed)
            # Check 1: Max positions
            if len(positions) >= self.risk_config.max_positions:
                can_trade = False
                reason = f"Max positions reached ({len(positions)}/{self.risk_config.max_positions})"
            # Check 2: Risk/reward ratio
            elif risk_reward_ratio < self.risk_config.min_risk_reward_ratio:
                can_trade = False
                reason = f"Risk/reward ratio too low ({risk_reward_ratio:.2f} < {self.risk_config.min_risk_reward_ratio})"
            # Check 3: Margin availability
            elif margin_required > balance.available_balance:
                can_trade = False
                reason = f"Insufficient margin (need ${margin_required:.2f}, have ${balance.available_balance:.2f})"
            else:
                can_trade = True
                reason = "All risk checks passed"
            
            # Calculate maximum recommended size
            max_position_size_pct = self.risk_config.max_position_size_pct
            if "BTC" in symbol or "ETH" in symbol:
                max_size_usd = balance.total_equity  # Can use full equity for BTC/ETH
            else:
                max_size_usd = balance.total_equity * (max_position_size_pct / 100)
            
            # Check margin availability
            available_margin = balance.available_balance
            margin_ok = margin_required <= available_margin
            
            return {
                "symbol": symbol,
                "side": side,
                "size_usd": size_usd,
                "leverage": leverage,
                "entry_price": entry_price,
                "stop_loss": stop_loss,
                "take_profit": take_profit,
                "quantity": quantity,
                "risk_usd": risk_usd,
                "risk_pct": (risk_usd / balance.total_equity * 100) if balance.total_equity > 0 else 0,
                "reward_usd": reward_usd,
                "reward_pct": (reward_usd / balance.total_equity * 100) if balance.total_equity > 0 else 0,
                "risk_reward_ratio": risk_reward_ratio,
                "margin_required": margin_required,
                "margin_available": available_margin,
                "margin_ok": margin_ok,
                "max_recommended_size_usd": max_size_usd,
                "passes_risk_checks": can_trade,
                "risk_check_reason": reason,
                "recommendation": (
                    "approved" if can_trade and margin_ok and risk_reward_ratio >= self.risk_config.min_risk_reward_ratio
                    else "rejected"
                )
            }
            
        except Exception as e:
            return {"error": f"Failed to calculate risk: {str(e)}"}

