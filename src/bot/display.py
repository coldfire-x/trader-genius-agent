"""Terminal display formatting using rich tables"""

from typing import List, Dict, Any
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from datetime import datetime

from ..trader.models import Balance, Position


class TerminalDisplay:
    """Format terminal output with rich tables"""
    
    def __init__(self):
        """Initialize terminal display"""
        self.console = Console()
    
    def print_account_balance(self, balance: Balance, initial_balance: float = None):
        """Display account balance as a table
        
        Args:
            balance: Account balance data
            initial_balance: Initial balance for P&L calculation
        """
        table = Table(title="💰 Account Balance", show_header=True, header_style="bold cyan")
        
        table.add_column("Metric", style="cyan", width=20)
        table.add_column("Value", justify="right", style="yellow", width=20)
        table.add_column("Status", justify="center", width=10)
        
        # Total equity
        table.add_row(
            "Total Equity",
            f"${balance.total_equity:,.2f}",
            "💎"
        )
        
        # Available balance
        table.add_row(
            "Available Cash",
            f"${balance.available_balance:,.2f}",
            "💵"
        )
        
        # Initial balance if provided
        if initial_balance and initial_balance > 0:
            table.add_row(
                "Initial Balance",
                f"${initial_balance:,.2f}",
                "📊"
            )
        
        # P&L
        pnl_pct = balance.get_profit_loss_pct()
        pnl_emoji = "🟢" if pnl_pct >= 0 else "🔴"
        pnl_style = "green" if pnl_pct >= 0 else "red"
        
        pnl_row = table.add_row(
            "Total P&L",
            f"${balance.total_pnl:,.2f} ({pnl_pct:+.2f}%)",
            pnl_emoji
        )
        
        # Unrealized P&L
        if balance.unrealized_pnl:
            unrealized_emoji = "🟢" if balance.unrealized_pnl >= 0 else "🔴"
            table.add_row(
                "Unrealized P&L",
                f"${balance.unrealized_pnl:,.2f}",
                unrealized_emoji
            )
        
        # Realized P&L
        if balance.realized_pnl:
            realized_emoji = "🟢" if balance.realized_pnl >= 0 else "🔴"
            table.add_row(
                "Realized P&L",
                f"${balance.realized_pnl:,.2f}",
                realized_emoji
            )
        
        # Margin used
        if hasattr(balance, 'margin_used') and balance.margin_used:
            margin_pct = (balance.margin_used / balance.total_equity * 100) if balance.total_equity > 0 else 0
            margin_emoji = "🟢" if margin_pct < 50 else "🟡" if margin_pct < 80 else "🔴"
            table.add_row(
                "Margin Used",
                f"${balance.margin_used:,.2f} ({margin_pct:.1f}%)",
                margin_emoji
            )
        
        self.console.print(table)
    
    def print_positions(self, positions: List[Position]):
        """Display current positions as a table
        
        Args:
            positions: List of current positions
        """
        if not positions:
            self.console.print("\n📊 [yellow]No open positions[/yellow]\n")
            return
        
        table = Table(
            title=f"📊 Open Positions ({len(positions)})",
            show_header=True,
            header_style="bold cyan"
        )
        
        table.add_column("Symbol", style="cyan", width=15)
        table.add_column("Side", justify="center", width=10)
        table.add_column("Size", justify="right", width=12)
        table.add_column("Entry", justify="right", width=12)
        table.add_column("Current", justify="right", width=12)
        table.add_column("Liq. Price", justify="right", width=12)
        table.add_column("P&L", justify="right", width=15)
        table.add_column("Leverage", justify="center", width=8)
        
        for pos in positions:
            # Determine side styling
            side_text = pos.side.upper()
            side_style = "green" if pos.side.lower() == "long" else "red"
            side_emoji = "📈" if pos.side.lower() == "long" else "📉"
            
            # PnL styling
            pnl = pos.unrealized_pnl or 0
            pnl_emoji = "🟢" if pnl >= 0 else "🔴"
            pnl_style = "green" if pnl >= 0 else "red"
            pnl_sign = "+" if pnl >= 0 else ""
            
            # Calculate P&L percentage
            entry_value = pos.quantity * pos.entry_price
            pnl_pct = (pnl / entry_value * 100) if entry_value > 0 else 0
            
            table.add_row(
                pos.symbol.split('/')[0],  # Just show coin name
                f"[{side_style}]{side_text} {side_emoji}[/{side_style}]",
                f"{pos.quantity:.4f}",
                f"${pos.entry_price:,.2f}",
                f"${pos.current_price:,.2f}",
                f"${pos.liquidation_price:,.2f}" if pos.liquidation_price else "N/A",
                f"[{pnl_style}]{pnl_sign}${pnl:,.2f}\n({pnl_sign}{pnl_pct:.2f}%) {pnl_emoji}[/{pnl_style}]",
                f"{pos.leverage}x"
            )
        
        self.console.print(table)
    
    def print_performance(self, performance: Dict[str, Any]):
        """Display performance metrics as a table
        
        Args:
            performance: Performance metrics dictionary
        """
        if not performance or performance.get('total_trades', 0) == 0:
            self.console.print("\n📈 [yellow]No trading history yet[/yellow]\n")
            return
        
        table = Table(
            title="📈 Performance Metrics",
            show_header=True,
            header_style="bold cyan"
        )
        
        table.add_column("Metric", style="cyan", width=25)
        table.add_column("Value", justify="right", style="yellow", width=20)
        table.add_column("Rating", justify="center", width=10)
        
        # Total trades
        table.add_row(
            "Total Trades",
            str(performance.get('total_trades', 0)),
            "📊"
        )
        
        # Win rate
        win_rate = performance.get('win_rate', 0) * 100
        win_emoji = "🟢" if win_rate >= 50 else "🟡" if win_rate >= 40 else "🔴"
        table.add_row(
            "Win Rate",
            f"{win_rate:.1f}%",
            win_emoji
        )
        
        # Profit factor
        if 'profit_factor' in performance:
            pf = performance['profit_factor']
            pf_emoji = "🟢" if pf >= 2 else "🟡" if pf >= 1.5 else "🔴"
            table.add_row(
                "Profit Factor",
                f"{pf:.2f}",
                pf_emoji
            )
        
        # Sharpe ratio
        sharpe = performance.get('sharpe_ratio', 0)
        sharpe_emoji = "🟢" if sharpe >= 2 else "🟡" if sharpe >= 1 else "🔴"
        table.add_row(
            "Sharpe Ratio",
            f"{sharpe:.2f}",
            sharpe_emoji
        )
        
        # Best/worst symbols
        if 'best_symbol' in performance:
            table.add_row(
                "Best Symbol",
                performance['best_symbol'],
                "🌟"
            )
        
        if 'worst_symbol' in performance:
            table.add_row(
                "Worst Symbol",
                performance['worst_symbol'],
                "⚠️"
            )
        
        self.console.print(table)
    
    def print_decisions(self, decisions: List[Any], title: str = "🤖 AI Decisions"):
        """Display AI decisions as a table
        
        Args:
            decisions: List of decisions
            title: Table title
        """
        if not decisions:
            self.console.print(f"\n{title}: [yellow]No decisions made[/yellow]\n")
            return
        
        table = Table(
            title=title,
            show_header=True,
            header_style="bold cyan"
        )
        
        table.add_column("Symbol", style="cyan", width=12)
        table.add_column("Action", justify="center", width=12)
        table.add_column("Details", width=30)
        table.add_column("Confidence", justify="right", width=12)
        table.add_column("Reasoning", width=40)
        
        for decision in decisions:
            action = decision.action.value if hasattr(decision.action, 'value') else str(decision.action)
            
            # Action styling
            action_style = "green" if "long" in action else "red" if "short" in action else "yellow"
            action_emoji = "📈" if "long" in action else "📉" if "short" in action else "⏸️"
            
            # Build details string
            details = []
            if hasattr(decision, 'position_size_usd') and decision.position_size_usd:
                details.append(f"${decision.position_size_usd:,.0f}")
            if hasattr(decision, 'leverage') and decision.leverage:
                details.append(f"{decision.leverage}x")
            if hasattr(decision, 'stop_loss') and decision.stop_loss:
                details.append(f"SL: ${decision.stop_loss:,.2f}")
            if hasattr(decision, 'take_profit') and decision.take_profit:
                details.append(f"TP: ${decision.take_profit:,.2f}")
            
            details_str = "\n".join(details) if details else "-"
            
            # Confidence
            confidence = getattr(decision, 'confidence', None)
            conf_str = f"{confidence}%" if confidence else "-"
            conf_emoji = "🟢" if confidence and confidence >= 80 else "🟡" if confidence and confidence >= 60 else "🔴" if confidence else "⚪"
            
            # Reasoning (truncate if too long)
            reasoning = getattr(decision, 'reasoning', 'N/A')
            reasoning = reasoning[:80] + "..." if len(reasoning) > 80 else reasoning
            
            table.add_row(
                decision.symbol.split('/')[0],
                f"[{action_style}]{action.upper()} {action_emoji}[/{action_style}]",
                details_str,
                f"{conf_str} {conf_emoji}",
                reasoning
            )
        
        self.console.print(table)
    
    def print_execution_results(self, results: List[Any]):
        """Display execution results as a table
        
        Args:
            results: List of execution results
        """
        if not results:
            return
        
        table = Table(
            title="⚡ Execution Results",
            show_header=True,
            header_style="bold cyan"
        )
        
        table.add_column("Symbol", style="cyan", width=12)
        table.add_column("Status", justify="center", width=10)
        table.add_column("Message", width=50)
        table.add_column("Order ID", width=20)
        
        for result in results:
            status_emoji = "✅" if result.success else "❌"
            status_style = "green" if result.success else "red"
            status_text = "SUCCESS" if result.success else "FAILED"
            
            order_id = getattr(result, 'order_id', 'N/A')
            symbol = getattr(result, 'symbol', 'N/A')
            message = getattr(result, 'message', 'N/A')
            
            table.add_row(
                symbol.split('/')[0] if '/' in symbol else symbol,
                f"[{status_style}]{status_emoji} {status_text}[/{status_style}]",
                message,
                str(order_id)
            )
        
        self.console.print(table)
    
    def print_cycle_header(self, cycle_number: int, runtime_minutes: int):
        """Print cycle header
        
        Args:
            cycle_number: Current cycle number
            runtime_minutes: Runtime in minutes
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        header_text = f"🔄 Trading Cycle #{cycle_number} | Runtime: {runtime_minutes} min | {timestamp}"
        
        panel = Panel(
            Text(header_text, justify="center", style="bold white"),
            style="bold blue",
            border_style="blue"
        )
        
        self.console.print("\n")
        self.console.print(panel)
    
    def print_separator(self):
        """Print a separator line"""
        self.console.print("\n" + "─" * 100 + "\n")
    
    def print_step(self, step_number: int, step_name: str):
        """Print step header
        
        Args:
            step_number: Step number
            step_name: Step name
        """
        emoji = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"][step_number - 1] if step_number <= 10 else "➡️"
        self.console.print(f"\n{emoji}  [bold cyan]{step_name}[/bold cyan]")
    
    def print_cot(self, cot_trace: str, max_length: int = 500):
        """Print chain of thought
        
        Args:
            cot_trace: Chain of thought text
            max_length: Maximum length to display
        """
        truncated = cot_trace[:max_length] + "..." if len(cot_trace) > max_length else cot_trace
        
        panel = Panel(
            Text(truncated, style="italic white"),
            title="💭 Chain of Thought",
            border_style="magenta",
            padding=(1, 2)
        )
        
        self.console.print(panel)
    
    def print_success(self, message: str):
        """Print success message
        
        Args:
            message: Success message
        """
        self.console.print(f"✅ [green]{message}[/green]")
    
    def print_warning(self, message: str):
        """Print warning message
        
        Args:
            message: Warning message
        """
        self.console.print(f"⚠️  [yellow]{message}[/yellow]")
    
    def print_error(self, message: str):
        """Print error message
        
        Args:
            message: Error message
        """
        self.console.print(f"❌ [red]{message}[/red]")
    
    def print_info(self, message: str):
        """Print info message
        
        Args:
            message: Info message
        """
        self.console.print(f"ℹ️  [blue]{message}[/blue]")

