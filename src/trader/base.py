"""Base trader class for exchange abstraction"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from datetime import datetime
from .models import Order, Position, Balance, OrderType, OrderSide, ExecutionResult


class Trader(ABC):
    """Abstract base class for trading execution on exchanges"""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize trader with configuration
        
        Args:
            config: Trader-specific configuration
        """
        self.config = config
        self.exchange_name = config.get("exchange", "unknown")
        self.testnet = config.get("testnet", False)
        self.is_connected = False
    
    @abstractmethod
    async def connect(self) -> None:
        """Connect to exchange and initialize"""
        pass
    
    @abstractmethod
    async def close(self) -> None:
        """Close connection and cleanup resources"""
        pass
    
    @abstractmethod
    async def get_balance(self, initial_balance: Optional[float] = None) -> Balance:
        """Get account balance
        
        Args:
            initial_balance: Optional initial balance for P&L calculation
        
        Returns:
            Balance information
        """
        pass
    
    @abstractmethod
    async def get_positions(self) -> List[Position]:
        """Get all open positions
        
        Returns:
            List of open positions
        """
        pass
    
    @abstractmethod
    async def get_open_orders(
        self,
        symbol: Optional[str] = None
    ) -> List[Order]:
        """Get open orders
        
        Args:
            symbol: Optional symbol to filter by
            
        Returns:
            List of open orders
        """
        pass
    
    @abstractmethod
    async def get_order_status(self, order_id: str) -> Order:
        """Get order status
        
        Args:
            order_id: Order ID
            
        Returns:
            Order information
        """
        pass
    
    @abstractmethod
    async def place_market_order(
        self,
        symbol: str,
        side: OrderSide,
        quantity: float,
        leverage: int = 1,
        **params
    ) -> Order:
        """Place market order
        
        Args:
            symbol: Trading symbol
            side: Order side (BUY/SELL)
            quantity: Order quantity
            leverage: Leverage multiplier
            **params: Additional parameters
            
        Returns:
            Placed order
        """
        pass
    
    @abstractmethod
    async def place_limit_order(
        self,
        symbol: str,
        side: OrderSide,
        price: float,
        quantity: float,
        leverage: int = 1,
        **params
    ) -> Order:
        """Place limit order
        
        Args:
            symbol: Trading symbol
            side: Order side
            price: Limit price
            quantity: Order quantity
            leverage: Leverage multiplier
            **params: Additional parameters
            
        Returns:
            Placed order
        """
        pass
    
    @abstractmethod
    async def place_stop_loss_order(
        self,
        symbol: str,
        side: OrderSide,
        stop_price: float,
        quantity: float,
        **params
    ) -> Order:
        """Place stop loss order
        
        Args:
            symbol: Trading symbol
            side: Order side
            stop_price: Stop price
            quantity: Order quantity
            **params: Additional parameters
            
        Returns:
            Placed order
        """
        pass
    
    @abstractmethod
    async def place_take_profit_order(
        self,
        symbol: str,
        side: OrderSide,
        price: float,
        quantity: float,
        **params
    ) -> Order:
        """Place take profit order
        
        Args:
            symbol: Trading symbol
            side: Order side
            price: Take profit price
            quantity: Order quantity
            **params: Additional parameters
            
        Returns:
            Placed order
        """
        pass
    
    @abstractmethod
    async def cancel_order(self, order_id: str, symbol: str) -> bool:
        """Cancel order
        
        Args:
            order_id: Order ID
            symbol: Trading symbol
            
        Returns:
            True if successful
        """
        pass
    
    @abstractmethod
    async def cancel_all_orders(
        self,
        symbol: Optional[str] = None
    ) -> int:
        """Cancel all orders
        
        Args:
            symbol: Optional symbol to filter by
            
        Returns:
            Number of orders canceled
        """
        pass
    
    @abstractmethod
    async def close_position(
        self,
        symbol: str,
        side: str
    ) -> Order:
        """Close position
        
        Args:
            symbol: Trading symbol
            side: Position side ("long" or "short")
            
        Returns:
            Closing order
        """
        pass
    
    @abstractmethod
    async def set_leverage(
        self,
        symbol: str,
        leverage: int
    ) -> None:
        """Set leverage for symbol
        
        Args:
            symbol: Trading symbol
            leverage: Leverage multiplier
        """
        pass
    
    async def modify_position(
        self,
        symbol: str,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None
    ) -> bool:
        """Modify position stop loss and take profit
        
        Args:
            symbol: Trading symbol
            stop_loss: New stop loss price
            take_profit: New take profit price
            
        Returns:
            True if successful
        """
        # Default implementation: cancel old orders and place new ones
        await self.cancel_all_orders(symbol)
        
        positions = await self.get_positions()
        position = next((p for p in positions if p.symbol == symbol), None)
        
        if not position:
            return False
        
        # Place new stop loss
        if stop_loss:
            side = OrderSide.SELL if position.side == "long" else OrderSide.BUY
            await self.place_stop_loss_order(
                symbol, side, stop_loss, position.quantity
            )
        
        # Place new take profit
        if take_profit:
            side = OrderSide.SELL if position.side == "long" else OrderSide.BUY
            await self.place_take_profit_order(
                symbol, side, take_profit, position.quantity
            )
        
        return True
    
    async def execute_decision(
        self,
        decision,  # Decision object
        balance,   # Balance object
        positions: List  # List of Position objects
    ):
        """Execute a trading decision
        
        Args:
            decision: Decision object with symbol, action, etc.
            balance: Current account balance
            positions: Current open positions
            
        Returns:
            ExecutionResult object
        """
        from .models import ExecutionResult, ActionType
        
        try:
            # Handle different actions
            if decision.action == ActionType.HOLD or decision.action == ActionType.WAIT:
                return ExecutionResult(
                    success=False,
                    message=f"Action is {decision.action.value}, no execution needed"
                )
            
            # Close long position
            elif decision.action == ActionType.CLOSE_LONG:
                order = await self.close_position(decision.symbol, "long")
                return ExecutionResult(
                    success=True,
                    message=f"Closed long position: {order.id}",
                    order_id=order.id
                )
            
            # Close short position
            elif decision.action == ActionType.CLOSE_SHORT:
                order = await self.close_position(decision.symbol, "short")
                return ExecutionResult(
                    success=True,
                    message=f"Closed short position: {order.id}",
                    order_id=order.id
                )
            
            # Open long position
            elif decision.action == ActionType.OPEN_LONG:
                # Check if we have enough balance
                margin_required = decision.position_size_usd / decision.leverage
                if balance.available_balance < margin_required:
                    return ExecutionResult(
                        success=False,
                        message=f"Insufficient balance: need ${margin_required:.2f} margin, have ${balance.available_balance:.2f}"
                    )
                
                # Set leverage first
                if decision.leverage > 1:
                    await self.set_leverage(decision.symbol, decision.leverage)
                
                # Get current price from exchange to calculate quantity
                from .models import OrderSide
                import ccxt
                
                # Fetch current price
                ticker_data = self.exchange.fetch_ticker(decision.symbol)
                last_price = ticker_data.get('last')
                current_price = float(last_price) if last_price is not None else 0.0
                
                if not current_price or current_price == 0:
                    return ExecutionResult(
                        success=False,
                        message=f"Could not get valid price for {decision.symbol}"
                    )
                
                # Calculate quantity = size_usd / price
                quantity = decision.position_size_usd / current_price
                
                # Place market order with proper parameters
                order = await self.place_market_order(
                    symbol=decision.symbol,
                    side=OrderSide.BUY,
                    quantity=quantity,
                    leverage=decision.leverage
                )
                
                # Place stop-loss and take-profit orders if specified
                sl_tp_messages = []
                if decision.stop_loss > 0:
                    try:
                        sl_order = await self.place_stop_loss_order(
                            symbol=decision.symbol,
                            side=OrderSide.SELL,  # Close long = sell
                            stop_price=decision.stop_loss,
                            quantity=quantity
                        )
                        sl_tp_messages.append(f"SL @ ${decision.stop_loss:.2f}")
                    except Exception as e:
                        print(f"   ⚠️  Failed to place stop-loss: {e}")
                
                if decision.take_profit > 0:
                    try:
                        tp_order = await self.place_take_profit_order(
                            symbol=decision.symbol,
                            side=OrderSide.SELL,  # Close long = sell
                            price=decision.take_profit,
                            quantity=quantity
                        )
                        sl_tp_messages.append(f"TP @ ${decision.take_profit:.2f}")
                    except Exception as e:
                        print(f"   ⚠️  Failed to place take-profit: {e}")
                
                message = f"Opened long position: {order.id}, size: ${decision.position_size_usd:.2f} @ ${current_price:.2f}"
                if sl_tp_messages:
                    message += f" ({', '.join(sl_tp_messages)})"
                
                return ExecutionResult(
                    success=True,
                    message=message,
                    order_id=order.id
                )
            
            # Open short position
            elif decision.action == ActionType.OPEN_SHORT:
                # Check if we have enough balance
                margin_required = decision.position_size_usd / decision.leverage
                if balance.available_balance < margin_required:
                    return ExecutionResult(
                        success=False,
                        message=f"Insufficient balance: need ${margin_required:.2f} margin, have ${balance.available_balance:.2f}"
                    )
                
                # Set leverage first
                if decision.leverage > 1:
                    await self.set_leverage(decision.symbol, decision.leverage)
                
                # Get current price from exchange to calculate quantity  
                from .models import OrderSide
                import ccxt
                
                ticker_data = self.exchange.fetch_ticker(decision.symbol)
                last_price = ticker_data.get('last')
                current_price = float(last_price) if last_price is not None else 0.0
                
                if not current_price or current_price == 0:
                    return ExecutionResult(
                        success=False,
                        message=f"Could not get valid price for {decision.symbol}"
                    )
                
                # Calculate quantity
                quantity = decision.position_size_usd / current_price
                
                # Place market order
                order = await self.place_market_order(
                    symbol=decision.symbol,
                    side=OrderSide.SELL,
                    quantity=quantity,
                    leverage=decision.leverage
                )
                
                # Place stop-loss and take-profit orders if specified
                sl_tp_messages = []
                if decision.stop_loss > 0:
                    try:
                        sl_order = await self.place_stop_loss_order(
                            symbol=decision.symbol,
                            side=OrderSide.BUY,  # Close short = buy
                            stop_price=decision.stop_loss,
                            quantity=quantity
                        )
                        sl_tp_messages.append(f"SL @ ${decision.stop_loss:.2f}")
                    except Exception as e:
                        print(f"   ⚠️  Failed to place stop-loss: {e}")
                
                if decision.take_profit > 0:
                    try:
                        tp_order = await self.place_take_profit_order(
                            symbol=decision.symbol,
                            side=OrderSide.BUY,  # Close short = buy
                            price=decision.take_profit,
                            quantity=quantity
                        )
                        sl_tp_messages.append(f"TP @ ${decision.take_profit:.2f}")
                    except Exception as e:
                        print(f"   ⚠️  Failed to place take-profit: {e}")
                
                message = f"Opened short position: {order.id}, size: ${decision.position_size_usd:.2f} @ ${current_price:.2f}"
                if sl_tp_messages:
                    message += f" ({', '.join(sl_tp_messages)})"
                
                return ExecutionResult(
                    success=True,
                    message=message,
                    order_id=order.id
                )
            
            else:
                return ExecutionResult(
                    success=False,
                    message=f"Unknown action: {decision.action}"
                )
                
        except Exception as e:
            return ExecutionResult(
                success=False,
                message=f"Execution failed: {str(e)}"
            )
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(exchange={self.exchange_name}, testnet={self.testnet})"

