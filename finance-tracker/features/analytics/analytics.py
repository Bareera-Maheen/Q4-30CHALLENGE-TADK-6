import questionary
from rich.console import Console
from rich.table import Table
from rich.text import Text
from datetime import datetime, timedelta
import os
from collections import defaultdict
from dateutil.relativedelta import relativedelta # For calculating past months easily

# --- File Paths ---
TRANSACTIONS_FILE = "database/transactions.txt"
BUDGETS_FILE = "database/budgets.txt"
console = Console()

# --- Categories (duplicated for self-containment, ideally imported) ---
EXPENSE_CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Health", "Other"]
INCOME_SOURCES = ["Salary", "Freelance", "Business", "Investment", "Gift", "Other"]

# --- Helper Functions (Duplicated from transactions/budgets for self-containment) ---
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
                # console.print(f"[bold red]Error reading transaction line: {line.strip()} - {e}[/bold red]")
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
                # console.print(f"[bold red]Error reading budget line: {line.strip()} - {e}[/bold red]")
                continue
    return budgets

def _get_transactions_for_month(transactions, month, year):
    """Filters transactions for a specific month and year."""
    return [t for t in transactions if t["date"].month == month and t["date"].year == year]

def _calculate_total_income_expense(transactions_in_month):
    """Calculates total income and expense for a given list of transactions."""
    total_income_paisa = sum(t["amount_paisa"] for t in transactions_in_month if t["type"] == "income")
    total_expense_paisa = sum(t["amount_paisa"] for t in transactions_in_month if t["type"] == "expense")
    return total_income_paisa, total_expense_paisa

def _draw_pie_chart(data, title):
    """Draws a simple ASCII pie chart."""
    total = sum(data.values())
    if total == 0:
        console.print(f"\n[bold blue]{title}[/bold blue]")
        console.print("[yellow]No data to display pie chart.[/yellow]")
        return

    console.print(f"\n[bold blue]{title}[/bold blue]")
    sorted_data = sorted(data.items(), key=lambda item: item[1], reverse=True)

    max_bar_length = 20
    for category, amount in sorted_data:
        percentage = (amount / total) * 100
        bar_length = int((percentage / 100) * max_bar_length)
        bar = "█" * bar_length
        console.print(f"{category:<12} {bar:<{max_bar_length}} {percentage:6.2f}%")

# --- Analytics Features ---

def spending_analysis():
    """Performs and displays spending analysis."""
    console.print("\n[bold blue]Spending Analysis[/bold blue]")
    all_transactions = _read_transactions()
    today = datetime.now().date()
    current_month_transactions = _get_transactions_for_month(all_transactions, today.month, today.year)

    if not current_month_transactions:
        console.print("[yellow]No spending data for the current month.[/yellow]")
        return

    # Breakdown by category
    spending_by_category = defaultdict(int)
    for t in current_month_transactions:
        if t["type"] == "expense":
            spending_by_category[t["category"]] += t["amount_paisa"]
    
    _draw_pie_chart(spending_by_category, "Spending by Category (Current Month)")

    # Top 3 spending categories
    sorted_spending = sorted(spending_by_category.items(), key=lambda item: item[1], reverse=True)
    console.print("\n[bold blue]Top 3 Spending Categories:[/bold blue]")
    for i, (category, amount) in enumerate(sorted_spending[:3]):
        console.print(f"{i+1}. {category}: Rs {amount / 100:.2f}")

    # Average daily expense
    current_month_days = today.day
    total_expense_current_month = sum(spending_by_category.values())
    avg_daily_expense = (total_expense_current_month / current_month_days) if current_month_days > 0 else 0
    console.print(f"\n[bold blue]Average Daily Expense (Current Month):[/bold blue] Rs {avg_daily_expense / 100:.2f}")

    # Comparison with last month
    first_day_current_month = today.replace(day=1)
    last_month_date = first_day_current_month - timedelta(days=1)
    last_month_transactions = _get_transactions_for_month(all_transactions, last_month_date.month, last_month_date.year)
    
    _, total_expense_last_month = _calculate_total_income_expense(last_month_transactions)

    if total_expense_last_month > 0:
        change_percent = ((total_expense_current_month - total_expense_last_month) / total_expense_last_month) * 100
        if change_percent > 0:
            console.print(f"[bold red]Spending is up {change_percent:.2f}% compared to last month.[/bold red]")
        else:
            console.print(f"[bold green]Spending is down {-change_percent:.2f}% compared to last month.[/bold green]")
    else:
        console.print("[yellow]No spending data for last month to compare.[/yellow]")

