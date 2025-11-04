"""OKX exchange trader implementation using CCXT"""

import ccxt
from datetime import datetime
from typing import List, Optional, Dict, Any
from ..base import Trader
from ..models import Order, Position, Balance, OrderType, OrderSide, OrderStatus
from ..order_db import OrderDatabase


class OKXTrader(Trader):
    """Trader implementation for OKX exchange"""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize OKX trader
        
        Args:
            config: Configuration with api_key, secret_key, passphrase, testnet
        """
        super().__init__(config)
        
        # Initialize CCXT OKX exchange
        self.exchange = ccxt.okx({
            'apiKey': config.get('api_key', ''),
            'secret': config.get('secret_key', ''),
            'password': config.get('passphrase', ''),
            'enableRateLimit': True,
            'options': {
                'defaultType': 'swap',  # Use perpetual swaps
            },
        })
        
        if self.testnet:
            self.exchange.set_sandbox_mode(True)
        
        # Initialize order database
        db_path = config.get('order_db_path', 'data/orders.db')
        self.order_db = OrderDatabase(db_path)
        
        print(f"✅ Initialized OKX trader ({'Testnet' if self.testnet else 'Live'})")
    
    async def connect(self) -> None:
        """Connect to exchange"""
        try:
            # Test connection by fetching balance (synchronous CCXT)
            self.exchange.load_markets()
            self.is_connected = True
            print(f"✅ Connected to OKX")
        except Exception as e:
            print(f"❌ Failed to connect to OKX: {e}")
            raise
    
    async def close(self) -> None:
        """Close exchange connection"""
        if hasattr(self.exchange, 'close'):
            try:
                self.exchange.close()
            except:
                pass  # Ignore close errors for sync CCXT
        self.is_connected = False
    
    async def get_balance(self, initial_balance: Optional[float] = None) -> Balance:
        """Get account balance"""
        try:
            balance_data = self.exchange.fetch_balance()
            
            # Get USDT balance
            total_equity = float(balance_data.get('USDT', {}).get('total', 0))
            free_balance = float(balance_data.get('USDT', {}).get('free', 0))
            
            # Calculate margin used from positions
            positions = await self.get_positions()
            margin_used = sum(p.margin_used for p in positions)
            margin_used_pct = (margin_used / total_equity * 100) if total_equity > 0 else 0
            
            # Calculate P&L
            unrealized_pnl = sum(p.unrealized_pnl for p in positions)
            realized_pnl = 0.0  # TODO: Track from trade history
            
            return Balance(
                total_equity=total_equity,
                available_balance=free_balance,
                margin_used=margin_used,
                margin_used_pct=margin_used_pct,
                unrealized_pnl=unrealized_pnl,
                realized_pnl=realized_pnl,
                currency="USDT",
                timestamp=datetime.now(),
                initial_balance=initial_balance
            )
            
        except Exception as e:
            print(f"❌ Error fetching balance: {e}")
            raise
    
    async def get_positions(self) -> List[Position]:
        """Get all open positions"""
        try:
            positions_data = self.exchange.fetch_positions()
            
            positions = []
            for pos_data in positions_data:
                # Helper to safely convert to float
                def safe_float(value, default=0.0):
                    try:
                        return float(value) if value is not None else default
                    except (ValueError, TypeError):
                        return default
                
                # Filter out empty positions
                contracts = safe_float(pos_data.get('contracts'))
                if contracts == 0:
                    continue
                
                symbol = pos_data.get('symbol', '')
                side = pos_data.get('side', 'long')
                entry_price = safe_float(pos_data.get('entryPrice'))
                mark_price = safe_float(pos_data.get('markPrice'), entry_price)
                quantity = abs(safe_float(pos_data.get('contracts')))
                leverage = int(safe_float(pos_data.get('leverage'), 1))
                unrealized_pnl = safe_float(pos_data.get('unrealizedPnl'))
                margin = safe_float(pos_data.get('initialMargin'))
                liquidation_price = safe_float(pos_data.get('liquidationPrice'))
                
                unrealized_pnl_pct = (unrealized_pnl / margin * 100) if margin > 0 else 0
                
                positions.append(Position(
                    symbol=symbol,
                    side=side,
                    entry_price=entry_price,
                    current_price=mark_price,
                    quantity=quantity,
                    leverage=leverage,
                    unrealized_pnl=unrealized_pnl,
                    unrealized_pnl_pct=unrealized_pnl_pct,
                    realized_pnl=0.0,
                    margin_used=margin,
                    liquidation_price=liquidation_price,
                    entry_time=datetime.now(),
                    update_time=datetime.now()
                ))
            
            return positions
            
        except Exception as e:
            print(f"❌ Error fetching positions: {e}")
            return []
    
    async def get_open_orders(self, symbol: Optional[str] = None) -> List[Order]:
        """Get open orders"""
        try:
            orders_data = self.exchange.fetch_open_orders(symbol)
            
            orders = []
            for order_data in orders_data:
                orders.append(self._parse_order(order_data))
            
            return orders
            
        except Exception as e:
            print(f"❌ Error fetching open orders: {e}")
            return []
    
    async def get_order_status(self, order_id: str) -> Order:
        """Get order status"""
        try:
            order_data = self.exchange.fetch_order(order_id)
            return self._parse_order(order_data)
        except Exception as e:
            print(f"❌ Error fetching order status: {e}")
            raise
    
    async def place_market_order(
        self,
        symbol: str,
        side: OrderSide,
        quantity: float,
        leverage: int = 1,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None,
        **params
    ) -> Order:
        """Place market order with optional attached SL/TP
        
        Args:
            symbol: Trading symbol
            side: Order side (BUY/SELL)
            quantity: Order quantity
            leverage: Leverage multiplier
            stop_loss: Optional stop loss price (attached algo order)
            take_profit: Optional take profit price (attached algo order)
            **params: Additional parameters
            
        Returns:
            Placed order
            
        Note:
            When stop_loss or take_profit is provided, OKX will automatically
            create attached algo orders that are managed together. When one
            triggers, the other is automatically cancelled by OKX.
        """
        try:
            # Set leverage first
            await self.set_leverage(symbol, leverage)
            
            # Build order parameters with attached algo orders
            order_params = {'tdMode': 'cross'}
            
            # Add stop loss as attached algo order if provided
            if stop_loss is not None:
                order_params['stopLoss'] = {
                    'triggerPrice': str(stop_loss),
                    'triggerType': 'last',
                    'orderType': 'market'
                }
                print(f"   📌 Attaching SL @ ${stop_loss:.2f}")
            
            # Add take profit as attached algo order if provided
            if take_profit is not None:
                order_params['takeProfit'] = {
                    'triggerPrice': str(take_profit),
                    'triggerType': 'last',
                    'orderType': 'market'
                }
                print(f"   📌 Attaching TP @ ${take_profit:.2f}")
            
            # Place order with attached SL/TP
            try:
                order_data = self.exchange.create_order(
                    symbol,
                    'market',
                    side.value,
                    quantity,
                    None,
                    order_params
                )
            except Exception as create_error:
                print(f"❌ Exchange API error creating order: {create_error}")
                raise ValueError(f"Failed to create order on exchange: {str(create_error)}")
            
            if not order_data:
                raise ValueError(f"Exchange returned empty/None response when creating order for {symbol}")
            
            if not isinstance(order_data, dict):
                raise ValueError(f"Exchange returned invalid response type: {type(order_data)}")
            
            order = self._parse_order(order_data)
            
            # Save order to database (SL/TP are managed by OKX as attached orders)
            self._save_order_to_db(order, is_stop_loss=False, is_take_profit=False)
            
            return order
            
        except Exception as e:
            print(f"❌ Failed to place market order: {e}")
            raise
    
    async def place_limit_order(
        self,
        symbol: str,
        side: OrderSide,
        price: float,
        quantity: float,
        leverage: int = 1,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None,
        **params
    ) -> Order:
        """Place limit order with optional attached SL/TP
        
        Args:
            symbol: Trading symbol
            side: Order side (BUY/SELL)
            price: Limit price
            quantity: Order quantity
            leverage: Leverage multiplier
            stop_loss: Optional stop loss price (attached algo order)
            take_profit: Optional take profit price (attached algo order)
            **params: Additional parameters
            
        Returns:
            Placed order
            
        Note:
            When stop_loss or take_profit is provided, OKX will automatically
            create attached algo orders that are managed together. When one
            triggers, the other is automatically cancelled by OKX.
        """
        try:
            await self.set_leverage(symbol, leverage)
            
            # Build order parameters with attached algo orders
            order_params = {'tdMode': 'cross'}
            
            # Add stop loss as attached algo order if provided
            if stop_loss is not None:
                order_params['stopLoss'] = {
                    'triggerPrice': str(stop_loss),
                    'triggerType': 'last',
                    'orderType': 'market'
                }
                print(f"   📌 Attaching SL @ ${stop_loss:.2f}")
            
            # Add take profit as attached algo order if provided
            if take_profit is not None:
                order_params['takeProfit'] = {
                    'triggerPrice': str(take_profit),
                    'triggerType': 'last',
                    'orderType': 'market'
                }
                print(f"   📌 Attaching TP @ ${take_profit:.2f}")
            
            order_data = self.exchange.create_order(
                symbol,
                'limit',
                side.value,
                quantity,
                price,
                order_params
            )
            
            if not order_data:
                raise ValueError(f"Exchange returned empty response when creating limit order for {symbol}")
            
            order = self._parse_order(order_data)
            
            # Save order to database (SL/TP are managed by OKX as attached orders)
            self._save_order_to_db(order, is_stop_loss=False, is_take_profit=False)
            
            return order
            
        except Exception as e:
            print(f"❌ Failed to place limit order: {e}")
            raise
    
    async def place_stop_loss_order(
        self,
        symbol: str,
        side: OrderSide,
        stop_price: float,
        quantity: float,
        **params
    ) -> Order:
        """Place stop loss order using OKX trigger order
        
        Note:
            DEPRECATED: Use place_market_order() or place_limit_order() with
            stop_loss parameter instead. Attached algo orders are better as
            they're automatically managed by OKX and won't become orphaned.
            
            This method is kept for backward compatibility and special cases
            where standalone SL orders are needed.
        """
        try:
            # OKX trigger order parameters
            # For stop loss: when price reaches stop_price, execute market order
            order_params = {
                'tdMode': 'cross',
                'triggerPx': str(stop_price),  # Trigger price (OKX uses triggerPx)
                'orderPx': '-1',  # -1 means market price when triggered
                'triggerType': 'last',  # Trigger based on last traded price
            }
            
            print(f"   ⚠️  Using standalone SL order (consider using attached SL instead)")
            
            # For OKX, we need to pass -1 as the price parameter for market execution
            order_data = self.exchange.create_order(
                symbol,
                'trigger',  # Use trigger order type
                side.value,
                quantity,
                -1,  # -1 for market price execution when triggered
                order_params
            )
            
            if not order_data:
                raise ValueError(f"Exchange returned empty response when creating stop loss order for {symbol}")
            
            order = self._parse_order(order_data)
            
            # Save order to database as stop loss
            self._save_order_to_db(order, is_stop_loss=True, is_take_profit=False)
            
            return order
            
        except Exception as e:
            print(f"❌ Failed to place stop loss: {e}")
            raise
    
    async def place_take_profit_order(
        self,
        symbol: str,
        side: OrderSide,
        price: float,
        quantity: float,
        **params
    ) -> Order:
        """Place take profit order using OKX trigger order
        
        Note:
            DEPRECATED: Use place_market_order() or place_limit_order() with
            take_profit parameter instead. Attached algo orders are better as
            they're automatically managed by OKX and won't become orphaned.
            
            This method is kept for backward compatibility and special cases
            where standalone TP orders are needed.
        """
        try:
            # OKX trigger order parameters
            # For take profit: when price reaches target, execute market order
            order_params = {
                'tdMode': 'cross',
                'triggerPx': str(price),  # Trigger price (OKX uses triggerPx)
                'orderPx': '-1',  # -1 means market price when triggered
                'triggerType': 'last',  # Trigger based on last traded price
            }
            
            print(f"   ⚠️  Using standalone TP order (consider using attached TP instead)")
            
            # For OKX, we need to pass -1 as the price parameter for market execution
            order_data = self.exchange.create_order(
                symbol,
                'trigger',  # Use trigger order type
                side.value,
                quantity,
                -1,  # -1 for market price execution when triggered
                order_params
            )
            
            if not order_data:
                raise ValueError(f"Exchange returned empty response when creating take profit order for {symbol}")
            
            order = self._parse_order(order_data)
            
            # Save order to database as take profit
            self._save_order_to_db(order, is_stop_loss=False, is_take_profit=True)
            
            return order
            
        except Exception as e:
            print(f"❌ Failed to place take profit: {e}")
            raise
    
    async def cancel_order(self, order_id: str, symbol: str) -> bool:
        """Cancel order"""
        try:
            self.exchange.cancel_order(order_id, symbol)
            return True
        except Exception as e:
            print(f"❌ Failed to cancel order: {e}")
            return False
    
    async def cancel_all_orders(self, symbol: Optional[str] = None) -> int:
        """Cancel all orders"""
        try:
            if symbol:
                self.exchange.cancel_all_orders(symbol)
                return 1  # Approximate
            else:
                # Cancel for all symbols
                orders = await self.get_open_orders()
                for order in orders:
                    await self.cancel_order(order.id, order.symbol)
                return len(orders)
        except Exception as e:
            print(f"❌ Failed to cancel all orders: {e}")
            return 0
    
    async def close_position(self, symbol: str, side: str) -> Order:
        """Close position
        
        Note:
            When using attached algo orders (recommended approach), OKX automatically
            cancels the SL/TP orders when the position is closed. This method only
            needs to cancel standalone SL/TP orders if they exist (legacy/fallback).
        """
        try:
            positions = await self.get_positions()
            position = next((p for p in positions if p.symbol == symbol and p.side == side), None)
            
            if not position:
                raise ValueError(f"No {side} position found for {symbol}")
            
            # Check for any standalone SL/TP orders in database and cancel them
            # (This is mainly for backward compatibility with old orders)
            db_orders = self.order_db.get_sl_tp_orders_for_symbol(symbol)
            
            if db_orders:
                print(f"   📋 Canceling standalone stop-loss/take-profit orders for {symbol}...")
                canceled_count = 0
                canceled_order_ids = []
                
                for db_order in db_orders:
                    try:
                        await self.cancel_order(db_order['id'], symbol)
                        canceled_count += 1
                        canceled_order_ids.append(db_order['id'])
                    except Exception as e:
                        # Ignore errors - order might already be cancelled by OKX
                        print(f"   ℹ️  Order {db_order['id']}: {e}")
                
                # Mark orders as cancelled in database
                if canceled_order_ids:
                    self.order_db.mark_orders_cancelled(canceled_order_ids)
                    print(f"   ✅ Canceled {canceled_count} standalone order(s)")
            
            # Close with market order (opposite side)
            # Any attached SL/TP orders are automatically cancelled by OKX
            close_side = OrderSide.SELL if side == "long" else OrderSide.BUY
            
            print(f"   🔄 Closing {side} position (attached SL/TP auto-cancelled by OKX)")
            close_order = await self.place_market_order(
                symbol,
                close_side,
                position.quantity
            )
            
            return close_order
            
        except Exception as e:
            print(f"❌ Failed to close position: {e}")
            raise
    
    async def set_leverage(self, symbol: str, leverage: int) -> None:
        """Set leverage for symbol"""
        try:
            self.exchange.set_leverage(leverage, symbol, params={'mgnMode': 'cross'})
        except Exception as e:
            # Log but don't fail - leverage might already be set
            print(f"⚠️  Leverage setting warning: {e}")
    
    def _save_order_to_db(
        self,
        order: Order,
        is_stop_loss: bool = False,
        is_take_profit: bool = False
    ) -> None:
        """
        Save order to database
        
        Args:
            order: Order object to save
            is_stop_loss: Whether this is a stop loss order
            is_take_profit: Whether this is a take profit order
        """
        try:
            self.order_db.save_order(
                order_id=order.id,
                symbol=order.symbol,
                order_type=order.type.value,
                side=order.side.value,
                quantity=order.quantity,
                price=order.price,
                status=order.status.value,
                is_stop_loss=is_stop_loss,
                is_take_profit=is_take_profit
            )
        except Exception as e:
            # Don't fail the order if database save fails, just log it
            print(f"⚠️  Failed to save order to database: {e}")
    
    def _parse_order(self, order_data: dict) -> Order:
        """Parse CCXT order data to Order model"""
        if not order_data:
            raise ValueError("Cannot parse None or empty order data")
        
        if not isinstance(order_data, dict):
            raise ValueError(f"order_data must be dict, got {type(order_data)}")
        
        # Map CCXT status to our OrderStatus
        status_map = {
            'open': OrderStatus.OPEN,
            'closed': OrderStatus.FILLED,
            'canceled': OrderStatus.CANCELED,
            'rejected': OrderStatus.REJECTED,
            'expired': OrderStatus.EXPIRED
        }
        
        # Map CCXT type to our OrderType
        type_map = {
            'market': OrderType.MARKET,
            'limit': OrderType.LIMIT,
            'stop_market': OrderType.STOP_MARKET,
            'stop_limit': OrderType.STOP_LIMIT,
            'trigger': OrderType.STOP_MARKET,  # OKX trigger orders map to STOP_MARKET
            'conditional': OrderType.STOP_MARKET  # Conditional orders map to STOP_MARKET
        }
        
        try:
            status = status_map.get(order_data.get('status', 'open'), OrderStatus.OPEN)
            order_type = type_map.get(order_data.get('type', 'market'), OrderType.MARKET)
            side = OrderSide.BUY if order_data.get('side') == 'buy' else OrderSide.SELL
        except AttributeError as e:
            raise ValueError(f"Invalid order_data structure: {e}. Data: {order_data}")
        
        # Helper to safely convert to float
        def safe_float(value, default=0.0):
            if value is None:
                return default
            try:
                return float(value)
            except (ValueError, TypeError):
                return default
        
        try:
            # Safely get nested values
            fee_data = order_data.get('fee')
            fee_cost = fee_data.get('cost', 0.0) if isinstance(fee_data, dict) else 0.0
            
            return Order(
                id=str(order_data.get('id', '')),
                symbol=order_data.get('symbol', ''),
                type=order_type,
                side=side,
                price=safe_float(order_data.get('price')) if order_data.get('price') else None,
                quantity=safe_float(order_data.get('amount'), 0.0),
                filled=safe_float(order_data.get('filled'), 0.0),
                remaining=safe_float(order_data.get('remaining'), 0.0),
                status=status,
                timestamp=datetime.fromtimestamp(safe_float(order_data.get('timestamp'), 0) / 1000) if order_data.get('timestamp') else datetime.now(),
                leverage=1,  # Not in CCXT response
                fees=safe_float(fee_cost, 0.0),
                average_fill_price=safe_float(order_data.get('average')) if order_data.get('average') else None,
                stop_price=safe_float(order_data.get('stopPrice')) if order_data.get('stopPrice') else None
            )
        except Exception as e:
            raise ValueError(f"Failed to create Order object: {e}. Data: {order_data}")

