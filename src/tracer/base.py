"""Base tracer interface"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional, Dict, Any
from .models import (
    MarketDataTrace,
    AIConversationTrace,
    DecisionTrace,
    ExecutionTrace,
    PerformanceTrace
)


class Tracer(ABC):
    """Abstract base class for tracing and logging"""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize tracer
        
        Args:
            config: Tracer configuration
        """
        self.config = config
        self.enabled = config.get("enabled", True)
        self.log_market_data = config.get("log_market_data", True)
        self.log_ai_conversations = config.get("log_ai_conversations", True)
        self.log_decisions = config.get("log_decisions", True)
        self.log_executions = config.get("log_executions", True)
    
    @abstractmethod
    async def log_market_data(
        self,
        symbol: str,
        timeframe: str,
        data: Dict[str, Any]
    ) -> None:
        """Log market data snapshot"""
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
    async def log_decision(
        self,
        cycle_number: int,
        decisions: List[Dict[str, Any]],
        chain_of_thought: str,
        context: Dict[str, Any],
        validation_results: List[str]
    ) -> None:
        """Log trading decision"""
        pass
    
    @abstractmethod
    async def log_execution(
        self,
        cycle_number: int,
        order: Dict[str, Any],
        result: Dict[str, Any],
        decision: Dict[str, Any],
        latency_ms: int
    ) -> None:
        """Log trade execution"""
        pass
    
    @abstractmethod
    async def log_performance(
        self,
        cycle_number: int,
        metrics: Dict[str, Any]
    ) -> None:
        """Log performance metrics"""
        pass
    
    @abstractmethod
    async def query_decisions(
        self,
        start_time: datetime,
        end_time: datetime,
        symbol: Optional[str] = None
    ) -> List[DecisionTrace]:
        """Query historical decisions"""
        pass
    
    @abstractmethod
    async def query_executions(
        self,
        start_time: datetime,
        end_time: datetime,
        symbol: Optional[str] = None
    ) -> List[ExecutionTrace]:
        """Query historical executions"""
        pass
    
    @abstractmethod
    async def get_performance_history(
        self,
        lookback_cycles: int = 20
    ) -> Dict[str, Any]:
        """Get performance history"""
        pass

