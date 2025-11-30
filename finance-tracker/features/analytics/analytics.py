import questionary
from rich.console import Console

def view_analytics():
    """Function to view analytics."""
    console = Console()
    console.print("\n[bold blue]Viewing Analytics...[/bold blue]")
    # Placeholder for analytics logic
    choice = questionary.select(
        "What would you like to view?",
        choices=["Expense Breakdown", "Income vs. Expense", "Budget vs. Actuals", "Go Back"],
    ).ask()

    if choice == "Go Back" or choice is None:
        return
    else:
        console.print(f"You selected: {choice}")
