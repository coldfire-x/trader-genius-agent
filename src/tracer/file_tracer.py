"""File-based tracer implementation"""

import json
from pathlib import Path
from datetime import datetime
from typing import List, Optional, Dict, Any
from .base import Tracer
from .models import (
    MarketDataTrace,
    AIConversationTrace,
    DecisionTrace,
    ExecutionTrace,
    PerformanceTrace
)


class FileTracer(Tracer):
    """File-based tracer using JSON storage"""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize file tracer
        
        Args:
            config: Configuration with base_path
        """
        super().__init__(config)
        
        self.base_path = Path(config.get("base_path", "traces"))
        self._ensure_directories()
        
        print(f"✅ Initialized file tracer at: {self.base_path}")
    
    def _ensure_directories(self) -> None:
        """Create necessary directories"""
        dirs = [
            self.base_path / "market_data",
            self.base_path / "ai_conversations",
            self.base_path / "decisions",
            self.base_path / "executions",
            self.base_path / "performance"
        ]
        
        for dir_path in dirs:
            dir_path.mkdir(parents=True, exist_ok=True)
    
    def _get_date_dir(self, base_dir: Path) -> Path:
        """Get date-based subdirectory"""
        date_str = datetime.now().strftime("%Y-%m-%d")
        date_dir = base_dir / date_str
        date_dir.mkdir(parents=True, exist_ok=True)
        return date_dir
    
    async def log_market_data(
        self,
        symbol: str,
        timeframe: str,
        data: Dict[str, Any]
    ) -> None:
        """Log market data snapshot"""
        if not self.enabled or not self.log_market_data:
            return
        
        trace = MarketDataTrace(
            timestamp=datetime.now(),
            symbol=symbol,
            timeframe=timeframe,
            data=data
        )
        
        # Save to file
        date_dir = self._get_date_dir(self.base_path / "market_data")
        filename = f"{symbol.replace('/', '-')}_{timeframe}_{datetime.now().strftime('%H%M%S')}.json"
        filepath = date_dir / filename
        
        with open(filepath, 'w') as f:
            json.dump(trace.to_dict(), f, indent=2, default=str)
    
    async def log_ai_conversation(
        self,
        cycle_number: int,
        prompt: str,
        response: str,
        tool_calls: List[Dict],
        duration_ms: int,
        tokens_used: int = 0,
        model: str = ""
    ) -> None:
        """Log AI conversation"""
        if not self.enabled or not self.log_ai_conversations:
            return
        
        trace = AIConversationTrace(
            timestamp=datetime.now(),
            cycle_number=cycle_number,
            prompt=prompt,
            response=response,
            tool_calls=tool_calls,
            duration_ms=duration_ms,
            tokens_used=tokens_used,
            model=model
        )
        
        date_dir = self._get_date_dir(self.base_path / "ai_conversations")
        filename = f"conversation_cycle{cycle_number:04d}_{datetime.now().strftime('%H%M%S')}.json"
        filepath = date_dir / filename
        
        with open(filepath, 'w') as f:
            json.dump(trace.to_dict(), f, indent=2, default=str)
    
    async def log_decision(
        self,
        cycle_number: int,
        decisions: List[Dict[str, Any]],
        chain_of_thought: str,
        context: Dict[str, Any],
        validation_results: List[str]
    ) -> None:
        """Log trading decision"""
        if not self.enabled or not self.log_decisions:
            return
        
        trace = DecisionTrace(
            timestamp=datetime.now(),
            cycle_number=cycle_number,
            decisions=decisions,
            chain_of_thought=chain_of_thought,
            context=context,
            validation_results=validation_results
        )
        
        date_dir = self._get_date_dir(self.base_path / "decisions")
        filename = f"decision_cycle{cycle_number:04d}_{datetime.now().strftime('%H%M%S')}.json"
        filepath = date_dir / filename
        
        with open(filepath, 'w') as f:
            json.dump(trace.to_dict(), f, indent=2, default=str)
    
    async def log_execution(
        self,
        cycle_number: int,
        order: Dict[str, Any],
        result: Dict[str, Any],
        decision: Dict[str, Any],
        latency_ms: int
    ) -> None:
        """Log trade execution"""
        if not self.enabled or not self.log_executions:
            return
        
        trace = ExecutionTrace(
            timestamp=datetime.now(),
            cycle_number=cycle_number,
            order=order,
            result=result,
            decision=decision,
            latency_ms=latency_ms
        )
        
        date_dir = self._get_date_dir(self.base_path / "executions")
        filename = f"execution_cycle{cycle_number:04d}_{datetime.now().strftime('%H%M%S')}.json"
        filepath = date_dir / filename
        
        with open(filepath, 'w') as f:
            json.dump(trace.to_dict(), f, indent=2, default=str)
    
    async def log_performance(
        self,
        cycle_number: int,
        metrics: Dict[str, Any]
    ) -> None:
        """Log performance metrics"""
        if not self.enabled:
            return
        
        trace = PerformanceTrace(
            timestamp=datetime.now(),
            cycle_number=cycle_number,
            metrics=metrics
        )
        
        # Save performance summary
        filepath = self.base_path / "performance" / "performance_history.json"
        
        # Load existing if exists
        history = []
        if filepath.exists():
            with open(filepath, 'r') as f:
                history = json.load(f)
        
        # Append new
        history.append(trace.to_dict())
        
        # Keep last 100 records
        history = history[-100:]
        
        with open(filepath, 'w') as f:
            json.dump(history, f, indent=2, default=str)
    
    async def query_decisions(
        self,
        start_time: datetime,
        end_time: datetime,
        symbol: Optional[str] = None
    ) -> List[DecisionTrace]:
        """Query historical decisions"""
        results = []
        decisions_dir = self.base_path / "decisions"
        
        # Iterate through date directories
        for date_dir in sorted(decisions_dir.iterdir()):
            if not date_dir.is_dir():
                continue
            
            for file_path in sorted(date_dir.glob("decision_*.json")):
                try:
                    with open(file_path, 'r') as f:
                        data = json.load(f)
                        timestamp = datetime.fromisoformat(data["timestamp"])
                        
                        if start_time <= timestamp <= end_time:
                            # Simple filtering by symbol if provided
                            if symbol:
                                # Check if any decision matches symbol
                                has_symbol = any(
                                    d.get("symbol") == symbol 
                                    for d in data.get("decisions", [])
                                )
                                if not has_symbol:
                                    continue
                            
                            results.append(data)
                except Exception as e:
                    print(f"⚠️  Error reading {file_path}: {e}")
        
        return results
    
    async def query_executions(
        self,
        start_time: datetime,
        end_time: datetime,
        symbol: Optional[str] = None
    ) -> List[ExecutionTrace]:
        """Query historical executions"""
        results = []
        executions_dir = self.base_path / "executions"
        
        for date_dir in sorted(executions_dir.iterdir()):
            if not date_dir.is_dir():
                continue
            
            for file_path in sorted(date_dir.glob("execution_*.json")):
                try:
                    with open(file_path, 'r') as f:
                        data = json.load(f)
                        timestamp = datetime.fromisoformat(data["timestamp"])
                        
                        if start_time <= timestamp <= end_time:
                            if symbol:
                                order_symbol = data.get("order", {}).get("symbol")
                                if order_symbol != symbol:
                                    continue
                            
                            results.append(data)
                except Exception as e:
                    print(f"⚠️  Error reading {file_path}: {e}")
        
        return results
    
    async def get_performance_history(
        self,
        lookback_cycles: int = 20
    ) -> Dict[str, Any]:
        """Get performance history"""
        filepath = self.base_path / "performance" / "performance_history.json"
        
        if not filepath.exists():
            return {
                "total_trades": 0,
                "win_rate": 0.0,
                "profit_factor": 0.0,
                "sharpe_ratio": 0.0,
                "recent_cycles": []
            }
        
        with open(filepath, 'r') as f:
            history = json.load(f)
        
        # Get recent cycles
        recent = history[-lookback_cycles:] if len(history) > lookback_cycles else history
        
        # Aggregate metrics
        total_trades = sum(c.get("metrics", {}).get("trades", 0) for c in recent)
        
        return {
            "total_trades": total_trades,
            "recent_cycles": recent
        }

