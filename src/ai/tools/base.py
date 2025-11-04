"""Base tool interface for AI agent"""

from typing import Dict, Any, Callable
from abc import ABC, abstractmethod


class AgentTool(ABC):
    """Base class for all agent tools"""
    
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
    
    @abstractmethod
    async def execute(self, **kwargs) -> Dict[str, Any]:
        """
        Execute the tool with given parameters
        
        Returns:
            Result dictionary
        """
        pass
    
    def to_agno_tool(self) -> Callable:
        """
        Convert to agno-compatible tool function
        
        Returns:
            Async function with proper signature for agno
        """
        async def tool_function(**kw):
            """Auto-generated tool function"""
            # Handle parameters passed by agno
            # Agno may pass {'kw': {...}} or {'kwargs': {...}} or direct params
            if 'kw' in kw and isinstance(kw['kw'], dict):
                params = kw['kw']
            elif 'kwargs' in kw and isinstance(kw['kwargs'], dict):
                params = kw['kwargs']
            else:
                params = kw
            return await self.execute(**params)
        
        # Set function metadata for agno
        tool_function.__name__ = self.name
        tool_function.__doc__ = self.description
        
        return tool_function

