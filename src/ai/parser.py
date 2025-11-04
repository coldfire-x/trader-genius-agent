"""Response parser for AI trading decisions"""

import json
import re
from typing import List, Tuple
from ..trader.models import Decision, ActionType


class ResponseParser:
    """Parse AI responses into structured decisions"""
    
    @staticmethod
    def parse_decision(response: str) -> Tuple[str, List[Decision]]:
        """
        Parse AI response into Chain of Thought and decisions
        
        Args:
            response: Raw AI response text
            
        Returns:
            Tuple of (chain_of_thought, list_of_decisions)
        """
        # Extract chain of thought (everything before JSON)
        json_start = response.find("[")
        if json_start == -1:
            # No JSON found, treat whole response as CoT with no decisions
            return response.strip(), []
        
        cot_trace = response[:json_start].strip()
        
        # Extract JSON array
        json_end = ResponseParser._find_matching_bracket(response, json_start)
        if json_end == -1:
            return cot_trace, []
        
        json_str = response[json_start:json_end+1]
        
        # Clean JSON (remove code blocks)
        json_str = json_str.replace("```json", "").replace("```", "").strip()
        
        # Parse JSON
        try:
            decisions_data = json.loads(json_str)
            decisions = []
            
            for d in decisions_data:
                action_str = d.get("action", "wait")
                try:
                    action = ActionType(action_str)
                except ValueError:
                    print(f"⚠️  Unknown action: {action_str}, defaulting to WAIT")
                    action = ActionType.WAIT
                
                decision = Decision(
                    symbol=d.get("symbol", ""),
                    action=action,
                    position_size_usd=ResponseParser._safe_float(d.get("position_size_usd", 0)),
                    leverage=ResponseParser._safe_int(d.get("leverage", 0)),
                    stop_loss=ResponseParser._safe_float(d.get("stop_loss", 0)),
                    take_profit=ResponseParser._safe_float(d.get("take_profit", 0)),
                    confidence=ResponseParser._safe_float(d.get("confidence", 0)),
                    risk_usd=ResponseParser._safe_float(d.get("risk_usd", 0)),
                    reasoning=d.get("reasoning", "")
                )
                decisions.append(decision)
            
            return cot_trace, decisions
            
        except json.JSONDecodeError as e:
            print(f"❌ Failed to parse JSON: {e}")
            print(f"JSON string: {json_str[:200]}...")
            return cot_trace, []
    
    @staticmethod
    def _find_matching_bracket(s: str, start: int) -> int:
        """Find matching closing bracket for array"""
        if start >= len(s) or s[start] != '[':
            return -1
        
        depth = 0
        for i in range(start, len(s)):
            if s[i] == '[':
                depth += 1
            elif s[i] == ']':
                depth -= 1
                if depth == 0:
                    return i
        
        return -1
    
    @staticmethod
    def _safe_float(value, default=0.0):
        """Safely convert value to float"""
        if value is None:
            return default
        try:
            return float(value)
        except (ValueError, TypeError):
            return default
    
    @staticmethod
    def _safe_int(value, default=0):
        """Safely convert value to int"""
        if value is None:
            return default
        try:
            return int(value)
        except (ValueError, TypeError):
            return default

