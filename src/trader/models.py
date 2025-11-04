"""Trading data models"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class ActionType(str, Enum):
    """Trading action types"""
    OPEN_LONG = "open_long"
    OPEN_SHORT = "open_short"
    CLOSE_LONG = "close_long"
    CLOSE_SHORT = "close_short"
    HOLD = "hold"
    WAIT = "wait"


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
    EXPIRED = "expired"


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
    leverage: int = 1
    fees: float = 0.0
    average_fill_price: Optional[float] = None
    stop_price: Optional[float] = None
    take_profit_price: Optional[float] = None
    
    def is_complete(self) -> bool:
        """Check if order is complete"""
        return self.status in [OrderStatus.FILLED, OrderStatus.CANCELED, OrderStatus.REJECTED]
    
    def is_active(self) -> bool:
        """Check if order is active"""
        return self.status in [OrderStatus.PENDING, OrderStatus.OPEN, OrderStatus.PARTIALLY_FILLED]
    
    def fill_percentage(self) -> float:
        """Get fill percentage"""
        return (self.filled / self.quantity * 100) if self.quantity > 0 else 0.0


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
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    entry_time: datetime = field(default_factory=datetime.now)
    update_time: datetime = field(default_factory=datetime.now)
    
    def get_position_value(self) -> float:
        """Get total position value"""
        return self.quantity * self.current_price
    
    def get_notional_value(self) -> float:
        """Get notional value (position value * leverage)"""
        return self.get_position_value() * self.leverage
    
    def get_pnl_distance(self) -> float:
        """Get distance to breakeven in percentage"""
        if self.side == "long":
            return ((self.current_price - self.entry_price) / self.entry_price * 100)
        else:
            return ((self.entry_price - self.current_price) / self.entry_price * 100)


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
    initial_balance: Optional[float] = None  # Starting balance for P&L calculation
    
    @property
    def total_pnl(self) -> float:
        """Get total PnL (realized + unrealized)"""
        return self.realized_pnl + self.unrealized_pnl
    
    def get_profit_loss_pct(self) -> float:
        """Calculate profit/loss percentage based on initial balance"""
        base_balance = self.initial_balance if self.initial_balance and self.initial_balance > 0 else self.total_equity
        profit_loss = self.total_equity - base_balance
        return (profit_loss / base_balance * 100) if base_balance > 0 else 0.0
    
    def get_free_margin(self) -> float:
        """Get free margin"""
        return self.available_balance
    
    def get_margin_level(self) -> float:
        """Get margin level percentage"""
        return (self.total_equity / self.margin_used * 100) if self.margin_used > 0 else 0.0
    
    def can_open_position(self, margin_required: float) -> bool:
        """Check if can open position with required margin"""
        return self.available_balance >= margin_required


@dataclass
class Decision:
    """AI trading decision"""
    symbol: str
    action: ActionType
    position_size_usd: float = 0.0
    leverage: int = 1
    stop_loss: float = 0.0
    take_profit: float = 0.0
    confidence: float = 0.0
    risk_usd: float = 0.0
    reasoning: str = ""


@dataclass
class ExecutionResult:
    """Result of trade execution"""
    success: bool
    message: str
    order_id: Optional[str] = None
    filled_price: Optional[float] = None
    filled_quantity: Optional[float] = None
    timestamp: datetime = field(default_factory=datetime.now)