def income_analysis():
    """Performs and displays income analysis."""
    console.print("\n[bold blue]Income Analysis[/bold blue]")
    all_transactions = _read_transactions()
    today = datetime.now().date()
    current_month_transactions = _get_transactions_for_month(all_transactions, today.month, today.year)

    if not current_month_transactions:
        console.print("[yellow]No income data for the current month.[/yellow]")
        return

    # Income by source
    income_by_source = defaultdict(int)
    for t in current_month_transactions:
        if t["type"] == "income":
            income_by_source[t["category"]] += t["amount_paisa"]
    
    table = Table(title="Income by Source (Current Month)")
    table.add_column("Source", style="cyan")
    table.add_column("Amount", justify="right")
    total_income_current_month = 0
    for source, amount in income_by_source.items():
        table.add_row(source, f"Rs {amount / 100:.2f}")
        total_income_current_month += amount
    console.print(table)
    console.print(f"[bold green]Total Income This Month: Rs {total_income_current_month / 100:.2f}[/bold green]")

    # Comparison with last month
    first_day_current_month = today.replace(day=1)
    last_month_date = first_day_current_month - timedelta(days=1)
    last_month_transactions = _get_transactions_for_month(all_transactions, last_month_date.month, last_month_date.year)
    
    total_income_last_month, _ = _calculate_total_income_expense(last_month_transactions)

    if total_income_last_month > 0:
        change_percent = ((total_income_current_month - total_income_last_month) / total_income_last_month) * 100
        if change_percent > 0:
            console.print(f"[bold green]Income is up {change_percent:.2f}% compared to last month.[/bold green]")
        else:
            console.print(f"[bold red]Income is down {-change_percent:.2f}% compared to last month.[/bold red]")
    else:
        console.print("[yellow]No income data for last month to compare.[/yellow]")

def savings_analysis():
    """Performs and displays savings analysis."""
    console.print("\n[bold blue]Savings Analysis[/bold blue]")
    all_transactions = _read_transactions()
    today = datetime.now().date()

    # Current month
    current_month_transactions = _get_transactions_for_month(all_transactions, today.month, today.year)
    total_income_current_month, total_expense_current_month = _calculate_total_income_expense(current_month_transactions)
    
    monthly_savings_current = total_income_current_month - total_expense_current_month
    savings_rate_current = (monthly_savings_current / total_income_current_month * 100) if total_income_current_month > 0 else 0

    console.print(f"[bold blue]Current Month Savings (Rs {today.strftime('%B %Y')}):[/bold blue]")
    console.print(f"Monthly Savings: Rs {monthly_savings_current / 100:.2f}")
    console.print(f"Savings Rate: {savings_rate_current:.2f}%")

    # Savings trend (last 3 months)
    console.print("\n[bold blue]Savings Trend (Last 3 Months):[/bold blue]")
    savings_trend_data = []
    for i in range(3):
        target_date = today - relativedelta(months=i)
        month_transactions = _get_transactions_for_month(all_transactions, target_date.month, target_date.year)
        income, expense = _calculate_total_income_expense(month_transactions)
        savings = income - expense
        savings_trend_data.append(f"{target_date.strftime('%b %Y')}: Rs {savings / 100:.2f}")
    
    for data_point in reversed(savings_trend_data): # Show oldest first
        console.print(data_point)

    # Savings goals progress (placeholder)
    console.print("\n[bold yellow]Savings Goal Progress: (Feature to set goals not yet implemented)[/bold yellow]")


