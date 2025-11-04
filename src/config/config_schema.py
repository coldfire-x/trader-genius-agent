"""Configuration schema using Pydantic for type-safe configuration management"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator
from pathlib import Path


class MarketDataConfig(BaseModel):
    """Market data configuration"""
    default_provider: str = Field(default="okx", description="Default market data provider")
    default_timeframes: List[str] = Field(default=["3m", "4h"], description="Default timeframes")
    cache_ttl: int = Field(default=60, description="Cache TTL in seconds")
    cache_enabled: bool = Field(default=False, description="Enable caching")
    rate_limit: int = Field(default=10, description="Rate limit per second")
    testnet: bool = Field(default=False, description="Use testnet")


class IndicatorsConfig(BaseModel):
    """Indicators configuration"""
    indicators: List[Dict[str, Any]] = Field(
        default=[
            {"name": "ema", "period": 20},
            {"name": "ema", "period": 50},
            {"name": "sma", "period": 20},
            {"name": "rsi", "period": 14},
            {"name": "macd", "fast": 12, "slow": 26, "signal": 9},
            {"name": "obv"},
            {"name": "atr", "period": 14}
        ],
        description="List of indicator configurations"
    )


class TradingConfig(BaseModel):
    """Trading exchange configuration"""
    exchange: str = Field(default="okx", description="Exchange name")
    api_key: str = Field(default="", description="API key")
    secret_key: str = Field(default="", description="Secret key")
    passphrase: str = Field(default="", description="Passphrase (OKX only)")
    testnet: bool = Field(default=False, description="Use testnet")
    order_types: List[str] = Field(
        default=["market", "limit", "stop_market"],
        description="Supported order types"
    )


class RiskConfig(BaseModel):
    """Risk management configuration"""
    max_positions: int = Field(default=3, description="Maximum concurrent positions")
    max_leverage: int = Field(default=5, description="Maximum leverage")
    btc_eth_leverage: int = Field(default=5, description="BTC/ETH leverage")
    altcoin_leverage: int = Field(default=5, description="Altcoin leverage")
    max_position_size_pct: float = Field(default=1.5, description="Max position size as % of equity")
    min_risk_reward_ratio: float = Field(default=2.0, description="Minimum risk/reward ratio")
    max_margin_usage_pct: float = Field(default=90.0, description="Maximum margin usage %")
    min_liquidity_usd: float = Field(default=15_000_000, description="Minimum liquidity in USD")
    stop_loss_required: bool = Field(default=True, description="Stop loss required")
    take_profit_required: bool = Field(default=True, description="Take profit required")

    @field_validator("max_margin_usage_pct")
    @classmethod
    def validate_margin_pct(cls, v: float) -> float:
        """Validate margin usage percentage"""
        if not 0 < v <= 100:
            raise ValueError("max_margin_usage_pct must be between 0 and 100")
        return v


class AIConfig(BaseModel):
    """AI agent configuration"""
    provider: str = Field(default="deepseek", description="AI provider")
    api_key: str = Field(default="", description="API key")
    model: str = Field(default="deepseek-chat", description="Model name")
    temperature: float = Field(default=0.5, description="Temperature")
    max_tokens: int = Field(default=4000, description="Max tokens")
    enable_tools: bool = Field(default=True, description="Enable tool usage")
    enable_memory: bool = Field(default=True, description="Enable conversation memory")
    max_retries: int = Field(default=3, description="Max retry attempts")
    base_url: Optional[str] = Field(default=None, description="Custom base URL")
    debug_mode: bool = Field(default=False, description="Enable debug mode for detailed logs")

    @field_validator("temperature")
    @classmethod
    def validate_temperature(cls, v: float) -> float:
        """Validate temperature"""
        if not 0 <= v <= 2:
            raise ValueError("temperature must be between 0 and 2")
        return v


class PromptsConfig(BaseModel):
    """Prompts configuration"""
    template_dir: str = Field(default="src/prompts/templates", description="Template directory")
    system_prompt: str = Field(default="trading_system.txt", description="System prompt template")
    include_performance: bool = Field(default=True, description="Include performance feedback")
    include_risk_rules: bool = Field(default=True, description="Include risk rules")
    max_prompt_length: int = Field(default=100000, description="Maximum prompt length")


class TracerConfig(BaseModel):
    """Tracer configuration"""
    enabled: bool = Field(default=True, description="Enable tracing")
    storage_backend: str = Field(default="file", description="Storage backend (file/sqlite/postgres)")
    base_path: str = Field(default="traces", description="Base path for traces")
    log_market_data: bool = Field(default=True, description="Log market data")
    log_ai_conversations: bool = Field(default=True, description="Log AI conversations")
    log_decisions: bool = Field(default=True, description="Log decisions")
    log_executions: bool = Field(default=True, description="Log executions")
    retention_days: int = Field(default=90, description="Retention period in days")
    rotation_policy: str = Field(default="daily", description="Rotation policy")
    export_formats: List[str] = Field(default=["json"], description="Export formats")


class BotConfig(BaseModel):
    """Bot runtime configuration"""
    scan_interval_minutes: int = Field(default=3, description="Scan interval in minutes")
    running_mode: str = Field(default="automatic", description="Running mode (automatic/manual/paper)")
    initial_balance: float = Field(default=0.0, description="Initial balance (0 = use current)")
    enable_performance_tracking: bool = Field(default=True, description="Enable performance tracking")
    enable_learning: bool = Field(default=True, description="Enable learning from history")

    @field_validator("running_mode")
    @classmethod
    def validate_running_mode(cls, v: str) -> str:
        """Validate running mode"""
        if v not in ["automatic", "manual", "paper"]:
            raise ValueError("running_mode must be 'automatic', 'manual', or 'paper'")
        return v


class SymbolsConfig(BaseModel):
    """Symbols configuration"""
    use_ai500: bool = Field(default=False, description="Use AI500 symbols")
    use_oi_top: bool = Field(default=False, description="Use OI top symbols")
    ai500_url: str = Field(default="", description="AI500 API URL")
    oi_top_url: str = Field(default="", description="OI Top API URL")
    default_symbols: List[str] = Field(
        default=[
            "BTC/USDT:USDT",
            "ETH/USDT:USDT",
            "SOL/USDT:USDT",
            "BNB/USDT:USDT",
            "XRP/USDT:USDT"
        ],
        description="Default trading symbols"
    )


class PerformanceConfig(BaseModel):
    """Performance tracking configuration"""
    lookback_cycles: int = Field(default=20, description="Lookback cycles for performance")
    skip_after_losses: int = Field(default=3, description="Skip symbol after N consecutive losses")
    min_symbol_win_rate: float = Field(default=0.3, description="Minimum symbol win rate")
    calculate_sharpe: bool = Field(default=True, description="Calculate Sharpe ratio")

    @field_validator("min_symbol_win_rate")
    @classmethod
    def validate_win_rate(cls, v: float) -> float:
        """Validate win rate"""
        if not 0 <= v <= 1:
            raise ValueError("min_symbol_win_rate must be between 0 and 1")
        return v


class TraderConfigItem(BaseModel):
    """Single trader configuration for competition mode"""
    name: str = Field(..., description="Trader name")
    ai: AIConfig = Field(..., description="AI configuration")
    account: Dict[str, Any] = Field(default_factory=dict, description="Account specific settings")


class CompetitionConfig(BaseModel):
    """Competition mode configuration"""
    enabled: bool = Field(default=False, description="Enable competition mode")
    traders: List[TraderConfigItem] = Field(default_factory=list, description="List of traders")


class Config(BaseModel):
    """Main configuration container"""
    market_data: MarketDataConfig = Field(default_factory=MarketDataConfig)
    indicators: IndicatorsConfig = Field(default_factory=IndicatorsConfig)
    trading: TradingConfig = Field(default_factory=TradingConfig)
    risk: RiskConfig = Field(default_factory=RiskConfig)
    ai: AIConfig = Field(default_factory=AIConfig)
    prompts: PromptsConfig = Field(default_factory=PromptsConfig)
    tracer: TracerConfig = Field(default_factory=TracerConfig)
    bot: BotConfig = Field(default_factory=BotConfig)
    symbols: SymbolsConfig = Field(default_factory=SymbolsConfig)
    performance: PerformanceConfig = Field(default_factory=PerformanceConfig)
    competition: CompetitionConfig = Field(default_factory=CompetitionConfig)

    def validate_all(self) -> None:
        """Validate entire configuration"""
        # Check API keys
        if not self.trading.testnet:
            if not self.trading.api_key or not self.trading.secret_key:
                raise ValueError("Trading API keys are required for live trading")
        
        if not self.ai.api_key:
            raise ValueError("AI API key is required")
        
        # Validate paths
        if self.prompts.template_dir:
            template_path = Path(self.prompts.template_dir)
            if not template_path.exists():
                raise ValueError(f"Template directory does not exist: {template_path}")
        
        # Validate risk parameters
        if self.risk.max_positions < 1:
            raise ValueError("max_positions must be at least 1")
        
        if self.risk.min_risk_reward_ratio < 1.0:
            raise ValueError("min_risk_reward_ratio must be at least 1.0")

    class Config:
        """Pydantic configuration"""
        validate_assignment = True
        extra = "allow"

