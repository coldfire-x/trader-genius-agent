"""Factory for creating tracers"""

from typing import Dict, Any, List
from .base import Tracer
from .file_tracer import FileTracer


class TracerFactory:
    """Factory for creating tracer instances"""
    
    # Registry of available tracers
    _tracers = {
        "file": FileTracer,
        # Future tracers:
        # "sqlite": SQLiteTracer,
        # "postgres": PostgreSQLTracer,
    }
    
    @classmethod
    def create(
        cls,
        backend: str,
        config: Dict[str, Any]
    ) -> Tracer:
        """Create tracer instance
        
        Args:
            backend: Backend name ("file", "sqlite", "postgres")
            config: Tracer configuration
            
        Returns:
            Tracer instance
            
        Raises:
            ValueError: If backend is not supported
        """
        backend_lower = backend.lower()
        
        if backend_lower not in cls._tracers:
            raise ValueError(
                f"Unsupported tracer backend: {backend}. "
                f"Supported backends: {', '.join(cls.supported_backends())}"
            )
        
        tracer_class = cls._tracers[backend_lower]
        return tracer_class(config)
    
    @classmethod
    def supported_backends(cls) -> List[str]:
        """Get list of supported backends
        
        Returns:
            List of backend names
        """
        return list(cls._tracers.keys())
    
    @classmethod
    def register_tracer(
        cls,
        name: str,
        tracer_class: type
    ) -> None:
        """Register a new tracer (for extensions)
        
        Args:
            name: Tracer backend name
            tracer_class: Tracer class (must inherit from Tracer)
        """
        if not issubclass(tracer_class, Tracer):
            raise ValueError("Tracer class must inherit from Tracer")
        
        cls._tracers[name.lower()] = tracer_class
        print(f"✅ Registered tracer backend: {name}")

