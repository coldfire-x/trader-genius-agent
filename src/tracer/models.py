"""Trace data models"""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import List, Dict, Any, Optional


@dataclass
class MarketDataTrace:
    """Market data trace record"""
    timestamp: datetime
    symbol: str
    timeframe: str
    data: Dict[str, Any]
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            "timestamp": self.timestamp.isoformat(),
            "symbol": self.symbol,
            "timeframe": self.timeframe,
            "data": self.data
        }


@dataclass
class AIConversationTrace:
    """AI conversation trace record"""
    timestamp: datetime
    cycle_number: int
    prompt: str
    response: str
    tool_calls: List[Dict[str, Any]]
    duration_ms: int
    tokens_used: int
    model: str
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            "timestamp": self.timestamp.isoformat(),
            "cycle_number": self.cycle_number,
            "prompt": self.prompt,
            "response": self.response,
            "tool_calls": self.tool_calls,
            "duration_ms": self.duration_ms,
            "tokens_used": self.tokens_used,
            "model": self.model
        }


@dataclass
class DecisionTrace:
    """Trading decision trace record"""
    timestamp: datetime
    cycle_number: int
    decisions: List[Dict[str, Any]]
    chain_of_thought: str
    context: Dict[str, Any]
    validation_results: List[str]
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            "timestamp": self.timestamp.isoformat(),
            "cycle_number": self.cycle_number,
            "decisions": self.decisions,
            "chain_of_thought": self.chain_of_thought,
            "context": self.context,
            "validation_results": self.validation_results
        }


@dataclass
class ExecutionTrace:
    """Trade execution trace record"""
    timestamp: datetime
    cycle_number: int
    order: Dict[str, Any]
    result: Dict[str, Any]
    decision: Dict[str, Any]
    latency_ms: int
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            "timestamp": self.timestamp.isoformat(),
            "cycle_number": self.cycle_number,
            "order": self.order,
            "result": self.result,
            "decision": self.decision,
            "latency_ms": self.latency_ms
        }


@dataclass
class PerformanceTrace:
    """Performance metrics trace record"""
    timestamp: datetime
    cycle_number: int
    metrics: Dict[str, Any]
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            "timestamp": self.timestamp.isoformat(),
            "cycle_number": self.cycle_number,
            "metrics": self.metrics
        }

