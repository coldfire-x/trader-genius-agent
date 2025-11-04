# Order Database System

## Overview
The order database system tracks all trading orders placed by the bot, enabling intelligent order management and cancellation when closing positions.

## Features

### 1. **Automatic Order Tracking**
- All orders (market, limit, stop-loss, take-profit) are automatically saved to SQLite database
- Orders are tagged with `is_stop_loss` and `is_take_profit` flags for easy filtering
- Raw order data from exchange is preserved for debugging

### 2. **Smart Order Cancellation**
- When closing a position, the bot queries the database to find all related SL/TP orders
- Orders are efficiently cancelled without needing to fetch all open orders from exchange
- Database is updated to mark orders as cancelled

### 3. **Database Cleanup**
- Old filled/cancelled orders are automatically cleaned up on bot shutdown
- Configurable retention period (default: 30 days)
- Only completed orders are deleted, active orders are preserved

## Database Schema

```sql
CREATE TABLE orders (
    id TEXT PRIMARY KEY,              -- Order ID from exchange
    symbol TEXT NOT NULL,             -- Trading symbol (e.g., BTC/USDT:USDT)
    order_type TEXT NOT NULL,         -- market, limit, stop_market, etc.
    side TEXT NOT NULL,               -- buy or sell
    price REAL,                       -- Order price (NULL for market orders)
    quantity REAL NOT NULL,           -- Order quantity
    filled REAL DEFAULT 0,            -- Filled quantity
    status TEXT NOT NULL,             -- open, filled, canceled, etc.
    position_id TEXT,                 -- Associated position ID (future use)
    is_stop_loss BOOLEAN DEFAULT 0,   -- Is this a stop loss order?
    is_take_profit BOOLEAN DEFAULT 0, -- Is this a take profit order?
    created_at TIMESTAMP,             -- When order was created
    updated_at TIMESTAMP,             -- When order was last updated
    raw_data TEXT                     -- Raw JSON data from exchange
)
```

## Usage

### Database Location
- Default path: `data/orders.db`
- Can be configured via `order_db_path` in trader config
- File is automatically created if it doesn't exist

### Querying Orders

```python
# Get all SL/TP orders for a symbol
sl_tp_orders = trader.order_db.get_sl_tp_orders_for_symbol("BTC/USDT:USDT")

# Get all open orders for a symbol
open_orders = trader.order_db.get_open_orders_for_symbol("BTC/USDT:USDT")

# Get orders associated with a position
position_orders = trader.order_db.get_orders_for_position(position_id)

# Get database statistics
stats = trader.order_db.get_stats()
# Returns: {'open': 5, 'filled': 120, 'canceled': 15}
```

### Manual Cleanup

```python
# Delete orders older than 30 days
deleted_count = trader.order_db.cleanup_old_orders(days=30)
```

## Benefits

### 1. **Performance**
- No need to fetch all open orders from exchange to find SL/TP orders
- Faster order cancellation when closing positions
- Reduced API calls to exchange

### 2. **Reliability**
- Local database ensures order tracking even if exchange API is slow
- Can recover order information even if exchange has issues
- Preserves order history for analysis

### 3. **Debugging**
- Complete order history is preserved
- Raw exchange responses are stored for troubleshooting
- Easy to query and analyze trading patterns

## Configuration

In `config.yaml`:

```yaml
trading:
  exchange: "okx"
  order_db_path: "data/orders.db"  # Optional, defaults to data/orders.db
```

## .gitignore

The database file is automatically excluded from git:
- `data/` directory is ignored
- `*.db`, `*.sqlite`, `*.sqlite3` files are ignored

## Error Handling

- Database save failures don't fail order execution
- Errors are logged but order placement continues
- Database is resilient to connection issues

## Future Enhancements

Potential future improvements:
- Associate orders with specific positions via `position_id`
- Track order execution latency
- Generate order execution reports
- Export order history to CSV/JSON
- Order analytics and performance metrics

