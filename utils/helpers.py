from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

console = Console()


def print_header(title: str):
    console.print(Panel(Text(title, style="bold white", justify="center"), style="blue", padding=(1, 4)))


def print_agent_start(agent_name: str):
    console.print(f"  [cyan]▶[/cyan] Running [bold]{agent_name}[/bold]...")


def print_agent_done(agent_name: str):
    console.print(f"  [green]✓[/green] [bold]{agent_name}[/bold] completed")


def print_orchestrator_decision(reason: str, next_agent: str):
    console.print(f"\n[yellow]🧠 Orchestrator[/yellow] → [bold blue]{next_agent}[/bold blue]  |  {reason}")


def print_final_summary(state: dict):
    console.print("\n")
    console.print(Panel("[bold green]Trip Plan Generated Successfully![/bold green]", style="green"))

    prefs = state.get("trip_preferences", {})
    budget = state.get("budget_summary", {})
    pdf = state.get("pdf_status", {})

    t = Table(title="Trip Summary", show_header=True, header_style="bold blue")
    t.add_column("Field", style="cyan")
    t.add_column("Value", style="white")
    t.add_row("Destination", prefs.get("destination", "—"))
    t.add_row("Dates", f"{prefs.get('start_date', '—')} → {prefs.get('end_date', '—')}")
    t.add_row("Travellers", str(prefs.get("num_travelers", "—")))
    t.add_row("Budget", f"₹{prefs.get('budget_inr', 0):,}")
    t.add_row("Est. Cost", f"₹{budget.get('total_estimated', 0):,.0f}")
    t.add_row("Within Budget", "✓ Yes" if budget.get("within_budget") else "✗ No")
    t.add_row("PDF", pdf.get("file_name", "—"))
    console.print(t)

    if pdf.get("generated"):
        console.print(f"\n[bold green]📄 PDF saved to:[/bold green] {pdf.get('file_path')}")
