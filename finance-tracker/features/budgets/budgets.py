import questionary
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, BarColumn, TextColumn, PercentageColumn
from datetime import datetime
import os

# Assuming TRANSACTIONS_FILE and _read_transactions are available from transactions feature
# For now, I'll duplicate _read_transactions for self-containment, but ideally it would be imported.
TRANSACTIONS_FILE = "database/transactions.txt"
BUDGETS_FILE = "database/budgets.txt"
console = Console()

EXPENSE_CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Health", "Other"]

def _read_transactions():
    """Reads transactions from the transactions file."""
    if not os.path.exists(TRANSACTIONS_FILE):
        return []
    transactions = []
    with open(TRANSACTIONS_FILE, "r") as f:
        for line in f:
            try:
                parts = line.strip().split("|")
                if len(parts) == 5:
                    transactions.append({
                        "date": datetime.strptime(parts[0], "%Y-%m-%d").date(),
                        "type": parts[1],
                        "category": parts[2],
                        "description": parts[3],
                        "amount_paisa": int(parts[4])
                    })
            except (ValueError, IndexError) as e:
                console.print(f"[bold red]Error reading transaction line: {line.strip()} - {e}[/bold red]")
                continue
    return transactions

def _read_budgets():
    """Reads budgets from the budgets file."""
    if not os.path.exists(BUDGETS_FILE):
        return {}
    budgets = {}
    with open(BUDGETS_FILE, "r") as f:
        for line in f:
            try:
                parts = line.strip().split("|")
                if len(parts) == 2:
                    category, amount_paisa = parts
                    budgets[category] = int(amount_paisa)
            except (ValueError, IndexError) as e:
                console.print(f"[bold red]Error reading budget line: {line.strip()} - {e}[/bold red]")
                continue
    return budgets

def _write_budgets(budgets):
    """Writes budgets to the budgets file."""
    with open(BUDGETS_FILE, "w") as f:
        for category, amount_paisa in budgets.items():
            f.write(f"{category}|{amount_paisa}\n")

def _validate_amount(amount_str):
    """Validates if the amount is a positive number and returns it in paisa."""
    try:
        amount = float(amount_str)
        if amount <= 0:
            console.print("[bold red]Amount must be a positive number.[/bold red]")
            return None
        return int(amount * 100) # Store as paisa
    except ValueError:
        console.print("[bold red]Invalid amount. Please enter a number.[/bold red]")
        return None

def set_budget():
    """Allows the user to set or update a monthly budget for a category."""
    console.print("\n[bold blue]Set Monthly Budget[/bold blue]")

    category = questionary.select(
        "Select category for budget:",
        choices=EXPENSE_CATEGORIES
    ).ask()

    if not category:
        console.print("[bold yellow]Budget setting cancelled.[/bold yellow]")
        return

    amount_paisa = None
    while amount_paisa is None:
        amount_str = questionary.text(f"Enter monthly budget amount for {category}:").ask()
        amount_paisa = _validate_amount(amount_str)
        if amount_paisa is None:
            continue
        if questionary.confirm(f"Confirm amount: Rs {amount_paisa / 100:.2f}?").ask() == False:
            amount_paisa = None # Ask again if not confirmed


    if amount_paisa is not None:
        budgets = _read_budgets()
        budgets[category] = amount_paisa
        _write_budgets(budgets)
        console.print(f"[bold green]Budget for {category} set to Rs {amount_paisa / 100:.2f} successfully![/bold green]")
    else:
        console.print("[bold yellow]Budget setting cancelled.[/bold yellow]")