def financial_health_score():
    """Calculates and displays the financial health score."""
    console.print("\n[bold blue]Financial Health Score[/bold blue]")
    all_transactions = _read_transactions()
    budgets = _read_budgets()
    today = datetime.now().date()
    current_month_transactions = _get_transactions_for_month(all_transactions, today.month, today.year)

    score = 0
    score_breakdown = []

    # 1. Savings Rate (30 points)
    total_income_current_month, total_expense_current_month = _calculate_total_income_expense(current_month_transactions)
    monthly_savings = total_income_current_month - total_expense_current_month
    savings_rate = (monthly_savings / total_income_current_month * 100) if total_income_current_month > 0 else 0

    savings_score = 0
    if savings_rate >= 20: savings_score = 30
    elif savings_rate >= 10: savings_score = 20
    elif savings_rate >= 0: savings_score = 10
    score += savings_score
    score_breakdown.append(f"Savings Rate ({savings_rate:.2f}%): {savings_score} points")

    # 2. Budget Adherence (25 points)
    budget_adherence_score = 0
    if budgets:
        spent_by_category = defaultdict(int)
        for t in current_month_transactions:
            if t["type"] == "expense":
                spent_by_category[t["category"]] += t["amount_paisa"]

        over_budget_count = 0
        total_budgeted_paisa = 0
        total_spent_in_budgeted_categories = 0

        for category, budget_amount_paisa in budgets.items():
            spent_paisa = spent_by_category.get(category, 0)
            total_budgeted_paisa += budget_amount_paisa
            total_spent_in_budgeted_categories += spent_paisa
            if spent_paisa > budget_amount_paisa:
                over_budget_count += 1
        
        if total_budgeted_paisa > 0:
            overall_budget_utilization = (total_spent_in_budgeted_categories / total_budgeted_paisa) * 100
            if overall_budget_utilization <= 80: budget_adherence_score = 25
            elif overall_budget_utilization <= 100: budget_adherence_score = 15
            else: budget_adherence_score = 5
        
    score += budget_adherence_score
    score_breakdown.append(f"Budget Adherence: {budget_adherence_score} points ({over_budget_count} categories over budget)")


    # 3. Income vs Expenses (25 points)
    income_expense_score = 0
    if total_income_current_month > total_expense_current_month:
        income_expense_score = 25
    elif total_income_current_month == total_expense_current_month:
        income_expense_score = 10
    else:
        income_expense_score = 5
    score += income_expense_score
    score_breakdown.append(f"Income vs Expenses: {income_expense_score} points (Net: Rs {(total_income_current_month - total_expense_current_month) / 100:.2f})")

    # 4. Debt Management (20 points) - Placeholder
    debt_management_score = 0 # No debt tracking feature yet
    score += debt_management_score
    score_breakdown.append("Debt Management: 0 points (Feature not yet implemented)")

    console.print(f"\n[bold green]Overall Financial Health Score: {score}/100[/bold green]")
    console.print("\n[bold blue]Score Breakdown:[/bold blue]")
    for item in score_breakdown:
        console.print(f"- {item}")

    console.print("\n[bold blue]Recommendations:[/bold blue]")
    if savings_rate < 10:
        console.print("- Try to increase your savings rate. Even small consistent savings can make a big difference.")
    if budget_adherence_score < 15:
        console.print("- Review your budget and spending habits. Identify areas where you can cut back or reallocate funds.")
    if total_income_current_month < total_expense_current_month:
        console.print("- Your expenses currently exceed your income. Focus on increasing income or significantly reducing expenses.")
    if score < 50:
        console.print("- Your financial health score indicates areas for improvement. Consider seeking financial advice.")
    else:
        console.print("- Good job! Keep tracking your finances to maintain a healthy financial standing.")


def generate_comprehensive_report():
    """Generates a comprehensive financial report."""
    console.print("\n[bold blue]Generating Comprehensive Monthly Report...[/bold blue]")
    # This would call all individual analysis functions and aggregate their output.
    # For now, it will simply call them sequentially.

    spending_analysis()
    income_analysis()
    savings_analysis()
    financial_health_score()

    console.print("\n[bold green]Report generation complete![/bold green]")

def view_analytics():
    """Main function to view analytics, presenting a menu of options."""
    while True:
        choice = questionary.select(
            "Analytics Menu:",
            choices=[
                "Spending Analysis",
                "Income Analysis",
                "Savings Analysis",
                "Financial Health Score",
                "Generate Comprehensive Report",
                "Go Back",
            ],
        ).ask()

        if choice == "Spending Analysis":
            spending_analysis()
        elif choice == "Income Analysis":
            income_analysis()
        elif choice == "Savings Analysis":
            savings_analysis()
        elif choice == "Financial Health Score":
            financial_health_score()
        elif choice == "Generate Comprehensive Report":
            generate_comprehensive_report()
        elif choice == "Go Back" or choice is None:
            break