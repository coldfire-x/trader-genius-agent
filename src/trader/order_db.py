"""SQLite database for tracking trading orders"""

import sqlite3
import json
from datetime import datetime
from typing import List, Optional, Dict, Any
from pathlib import Path
from contextlib import contextmanager


class OrderDatabase:
    """Database for tracking orders and their relationships to positions"""
    
    def __init__(self, db_path: str = "data/orders.db"):
        """
        Initialize order database
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        
        # Create directory if it doesn't exist
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize database
        self._init_database()
    
    def _init_database(self):
        """Create database tables if they don't exist"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Orders table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    id TEXT PRIMARY KEY,
                    symbol TEXT NOT NULL,
                    order_type TEXT NOT NULL,
                    side TEXT NOT NULL,
                    price REAL,
                    quantity REAL NOT NULL,
                    filled REAL DEFAULT 0,
                    status TEXT NOT NULL,
                    position_id TEXT,
                    is_stop_loss BOOLEAN DEFAULT 0,
                    is_take_profit BOOLEAN DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    raw_data TEXT
                )
            """)
            
            # Index for efficient queries
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_symbol_status 
                ON orders(symbol, status)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_position_id 
                ON orders(position_id)
            """)
            
            conn.commit()
    
    @contextmanager
    def _get_connection(self):
        """Get database connection with context manager"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def save_order(
        self,
        order_id: str,
        symbol: str,
        order_type: str,
        side: str,
        quantity: float,
        price: Optional[float] = None,
        status: str = "open",
        position_id: Optional[str] = None,
        is_stop_loss: bool = False,
        is_take_profit: bool = False,
        raw_data: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Save or update an order in the database
        
        Args:
            order_id: Unique order identifier
            symbol: Trading symbol
            order_type: Type of order (market, limit, stop, etc.)
            side: Order side (buy/sell)
            quantity: Order quantity
            price: Order price (optional for market orders)
            status: Order status
            position_id: Associated position ID
            is_stop_loss: Whether this is a stop loss order
            is_take_profit: Whether this is a take profit order
            raw_data: Raw order data from exchange
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT OR REPLACE INTO orders 
                (id, symbol, order_type, side, price, quantity, status, 
                 position_id, is_stop_loss, is_take_profit, updated_at, raw_data)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                order_id,
                symbol,
                order_type,
                side,
                price,
                quantity,
                status,
                position_id,
                is_stop_loss,
                is_take_profit,
                datetime.now().isoformat(),
                json.dumps(raw_data) if raw_data else None
            ))
            
            conn.commit()
    
    def update_order_status(self, order_id: str, status: str, filled: float = 0) -> None:
        """
        Update order status
        
        Args:
            order_id: Order identifier
            status: New status
            filled: Filled quantity
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE orders 
                SET status = ?, filled = ?, updated_at = ?
                WHERE id = ?
            """, (status, filled, datetime.now().isoformat(), order_id))
            
            conn.commit()
    
    def get_open_orders_for_symbol(self, symbol: str) -> List[Dict[str, Any]]:
        """
        Get all open orders for a symbol
        
        Args:
            symbol: Trading symbol
            
        Returns:
            List of order dictionaries
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT * FROM orders 
                WHERE symbol = ? AND status IN ('open', 'pending')
                ORDER BY created_at DESC
            """, (symbol,))
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def get_sl_tp_orders_for_symbol(self, symbol: str) -> List[Dict[str, Any]]:
        """
        Get stop-loss and take-profit orders for a symbol
        
        Args:
            symbol: Trading symbol
            
        Returns:
            List of SL/TP order dictionaries
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT * FROM orders 
                WHERE symbol = ? 
                AND status IN ('open', 'pending')
                AND (is_stop_loss = 1 OR is_take_profit = 1)
                ORDER BY created_at DESC
            """, (symbol,))
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def get_orders_for_position(self, position_id: str) -> List[Dict[str, Any]]:
        """
        Get all orders associated with a position
        
        Args:
            position_id: Position identifier
            
        Returns:
            List of order dictionaries
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT * FROM orders 
                WHERE position_id = ?
                ORDER BY created_at DESC
            """, (position_id,))
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def mark_orders_cancelled(self, order_ids: List[str]) -> None:
        """
        Mark orders as cancelled
        
        Args:
            order_ids: List of order identifiers to cancel
        """
        if not order_ids:
            return
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            placeholders = ','.join('?' * len(order_ids))
            cursor.execute(f"""
                UPDATE orders 
                SET status = 'canceled', updated_at = ?
                WHERE id IN ({placeholders})
            """, [datetime.now().isoformat()] + order_ids)
            
            conn.commit()
    
    def cleanup_old_orders(self, days: int = 30) -> int:
        """
        Delete old orders from database
        
        Args:
            days: Delete orders older than this many days
            
        Returns:
            Number of orders deleted
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                DELETE FROM orders 
                WHERE created_at < datetime('now', '-' || ? || ' days')
                AND status IN ('filled', 'canceled', 'expired')
            """, (days,))
            
            deleted = cursor.rowcount
            conn.commit()
            
            return deleted
    
    def get_stats(self) -> Dict[str, int]:
        """
        Get database statistics
        
        Returns:
            Dictionary with order counts by status
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT status, COUNT(*) as count 
                FROM orders 
                GROUP BY status
            """)
            
            rows = cursor.fetchall()
            return {row['status']: row['count'] for row in rows}

