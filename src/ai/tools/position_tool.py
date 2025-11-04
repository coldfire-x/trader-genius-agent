"""Position query tool for AI agent"""

from typing import Dict, Any, List
from .base import AgentTool


class PositionTool(AgentTool):
    """Tool for querying current positions"""
    
    def __init__(self, trader):
        super().__init__(
            name="get_positions",
            description="""Get information about current open positions.
            
            Returns:
            - List of all open positions
            - Position details: symbol, side (long/short), size, entry price, current P&L
            - Total number of positions
            - Total margin used
            """
        )
        self.trader = trader
    
    async def execute(self) -> Dict[str, Any]:
        """
        Get current positions
        
        Returns:
            Positions data dictionary
        """
        try:
            # Get positions from trader
            positions = await self.trader.get_positions()
            
            # Get account balance
            balance = await self.trader.get_balance()
            
            # Format position data
            position_list = []
            total_unrealized_pnl = 0
            total_margin_used = 0
            
            for pos in positions:
                position_data = {
                    "symbol": pos.symbol,
                    "side": pos.side,
                    "size": pos.quantity,
                    "entry_price": pos.entry_price,
                    "current_price": pos.current_price,
                    "leverage": pos.leverage,
                    "unrealized_pnl": pos.unrealized_pnl,
                    "unrealized_pnl_pct": pos.unrealized_pnl_pct,
                    "margin_used": pos.margin_used,
                    "liquidation_price": pos.liquidation_price,
                    "stop_loss": pos.stop_loss,
                    "take_profit": pos.take_profit
                }
                position_list.append(position_data)
                total_unrealized_pnl += pos.unrealized_pnl
                total_margin_used += pos.margin_used
            
            return {
                "num_positions": len(positions),
                "positions": position_list,
                "total_unrealized_pnl": total_unrealized_pnl,
                "total_margin_used": total_margin_used,
                "available_balance": balance.available_balance,
                "total_equity": balance.total_equity,
                "margin_usage_pct": (total_margin_used / balance.total_equity * 100) if balance.total_equity > 0 else 0
            }
            
        except Exception as e:
            return {"error": f"Failed to get positions: {str(e)}"}

