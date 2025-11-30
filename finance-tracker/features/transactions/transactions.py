import questionary
from rich.console import Console
from rich.table import Table
from datetime import datetime, timedelta
import os

TRANSACTIONS_FILE = "database/transactions.txt"
console = Console()

EXPENSE_CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Health", "Other"]
INCOME_SOURCES = ["Salary", "Freelance", "Business", "Investment", "Gift", "Other"]

def _read_transactions():
    """Reads transactions from the transactions file."""
    if not os.path.exists(TRANSACTIONS_FILE):
        return []
    transactions = []
    with open(TRANSACTIONS_FILE, "r") as f:
        for line in f:
            try:
                parts = line.strip().split("|")
                # Expected format: date|type|category|description|amount_paisa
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

def _write_transactions(transactions):
    """Writes transactions to the transactions file."""
    # Sort transactions by date before writing
    transactions.sort(key=lambda x: x["date"], reverse=True)
    with open(TRANSACTIONS_FILE, "w") as f:
        for t in transactions:
            f.write(f"{t['date'].strftime('%Y-%m-%d')}|{t['type']}|{t['category']}|{t['description']}|{t['amount_paisa']}\n")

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

def _get_date_input():
    """Asks for a date, defaults to today, and validates format."""
    while True:
        date_str = questionary.text(
            "Enter date (YYYY-MM-DD, leave blank for today):",
            default=datetime.now().strftime("%Y-%m-%d")
        ).ask()
        try:
            return datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            console.print("[bold red]Invalid date format. Please use YYYY-MM-DD.[/bold red]")

def add_transaction(transaction_type):
    """Adds a new expense or income transaction."""
    console.print(f"\n[bold blue]Adding {transaction_type.capitalize()} Transaction[/bold blue]")

    amount_paisa = None
    while amount_paisa is None:
        amount_str = questionary.text("Enter amount:").ask()
        amount_paisa = _validate_amount(amount_str)
        if amount_paisa is None:
            continue
        if questionary.confirm(f"Confirm amount: Rs {amount_paisa / 100:.2f}?").ask() == False:
            amount_paisa = None # Ask again if not confirmed

    description = questionary.text("Enter description:").ask()
    if not description:
        description = "N/A"

    date = _get_date_input()

    category_list = EXPENSE_CATEGORIES if transaction_type == "expense" else INCOME_SOURCES
    category = questionary.select(
        f"Select {transaction_type} category:",
        choices=category_list
    ).ask()

    if not all([amount_paisa, category, description, date]):
        console.print("[bold yellow]Transaction cancelled.[/bold yellow]")
        return

    transactions = _read_transactions()
    transactions.append({
        "date": date,
        "type": transaction_type,
        "category": category,
        "description": description,
        "amount_paisa": amount_paisa
    })
    _write_transactions(transactions)
    console.print(f"[bold green]{transaction_type.capitalize()} added successfully![/bold green]")

def list_transactions():
    """Displays a list of transactions with filtering options."""
    console.print("\n[bold blue]Listing Transactions[/bold blue]")
    transactions = _read_transactions()

    if not transactions:
        console.print("[bold yellow]No transactions recorded yet.[/bold yellow]")
        return

    # Filtering options
    filter_choice = questionary.select(
        "Filter transactions:",
        choices=["All", "Last 7 Days", "Only Expenses", "Only Income", "Go Back"]
    ).ask()

    filtered_transactions = []
    if filter_choice == "Go Back" or filter_choice is None:
        return
    elif filter_choice == "Last 7 Days":
        seven_days_ago = datetime.now().date() - timedelta(days=7)
        filtered_transactions = [t for t in transactions if t["date"] >= seven_days_ago]
    elif filter_choice == "Only Expenses":
        filtered_transactions = [t for t in transactions if t["type"] == "expense"]
    elif filter_choice == "Only Income":
        filtered_transactions = [t for t in transactions if t["type"] == "income"]
    else: # All
        filtered_transactions = transactions

    if not filtered_transactions:
        console.print("[bold yellow]No transactions found matching your filter.[/bold yellow]")
        return

    table = Table(title="Your Transactions")
    table.add_column("Date", style="cyan", no_wrap=True)
    table.add_column("Type", style="magenta")
    table.add_column("Category", style="blue")
    table.add_column("Description", style="white")
    table.add_column("Amount", justify="right")

    for t in filtered_transactions:
        amount_display = f"Rs {t['amount_paisa'] / 100:.2f}"
        style = "red" if t["type"] == "expense" else "green"
        table.add_row(
            str(t["date"]),
            t["type"].capitalize(),
            t["category"],
            t["description"],
            f"[{style}]{amount_display}[/{style}]"
        )
    console.print(table)

def balance_command():
    """Displays total income, expenses, and current balance for the current month."""
    console.print("\n[bold blue]Current Month's Balance[/bold blue]")
    transactions = _read_transactions()

    current_month = datetime.now().month
    current_year = datetime.now().year

    total_income_paisa = 0
    total_expense_paisa = 0

    for t in transactions:
        if t["date"].month == current_month and t["date"].year == current_year:
            if t["type"] == "income":
                total_income_paisa += t["amount_paisa"]
            elif t["type"] == "expense":
                total_expense_paisa += t["amount_paisa"]

    balance_paisa = total_income_paisa - total_expense_paisa

    console.print(f"Total Income: [bold green]Rs {total_income_paisa / 100:.2f}[/bold green]")
    console.print(f"Total Expenses: [bold red]Rs {total_expense_paisa / 100:.2f}[/bold red]")
    
    balance_style = "green" if balance_paisa >= 0 else "red"
    console.print(f"Current Balance: [{balance_style}]Rs {balance_paisa / 100:.2f}[/{balance_style}]")


def manage_transactions():
    """Main function to manage transactions, presenting a menu of options."""
    while True:
        choice = questionary.select(
            "Transaction Management Menu:",
            choices=[
                "Add Expense",
                "Add Income",
                "List Transactions",
                "View Current Month's Balance",
                "Go Back",
            ],
        ).ask()

        if choice == "Add Expense":
            add_transaction("expense")
        elif choice == "Add Income":
            add_transaction("income")
        elif choice == "List Transactions":
            list_transactions()
        elif choice == "View Current Month's Balance":
            balance_command()
        elif choice == "Go Back" or choice is None:
            break