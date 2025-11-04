"""Risk management for trading decisions"""

from typing import List, Tuple, Optional
from .models import Order, Position, Balance, OrderType


class RiskManager:
    """Validate trades against risk rules"""
    
    def __init__(self, risk_config: dict):
        """Initialize with risk configuration
        
        Args:
            risk_config: Risk configuration dictionary
        """
        self.max_positions = risk_config.get("max_positions", 3)
        self.max_leverage = risk_config.get("max_leverage", 5)
        self.btc_eth_leverage = risk_config.get("btc_eth_leverage", 5)
        self.altcoin_leverage = risk_config.get("altcoin_leverage", 5)
        self.max_position_size_pct = risk_config.get("max_position_size_pct", 1.5)
        self.min_risk_reward_ratio = risk_config.get("min_risk_reward_ratio", 2.0)
        self.max_margin_usage_pct = risk_config.get("max_margin_usage_pct", 90.0)
        self.stop_loss_required = risk_config.get("stop_loss_required", True)
        self.take_profit_required = risk_config.get("take_profit_required", True)
    
    def can_open_position(
        self,
        symbol: str,
        size_usd: float,
        leverage: int,
        balance: Balance,
        positions: List[Position],
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None,
        current_price: Optional[float] = None
    ) -> Tuple[bool, Optional[str]]:
        """Check if position can be opened
        
        Args:
            symbol: Trading symbol
            size_usd: Position size in USD
            leverage: Leverage multiplier
            balance: Current balance
            positions: Current positions
            stop_loss: Stop loss price
            take_profit: Take profit price
            current_price: Current market price
            
        Returns:
            Tuple of (can_open, reason_if_not)
        """
        # Check max positions
        if len(positions) >= self.max_positions:
            return False, f"Maximum positions ({self.max_positions}) reached"
        
        # Check leverage
        max_lev = self._get_max_leverage(symbol)
        if leverage > max_lev:
            return False, f"Leverage {leverage}x exceeds maximum {max_lev}x for {symbol}"
        
        # Check position size
        max_size = self._get_max_position_size(symbol, balance.total_equity)
        if size_usd > max_size:
            return False, f"Position size ${size_usd:.2f} exceeds maximum ${max_size:.2f}"
        
        # Check margin usage
        margin_required = size_usd / leverage
        new_margin_used = balance.margin_used + margin_required
        new_margin_pct = (new_margin_used / balance.total_equity * 100) if balance.total_equity > 0 else 0
        
        if new_margin_pct > self.max_margin_usage_pct:
            return False, f"Margin usage {new_margin_pct:.1f}% would exceed maximum {self.max_margin_usage_pct}%"
        
        # Check stop loss required
        if self.stop_loss_required and not stop_loss:
            return False, "Stop loss is required"
        
        # Check take profit required
        if self.take_profit_required and not take_profit:
            return False, "Take profit is required"
        
        # Check risk/reward ratio
        if stop_loss and take_profit and current_price:
            risk_reward = self._calculate_risk_reward_ratio(
                current_price, stop_loss, take_profit
            )
            if risk_reward < self.min_risk_reward_ratio:
                return False, f"Risk/reward ratio {risk_reward:.2f} below minimum {self.min_risk_reward_ratio}"
        
        return True, None
    
    def validate_order(
        self,
        order: Order,
        balance: Balance,
        positions: List[Position]
    ) -> Tuple[bool, Optional[str]]:
        """Validate order against risk rules
        
        Args:
            order: Order to validate
            balance: Current balance
            positions: Current positions
            
        Returns:
            Tuple of (is_valid, reason_if_not)
        """
        # For opening orders
        if order.type in [OrderType.MARKET, OrderType.LIMIT]:
            position_value = order.quantity * (order.price or 0)
            return self.can_open_position(
                order.symbol,
                position_value,
                order.leverage,
                balance,
                positions
            )
        
        # For closing orders - always allowed
        return True, None
    
    def calculate_position_size(
        self,
        risk_pct: float,
        stop_loss_pct: float,
        balance: Balance,
        leverage: int = 1
    ) -> float:
        """Calculate position size based on risk percentage
        
        Args:
            risk_pct: Risk percentage (e.g., 1.0 for 1%)
            stop_loss_pct: Stop loss distance in percentage
            balance: Current balance
            leverage: Leverage multiplier
            
        Returns:
            Position size in USD
        """
        if stop_loss_pct <= 0:
            return 0.0
        
        # Risk amount in USD
        risk_amount = balance.total_equity * (risk_pct / 100)
        
        # Position size = risk_amount / stop_loss_pct * leverage
        position_size = (risk_amount / (stop_loss_pct / 100)) * leverage
        
        # Cap at maximum position size
        max_size = balance.total_equity * (self.max_position_size_pct / 100) * leverage
        
        return min(position_size, max_size)
    
    def calculate_leverage(
        self,
        symbol: str,
        target_size_usd: float,
        balance: Balance
    ) -> int:
        """Calculate appropriate leverage for target position size
        
        Args:
            symbol: Trading symbol
            target_size_usd: Target position size in USD
            balance: Current balance
            
        Returns:
            Recommended leverage
        """
        max_lev = self._get_max_leverage(symbol)
        
        # Calculate minimum leverage needed
        available_margin = balance.available_balance
        if available_margin <= 0:
            return 1
        
        required_leverage = max(1, int(target_size_usd / available_margin))
        
        # Cap at maximum
        return min(required_leverage, max_lev)
    
    def _get_max_leverage(self, symbol: str) -> int:
        """Get maximum leverage for symbol
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Maximum leverage
        """
        symbol_lower = symbol.lower()
        
        # BTC/ETH get higher leverage
        if 'btc' in symbol_lower or 'eth' in symbol_lower:
            return self.btc_eth_leverage
        else:
            return self.altcoin_leverage
    
    def _get_max_position_size(self, symbol: str, equity: float) -> float:
        """Get maximum position size for symbol
        
        Args:
            symbol: Trading symbol
            equity: Account equity
            
        Returns:
            Maximum position size in USD
        """
        symbol_lower = symbol.lower()
        
        # BTC/ETH can use up to 100% of equity
        if 'btc' in symbol_lower or 'eth' in symbol_lower:
            return equity * self.btc_eth_leverage
        else:
            # Altcoins limited by max_position_size_pct
            return equity * (self.max_position_size_pct / 100) * self.altcoin_leverage
    
    def _calculate_risk_reward_ratio(
        self,
        entry_price: float,
        stop_loss: float,
        take_profit: float
    ) -> float:
        """Calculate risk/reward ratio
        
        Args:
            entry_price: Entry price
            stop_loss: Stop loss price
            take_profit: Take profit price
            
        Returns:
            Risk/reward ratio
        """
        risk = abs(entry_price - stop_loss)
        reward = abs(take_profit - entry_price)
        
        if risk <= 0:
            return 0.0
        
        return reward / risk
    
    def get_risk_summary(
        self,
        balance: Balance,
        positions: List[Position]
    ) -> dict:
        """Get risk summary for current state
        
        Args:
            balance: Current balance
            positions: Current positions
            
        Returns:
            Risk summary dictionary
        """
        total_risk = sum(abs(p.unrealized_pnl) for p in positions if p.unrealized_pnl < 0)
        total_exposure = sum(p.get_notional_value() for p in positions)
        
        return {
            "position_count": len(positions),
            "max_positions": self.max_positions,
            "margin_used_pct": balance.margin_used_pct,
            "max_margin_pct": self.max_margin_usage_pct,
            "total_risk_usd": total_risk,
            "total_exposure_usd": total_exposure,
            "available_margin": balance.available_balance,
            "can_open_more": len(positions) < self.max_positions
        }

