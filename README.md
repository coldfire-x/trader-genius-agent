## Trader Genius Agent v2.0

AI‑powered crypto trading bot using agno (agent framework), DeepSeek (LLM), and OKX (exchange) with clean modular architecture.

### Features
- **AI agent via agno** with tools: market data, indicators, positions, risk, performance
- **OKX** market data and trading via CCXT (supports testnet)
- **Risk manager** with SL/TP, leverage, liquidity and margin limits
- **Tracing** to `traces/` (AI conversations, decisions, executions, performance)

---

### Quick Start

1) Install Python 3.11+

2) Install dependencies (choose one)

```bash
# Preferred: uv
curl -LsSf https://astral.sh/uv/install.sh | sh
cd /Users/xuepengfei/Codes/trader-genius-agent
uv sync

# Or: pip
python -m venv .venv && source .venv/bin/activate
pip install -e .
```

3) Create configuration

```bash
cp config.example.yaml config.yaml
```

Minimum required fields in `config.yaml`:

```yaml
ai:
  provider: deepseek
  api_key: ${DEEPSEEK_API_KEY}
  model: deepseek-chat

trading:
  exchange: okx
  api_key: ${OKX_API_KEY}
  secret_key: ${OKX_SECRET_KEY}
  passphrase: ${OKX_PASSPHRASE}
  testnet: true  # strongly recommended while testing

bot:
  scan_interval_minutes: 3

risk:
  max_positions: 3
  max_leverage: 5
  min_liquidity_usd: 15000000
```

4) Set environment variables (used by `${...}` in config)

```bash
# Option A: .env file (recommended)
cat > .env << 'EOF'
DEEPSEEK_API_KEY=your_deepseek_api_key
OKX_API_KEY=your_okx_api_key
OKX_SECRET_KEY=your_okx_secret_key
OKX_PASSPHRASE=your_okx_passphrase
EOF

# Option B: export in shell
export DEEPSEEK_API_KEY=your_deepseek_api_key
export OKX_API_KEY=your_okx_api_key
export OKX_SECRET_KEY=your_okx_secret_key
export OKX_PASSPHRASE=your_okx_passphrase
```

5) Run the bot

```bash
# Using uv
uv run python main.py

# Or with explicit config path
uv run python main.py /Users/xuepengfei/Codes/trader-genius-agent/config.yaml

# Using pip/venv
python main.py
```

On start, you’ll see a config summary (AI provider/model, exchange, interval, risk limits). The bot then runs in cycles: fetch data → compute indicators → gather account state → call AI (DeepSeek via agno) → validate risk → execute on OKX → log traces.

---

### Requirements
- Python 3.11+
- Accounts/API keys:
  - DeepSeek API key (for LLM via agno)
  - OKX API key/secret/passphrase (use testnet first)

Dependencies are declared in `pyproject.toml` (notable: `agno`, `openai` client, `httpx==0.27.2`, `ccxt`, `pydantic`, `pyyaml`, `rich`).

---

### Safety First (Important)
- Start with `trading.testnet: true` to avoid live funds risk
- Ensure `risk` settings fit your tolerance (SL/TP required by default)
- Monitor console output and the `traces/` folder during first runs

Before live trading:
- Test on testnet for at least a week
- Double‑check API keys and permissions
- Start with small sizes and low leverage

---

### Useful Commands
```bash
# Validate config loads
uv run python -c "from src.config import ConfigLoader; c=ConfigLoader.from_yaml('config.yaml'); print('OK', c.trading.exchange, c.ai.provider)"

# Quick market data smoke test
uv run python -c "import asyncio; from src.config import ConfigLoader; from src.market_data import MarketDataFactory; async def t(): c=ConfigLoader.from_yaml('config.yaml'); p=MarketDataFactory.create('okx', c.market_data.model_dump()); print('Fetching...'); await p.fetch_ticker('BTC/USDT:USDT'); await p.close(); print('Done'); asyncio.run(t())"
```

---

### Troubleshooting
- agno not found: `uv add agno openai httpx==0.27.2` (or `pip install agno openai httpx==0.27.2`)
- API key not found: check `.env` or exported variables match names in `config.yaml`
- Insufficient balance: ensure OKX testnet account has USDT
- Rate limits: increase `bot.scan_interval_minutes` or reduce symbols

---

### Project Structure (high‑level)
- `main.py`: entrypoint
- `src/bot/`: orchestration and terminal display
- `src/ai/`: agno‑based agent and tools
- `src/market_data/`: OKX market data via CCXT
- `src/trader/`: OKX trading via CCXT + risk manager + order DB
- `src/indicators/`: EMA/SMA/RSI/MACD/OBV/ATR
- `src/tracer/`: file‑based JSON logging under `traces/`
- `config.example.yaml`: full config template

---

### License
Proprietary. All rights reserved.

## Buy me a coffee

If you like this project, please consider buying me a coffee.

[![Buy me a coffee](./docs/images/bmc_qr.png)](buymeacoffee.com/pengphy)

