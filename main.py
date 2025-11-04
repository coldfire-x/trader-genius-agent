#!/usr/bin/env python3
"""
Trader Genius Agent v2.0 - AI-Powered Cryptocurrency Trading Bot
Main entry point
"""
import asyncio
import signal
import sys
from pathlib import Path

from src.config import ConfigLoader
from src.bot import TradingBot


def print_banner():
    """Print application banner"""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║            🤖 TRADER GENIUS AGENT v2.0 🚀                    ║
║                                                              ║
║         AI-Powered Cryptocurrency Trading System             ║
║           Clean Modular Architecture - Ready!                ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)


async def main_async():
    """Main async entry point"""
    print_banner()
    
    # Check for config file
    config_file = "config.yaml"
    if len(sys.argv) > 1:
        config_file = sys.argv[1]
    
    if not Path(config_file).exists():
        print(f"❌ Configuration file not found: {config_file}")
        print("\nPlease create config.yaml with your trading configuration.")
        print("See config.example.yaml for reference.")
        sys.exit(1)
    
    # Load configuration
    try:
        print(f"📋 Loading configuration from {config_file}...")
        config = ConfigLoader.from_yaml(config_file)
        print("✅ Configuration loaded successfully\n")
    except Exception as e:
        print(f"❌ Failed to load configuration: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    # Display configuration summary
    print("⚙️  Configuration Summary:")
    print(f"  • AI Provider: {config.ai.provider} / {config.ai.model}")
    print(f"  • Exchange: {config.trading.exchange}")
    print(f"  • Testnet: {config.trading.testnet}")
    print(f"  • Interval: {config.bot.scan_interval_minutes} minutes")
    print(f"  • Max Positions: {config.risk.max_positions}")
    print(f"  • Leverage: BTC/ETH {config.risk.btc_eth_leverage}x, Altcoins {config.risk.altcoin_leverage}x")
    print(f"  • Min Liquidity: ${config.risk.min_liquidity_usd:,.0f}")
    print()
    
    # Create and start bot
    bot = TradingBot(config)
    
    # Setup signal handlers for graceful shutdown
    def signal_handler(signum, frame):
        print("\n🛑 Received interrupt signal, stopping bot...")
        bot.is_running = False
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Start bot
    try:
        await bot.start()
    except KeyboardInterrupt:
        print("\n👋 Bot stopped by user")
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def main():
    """Main entry point"""
    try:
        asyncio.run(main_async())
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
