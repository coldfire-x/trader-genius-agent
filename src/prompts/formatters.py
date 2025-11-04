"""Data formatters for prompts"""

from typing import Dict, Any, List


class MarketDataFormatter:
    """Format market data for AI prompts"""
    
    def format_symbol_data(self, symbol: str, data: Any) -> str:
        """Format market data for a symbol
        
        Args:
            symbol: Trading symbol
            data: Market data object
            
        Returns:
            Formatted string
        """
        lines = []
        
        # Extract coin name
        coin_name = symbol.split('/')[0] if '/' in symbol else symbol
        
        lines.append(f"### ALL {coin_name} DATA\n\n")
        
        # Get timeframe data
        tf_3m = data.timeframes.get("3m")
        tf_4h = data.timeframes.get("4h")
        
        if tf_3m and tf_3m.ohlcv:
            # Current indicators (from latest OHLCV)
            latest = tf_3m.ohlcv[-1]
            indicators = tf_3m.indicators
            
            lines.append(f"current_price = {latest.close:.2f}")
            
            if "ema_20" in indicators and len(indicators["ema_20"]) > 0:
                lines.append(f", current_ema20 = {indicators['ema_20'].iloc[-1]:.3f}")
            if "macd" in indicators and len(indicators["macd"]) > 0:
                lines.append(f", current_macd = {indicators['macd'].iloc[-1]:.3f}")
            if "rsi_7" in indicators and len(indicators["rsi_7"]) > 0:
                lines.append(f", current_rsi (7 period) = {indicators['rsi_7'].iloc[-1]:.3f}")
            
            lines.append("\n\n")
            
            # Liquidity metrics
            if data.liquidity_metrics:
                liq = data.liquidity_metrics
                lines.append(f"In addition, here is the latest {coin_name} open interest and funding rate for perps:\n\n")
                lines.append(f"Open Interest: Latest: {liq.open_interest:.2f}  Average: {liq.open_interest * 0.999:.2f}\n\n")
                lines.append(f"Funding Rate: {liq.funding_rate:.2e}\n\n")
            
            # Intraday series
            lines.append("**Intraday series (3‑minute intervals, oldest → latest):**\n\n")
            
            # Price series
            price_series = [f'{c.close:.1f}' for c in tf_3m.ohlcv[-10:]]
            lines.append(f"Mid prices: {price_series}\n\n")
            
            # Indicator series
            if "ema_20" in indicators:
                ema_series = [f'{v:.3f}' for v in indicators["ema_20"].iloc[-10:].tolist()]
                lines.append(f"EMA indicators (20‑period): {ema_series}\n\n")
            
            if "macd" in indicators:
                macd_series = [f'{v:.3f}' for v in indicators["macd"].iloc[-10:].tolist()]
                lines.append(f"MACD indicators: {macd_series}\n\n")
            
            if "rsi_7" in indicators:
                rsi7_series = [f'{v:.3f}' for v in indicators["rsi_7"].iloc[-10:].tolist()]
                lines.append(f"RSI indicators (7‑Period): {rsi7_series}\n\n")
            
            if "rsi_14" in indicators:
                rsi14_series = [f'{v:.3f}' for v in indicators["rsi_14"].iloc[-10:].tolist()]
                lines.append(f"RSI indicators (14‑Period): {rsi14_series}\n\n")
        
        # Longer-term context
        if tf_4h and tf_4h.ohlcv:
            lines.append("**Longer‑term context (4‑hour timeframe):**\n\n")
            
            indicators_4h = tf_4h.indicators
            
            if "ema_20" in indicators_4h and "ema_50" in indicators_4h:
                ema20 = indicators_4h["ema_20"].iloc[-1]
                ema50 = indicators_4h["ema_50"].iloc[-1]
                lines.append(f"20‑Period EMA: {ema20:.3f} vs. 50‑Period EMA: {ema50:.3f}\n\n")
            
            if "atr_14" in indicators_4h:
                atr = indicators_4h["atr_14"].iloc[-1]
                lines.append(f"14‑Period ATR: {atr:.3f}\n\n")
            
            # Volume
            volumes = [c.volume for c in tf_4h.ohlcv[-10:]]
            current_vol = volumes[-1]
            avg_vol = sum(volumes) / len(volumes)
            lines.append(f"Current Volume: {current_vol:.3f} vs. Average Volume: {avg_vol:.3f}\n\n")
            
            if "macd" in indicators_4h:
                macd_series = [f'{v:.3f}' for v in indicators_4h["macd"].iloc[-5:].tolist()]
                lines.append(f"MACD indicators: {macd_series}\n\n")
            
            if "rsi_14" in indicators_4h:
                rsi_series = [f'{v:.3f}' for v in indicators_4h["rsi_14"].iloc[-5:].tolist()]
                lines.append(f"RSI indicators (14‑Period): {rsi_series}\n\n")
        
        return "".join(lines)


class PerformanceFormatter:
    """Format performance history for AI prompts"""
    
    def format_performance(self, performance: Any) -> str:
        """Format performance history
        
        Args:
            performance: Performance history object
            
        Returns:
            Formatted string
        """
        lines = []
        
        lines.append("**Performance Summary:**\n")
        lines.append(f"Total Trades: {performance.total_trades}\n")
        lines.append(f"Win Rate: {performance.win_rate:.1f}%\n")
        lines.append(f"Profit Factor: {performance.profit_factor:.2f}\n")
        lines.append(f"Sharpe Ratio: {performance.sharpe_ratio:.2f}\n")
        
        if performance.best_symbols:
            lines.append(f"Best Symbols: {', '.join(performance.best_symbols)}\n")
        
        if performance.worst_symbols:
            lines.append(f"Worst Symbols: {', '.join(performance.worst_symbols)}\n")
        
        if performance.symbols_to_avoid:
            lines.append(f"⚠️  Symbols to Avoid: {', '.join(performance.symbols_to_avoid)}\n")
        
        lines.append("\n")
        
        return "".join(lines)