def view_budgets():
    """Displays current budgets, spending, and utilization."""
    console.print("\n[bold blue]Viewing Budgets[/bold blue]")
    budgets = _read_budgets()
    transactions = _read_transactions()

    if not budgets:
        console.print("[bold yellow]No budgets set yet.[/bold yellow]")
        return

    current_month = datetime.now().month
    current_year = datetime.now().year

    # Calculate spent amounts for current month per category
    spent_by_category_paisa = {category: 0 for category in budgets.keys()}
    for t in transactions:
        if t["type"] == "expense" and t["date"].month == current_month and t["date"].year == current_year:
            if t["category"] in spent_by_category_paisa:
                spent_by_category_paisa[t["category"]] += t["amount_paisa"]

    table = Table(title=f"Monthly Budgets for {datetime.now().strftime('%B %Y')}")
    table.add_column("Category", style="cyan", no_wrap=True)
    table.add_column("Budget", justify="right")
    table.add_column("Spent", justify="right")
    table.add_column("Remaining", justify="right")
    table.add_column("Utilization", justify="left")
    table.add_column("Status", justify="left")

    total_monthly_budget_paisa = 0
    total_spent_paisa = 0
    over_budget_categories = []

    for category, budget_amount_paisa in budgets.items():
        spent_paisa = spent_by_category_paisa.get(category, 0)
        remaining_paisa = budget_amount_paisa - spent_paisa
        utilization_percentage = (spent_paisa / budget_amount_paisa * 100) if budget_amount_paisa > 0 else 0

        total_monthly_budget_paisa += budget_amount_paisa
        total_spent_paisa += spent_paisa

        status_style = "green"
        status_text = "OK"
        if utilization_percentage >= 100:
            status_style = "red"
            status_text = "OVER"
            over_budget_categories.append(category)
        elif utilization_percentage >= 70:
            status_style = "yellow"
            status_text = "WARNING"

        budget_display = f"Rs {budget_amount_paisa / 100:.2f}"
        spent_display = f"Rs {spent_paisa / 100:.2f}"
        remaining_display = f"Rs {remaining_paisa / 100:.2f}"
        
        # Progress bar
        with Progress(
            TextColumn("[progress.description]{task.description}"),
            BarColumn(bar_width=20),
            PercentageColumn(),
            console=console
        ) as progress:
            task = progress.add_task("", total=budget_amount_paisa)
            progress.update(task, completed=spent_paisa)
            utilization_bar = f"{progress.columns[1].render(progress.tasks[0])} {progress.columns[2].render(progress.tasks[0])}"
        
        table.add_row(
            category,
            budget_display,
            spent_display,
            f"[{'red' if remaining_paisa < 0 else 'green'}]{remaining_display}[/]",
            utilization_bar,
            f"[{status_style}]{status_text}[/]")
    
    console.print(table)

    # Overall Summary
    console.print("\n[bold blue]Overall Monthly Budget Summary[/bold blue]")
    overall_remaining_paisa = total_monthly_budget_paisa - total_spent_paisa
    overall_utilization_percentage = (total_spent_paisa / total_monthly_budget_paisa * 100) if total_monthly_budget_paisa > 0 else 0

    console.print(f"Total Monthly Budget: [bold yellow]Rs {total_monthly_budget_paisa / 100:.2f}[/bold yellow]")
    console.print(f"Total Spent This Month: [bold red]Rs {total_spent_paisa / 100:.2f}[/bold red]")
    console.print(f"Total Remaining: [{('red' if overall_remaining_paisa < 0 else 'green')}]Rs {overall_remaining_paisa / 100:.2f}[/]")
    console.print(f"Overall Utilization: {overall_utilization_percentage:.2f}%")

    if over_budget_categories:
        console.print("\n[bold red]Categories Over Budget:[/bold red]")
        for category in over_budget_categories:
            console.print(f"- {category}")
        console.print("[bold yellow]Recommendation: Consider adjusting your spending in these categories or revising your budget.[/bold yellow]")


def manage_budgets():
    """Main function to manage budgets, presenting a menu of options."""
    while True:
        choice = questionary.select(
            "Budget Management Menu:",
            choices=[
                "Set Budget",
                "View Budgets",
                "Go Back",
            ],
        ).ask()

        if choice == "Set Budget":
            set_budget()
        elif choice == "View Budgets":
            view_budgets()
        elif choice == "Go Back" or choice is None:
            break