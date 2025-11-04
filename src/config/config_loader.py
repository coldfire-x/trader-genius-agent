"""Configuration loader with YAML support and environment variable substitution"""

import os
import re
from pathlib import Path
from typing import Any, Dict, Optional
import yaml
from .config_schema import Config


class ConfigLoader:
    """Load and manage configuration from various sources"""
    
    ENV_VAR_PATTERN = re.compile(r'\$\{([^}]+)\}')
    
    @classmethod
    def from_yaml(cls, config_path: str, env_file: Optional[str] = None) -> Config:
        """Load configuration from YAML file with environment variable substitution
        
        Args:
            config_path: Path to YAML configuration file
            env_file: Optional .env file path to load
            
        Returns:
            Config instance
            
        Raises:
            FileNotFoundError: If config file doesn't exist
            ValueError: If configuration is invalid
        """
        # Load environment from .env file if specified
        if env_file:
            cls._load_env_file(env_file)
        
        # Check if config file exists
        config_file = Path(config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        
        # Load YAML
        with open(config_file, 'r') as f:
            data = yaml.safe_load(f)
        
        if not data:
            raise ValueError(f"Empty configuration file: {config_path}")
        
        # Substitute environment variables
        data = cls._substitute_env_vars(data)
        
        # Create config
        config = Config(**data)
        
        # Validate
        config.validate_all()
        
        return config
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Config:
        """Load configuration from dictionary
        
        Args:
            data: Configuration dictionary
            
        Returns:
            Config instance
        """
        # Substitute environment variables
        data = cls._substitute_env_vars(data)
        
        # Create config
        config = Config(**data)
        
        # Validate
        config.validate_all()
        
        return config
    
    @classmethod
    def from_env(cls, prefix: str = "TRADER_") -> Config:
        """Load configuration from environment variables
        
        Args:
            prefix: Prefix for environment variables
            
        Returns:
            Config instance
        """
        data = cls._build_config_from_env(prefix)
        return Config(**data)
    
    @classmethod
    def _substitute_env_vars(cls, data: Any) -> Any:
        """Recursively substitute environment variables in data structure
        
        Args:
            data: Data to process (dict, list, or primitive)
            
        Returns:
            Data with environment variables substituted
        """
        if isinstance(data, dict):
            return {k: cls._substitute_env_vars(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [cls._substitute_env_vars(item) for item in data]
        elif isinstance(data, str):
            return cls._substitute_env_var_string(data)
        else:
            return data
    
    @classmethod
    def _substitute_env_var_string(cls, value: str) -> str:
        """Substitute environment variables in a string
        
        Format: ${VAR_NAME} or ${VAR_NAME:default_value}
        
        Args:
            value: String with potential environment variables
            
        Returns:
            String with environment variables substituted
        """
        def replacer(match):
            var_spec = match.group(1)
            
            # Check if there's a default value
            if ':' in var_spec:
                var_name, default = var_spec.split(':', 1)
                return os.getenv(var_name.strip(), default.strip())
            else:
                var_name = var_spec.strip()
                env_value = os.getenv(var_name)
                if env_value is None:
                    raise ValueError(
                        f"Environment variable '{var_name}' not found and no default provided"
                    )
                return env_value
        
        return cls.ENV_VAR_PATTERN.sub(replacer, value)
    
    @classmethod
    def _load_env_file(cls, env_file: str) -> None:
        """Load environment variables from .env file
        
        Args:
            env_file: Path to .env file
        """
        env_path = Path(env_file)
        if not env_path.exists():
            return
        
        with open(env_path, 'r') as f:
            for line in f:
                line = line.strip()
                
                # Skip comments and empty lines
                if not line or line.startswith('#'):
                    continue
                
                # Parse KEY=VALUE
                if '=' in line:
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip()
                    
                    # Remove quotes
                    if value.startswith('"') and value.endswith('"'):
                        value = value[1:-1]
                    elif value.startswith("'") and value.endswith("'"):
                        value = value[1:-1]
                    
                    # Only set if not already in environment
                    if key not in os.environ:
                        os.environ[key] = value
    
    @classmethod
    def _build_config_from_env(cls, prefix: str) -> Dict[str, Any]:
        """Build configuration dictionary from environment variables
        
        Args:
            prefix: Prefix for environment variables (e.g., "TRADER_")
            
        Returns:
            Configuration dictionary
        """
        config = {}
        
        # Get all environment variables with prefix
        for key, value in os.environ.items():
            if key.startswith(prefix):
                # Remove prefix and convert to lowercase
                config_key = key[len(prefix):].lower()
                
                # Convert nested keys (e.g., TRADER_AI_API_KEY -> ai.api_key)
                parts = config_key.split('_')
                
                # Build nested dictionary
                current = config
                for part in parts[:-1]:
                    if part not in current:
                        current[part] = {}
                    current = current[part]
                
                # Set value (try to parse as int/float/bool)
                final_key = parts[-1]
                current[final_key] = cls._parse_value(value)
        
        return config
    
    @staticmethod
    def _parse_value(value: str) -> Any:
        """Parse string value to appropriate type
        
        Args:
            value: String value
            
        Returns:
            Parsed value (int, float, bool, or str)
        """
        # Try boolean
        if value.lower() in ('true', 'yes', '1', 'on'):
            return True
        if value.lower() in ('false', 'no', '0', 'off'):
            return False
        
        # Try int
        try:
            return int(value)
        except ValueError:
            pass
        
        # Try float
        try:
            return float(value)
        except ValueError:
            pass
        
        # Return as string
        return value
    
    @staticmethod
    def save_to_yaml(config: Config, output_path: str) -> None:
        """Save configuration to YAML file
        
        Args:
            config: Config instance
            output_path: Output file path
        """
        # Convert to dict
        data = config.model_dump()
        
        # Save to YAML
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w') as f:
            yaml.dump(data, f, default_flow_style=False, sort_keys=False)

