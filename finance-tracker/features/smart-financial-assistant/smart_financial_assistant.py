import questionary
from rich.console import Console
from datetime import datetime

# Import functions from other features
from features.transactions.transactions import _read_transactions, EXPENSE_CATEGORIES, INCOME_SOURCES, _calculate_total_income_expense
from features.budgets.budgets import _read_budgets
from features.analytics.analytics import _get_transactions_for_month, financial_health_score, spending_analysis, income_analysis, savings_analysis # Import necessary analytics functions

console = Console()

def get_financial_advice():
    """Provides financial advice based on existing analytics."""
    console.print("\n[bold blue]Financial Advice[/bold blue]")
    financial_health_score() # This function already prints advice

    # Additional advice based on budgets
    budgets = _read_budgets()
    if budgets:
        all_transactions = _read_transactions()
        today = datetime.now().date()
        current_month_transactions = _get_transactions_for_month(all_transactions, today.month, today.year)
        
        spent_by_category_paisa = {category: 0 for category in budgets.keys()}
        for t in current_month_transactions:
            if t["type"] == "expense":
                if t["category"] in spent_by_category_paisa:
                    spent_by_category_paisa[t["category"]] += t["amount_paisa"]

        over_budget_categories = []
        for category, budget_amount_paisa in budgets.items():
            spent_paisa = spent_by_category_paisa.get(category, 0)
            if spent_paisa > budget_amount_paisa:
                over_budget_categories.append(category)
        
        if over_budget_categories:
            console.print("\n[bold yellow]Attention: You are over budget in the following categories:[/bold yellow]")
            for category in over_budget_categories:
                console.print(f"- {category}")
            console.print("[bold yellow]Consider reviewing your spending in these areas.[/bold yellow]")
    else:
        console.print("[yellow]Set up some budgets to get more specific advice![/yellow]")

def query_spending():
    """Allows user to query specific spending information."""
    console.print("\n[bold blue]Query Spending[/bold blue]")
    
    spending_analysis() # Show overall spending analysis first

    # Example: Ask for spending in a specific category
    category_choice = questionary.select(
        "Would you like to see spending for a specific category?",
        choices=["Yes", "No"]
    ).ask()

    if category_choice == "Yes":
        category = questionary.select("Select a category:", choices=EXPENSE_CATEGORIES).ask()
        if category:
            all_transactions = _read_transactions()
            today = datetime.now().date()
            current_month_transactions = _get_transactions_for_month(all_transactions, today.month, today.year)
            
            category_spending = sum(t["amount_paisa"] for t in current_month_transactions if t["type"] == "expense" and t["category"] == category)
            console.print(f"\n[bold green]You have spent Rs {category_spending / 100:.2f} on {category} this month.[/bold green]")
        else:
            console.print("[yellow]Category selection cancelled.[/yellow]")

def query_income():
    """Allows user to query specific income information."""
    console.print("\n[bold blue]Query Income[/bold blue]")
    
    income_analysis() # Show overall income analysis first

    # Example: Ask for income from a specific source
    source_choice = questionary.select(
        "Would you like to see income from a specific source?",
        choices=["Yes", "No"]
    ).ask()

    if source_choice == "Yes":
        source = questionary.select("Select an income source:", choices=INCOME_SOURCES).ask()
        if source:
            all_transactions = _read_transactions()
            today = datetime.now().date()
            current_month_transactions = _get_transactions_for_month(all_transactions, today.month, today.year)
            
            source_income = sum(t["amount_paisa"] for t in current_month_transactions if t["type"] == "income" and t["category"] == source)
            console.print(f"\n[bold green]You have earned Rs {source_income / 100:.2f} from {source} this month.[/bold green]")
        else:
            console.print("[yellow]Source selection cancelled.[/yellow]")

def review_budgets_assistant():
    """Provides budget review from an assistant's perspective."""
    console.print("\n[bold blue]Budget Review[/bold blue]")
    from features.budgets.budgets import view_budgets # Import here to avoid circular dependency with _read_transactions if both imported each other

    view_budgets() # Use the existing view_budgets for detailed breakdown
    console.print("\n[bold green]Review your budget performance above. Keep an eye on categories marked 'WARNING' or 'OVER'.[/bold green]")


def run_smart_assistant():
    """Main function for the Smart Financial Assistant."""
    console.print("\n[bold green]Welcome to your Smart Financial Assistant![/bold green]")

    while True:
        choice = questionary.select(
            "How can I help you today?",
            choices=[
                "Get Financial Advice",
                "Analyze Spending",
                "Analyze Income",
                "Review Budgets",
                "Go Back",
            ],
        ).ask()

        if choice == "Get Financial Advice":
            get_financial_advice()
        elif choice == "Analyze Spending":
            query_spending()
        elif choice == "Analyze Income":
            query_income()
        elif choice == "Review Budgets":
            review_budgets_assistant()
        elif choice == "Go Back" or choice is None:
            break
