import questionary
from rich.console import Console
from datetime import datetime, date, timedelta
from collections import defaultdict

# Import functions from other features
from features.transactions.transactions import _read_transactions, EXPENSE_CATEGORIES, INCOME_SOURCES, _calculate_total_income_expense
from features.budgets.budgets import _read_budgets
from features.analytics.analytics import _get_transactions_for_month, financial_health_score, spending_analysis, income_analysis, savings_analysis, _calculate_total_income_expense as analytics_calculate_total_income_expense # Import necessary analytics functions and rename to avoid conflict

console = Console()

def daily_financial_check():
    """Provides a daily financial overview including spending, budget, and alerts."""
    console.print("\n[bold blue]📊 Daily Financial Check[/bold blue]")
    today = datetime.now().date()
    all_transactions = _read_transactions()
    budgets = _read_budgets()

    console.print(f"\n[bold yellow]Date: {today.strftime('%b %d, %Y')}[/bold yellow]")

    # Today's Spending
    today_spending_paisa = sum(t["amount_paisa"] for t in all_transactions if t["type"] == "expense" and t["date"] == today)
    console.print(f"Today's Spending: [red]Rs {today_spending_paisa / 100:.2f}[/red]")

    # Daily Budget & Remaining
    current_month = today.month
    current_year = today.year
    total_monthly_budget_paisa = sum(budgets.values())
    
    # Calculate days in current month
    if current_month == 12:
        days_in_month = (date(current_year + 1, 1, 1) - date(current_year, current_month, 1)).days
    else:
        days_in_month = (date(current_year, current_month + 1, 1) - date(current_year, current_month, 1)).days
    
    daily_budget_paisa = (total_monthly_budget_paisa / days_in_month) if days_in_month > 0 else 0
    
    console.print(f"Average Daily Budget: [green]Rs {daily_budget_paisa / 100:.2f}[/green]")
    
    daily_remaining_paisa = daily_budget_paisa - today_spending_paisa
    status_emoji = "✅" if daily_remaining_paisa >= 0 else "❌"
    console.print(f"Daily Remaining: [{('green' if daily_remaining_paisa >= 0 else 'red')}]Rs {daily_remaining_paisa / 100:.2f}[/] {status_emoji}")

    # Alerts (simple integration)
    console.print("\n[bold yellow]⚠️ Alerts:[/bold yellow]")
    current_month_transactions = _get_transactions_for_month(all_transactions, current_month, current_year)
    spent_by_category_paisa = defaultdict(int)
    for t in current_month_transactions:
        if t["type"] == "expense":
            spent_by_category_paisa[t["category"]] += t["amount_paisa"]

    has_alerts = False
    for category, budget_amount_paisa in budgets.items():
        spent_paisa = spent_by_category_paisa.get(category, 0)
        utilization_percentage = (spent_paisa / budget_amount_paisa * 100) if budget_amount_paisa > 0 else 0
        if utilization_percentage >= 80:
            console.print(f"• [red]{category} category at {utilization_percentage:.0f}% of budget (Rs {spent_paisa/100:.2f} / Rs {budget_amount_paisa/100:.2f})[/red]")
            has_alerts = True
    
    # Large transaction alert (simple: > 20% of current month's average daily income, or a fixed amount)
    _, total_expense_current_month = analytics_calculate_total_income_expense(current_month_transactions)
    if total_monthly_budget_paisa > 0:
        large_transaction_threshold = total_monthly_budget_paisa * 0.05 # 5% of total monthly budget
        for t in all_transactions:
            if t["type"] == "expense" and t["date"] == today and t["amount_paisa"] > large_transaction_threshold:
                console.print(f"• [red]Large transaction detected: Rs {t['amount_paisa']/100:.2f} ({t['category']})[/red]")
                has_alerts = True

    if not has_alerts:
        console.print("[green]No immediate alerts.[/green]")

    # Quick Tip
    console.print("\n[bold cyan]💡 Quick Tip:[/bold cyan] Review your upcoming bills and plan your spending accordingly for the rest of the week!")

def get_smart_recommendations():
    """Generates intelligent recommendations based on financial data."""
    console.print("\n[bold blue]✨ Smart Recommendations[/bold blue]")
    all_transactions = _read_transactions()
    budgets = _read_budgets()
    today = datetime.now().date()
    current_month_transactions = _get_transactions_for_month(all_transactions, today.month, today.year)
    
    total_income_current_month, total_expense_current_month = analytics_calculate_total_income_expense(current_month_transactions)
    monthly_savings = total_income_current_month - total_expense_current_month
    savings_rate = (monthly_savings / total_income_current_month * 100) if total_income_current_month > 0 else 0

    console.print("\n[bold yellow]Here are some personalized recommendations:[/bold yellow]")

    # Recommendation 1: Low Savings Rate
    if savings_rate < 15: # Threshold for low savings
        console.print("- [cyan]Your savings rate is a bit low ({:.2f}%). Try to aim for at least 15-20% of your income. Consider setting a small, achievable savings goal.[/cyan]".format(savings_rate))
    elif savings_rate >= 20:
        console.print("- [green]Great job with your savings rate! Consider increasing your savings goal or exploring investment options.[/green]")

    # Recommendation 2: Overspending Categories
    if budgets:
        spent_by_category_paisa = defaultdict(int)
        for t in current_month_transactions:
            if t["type"] == "expense":
                spent_by_category_paisa[t["category"]] += t["amount_paisa"]
        
        over_budget_categories = []
        for category, budget_amount_paisa in budgets.items():
            spent_paisa = spent_by_category_paisa.get(category, 0)
            if spent_paisa > budget_amount_paisa * 1.05: # 5% leeway
                over_budget_categories.append(category)
        
        if over_budget_categories:
            console.print("- [cyan]You are over budget in categories like {}. Review your spending in these areas and look for opportunities to cut back.[/cyan]".format(", ".join(over_budget_categories)))
        elif not budgets:
            console.print("- [cyan]You don't have any budgets set. Setting budgets can help you control your spending and achieve financial goals.[/cyan]")

    # Recommendation 3: Spending Trend (simple comparison with last month)
    first_day_current_month = today.replace(day=1)
    last_month_date = first_day_current_month - timedelta(days=1)
    last_month_transactions = _get_transactions_for_month(all_transactions, last_month_date.month, last_month_date.year)
    
    _, total_expense_last_month = analytics_calculate_total_income_expense(last_month_transactions)
    if total_expense_last_month > 0:
        if total_expense_current_month > total_expense_last_month * 1.1: # Increased by more than 10%
            console.print("- [cyan]Your spending this month is significantly higher than last month. Take a moment to understand why and adjust if necessary.[/cyan]")
        elif total_expense_current_month < total_expense_last_month * 0.9: # Decreased by more than 10%
            console.print("- [green]Great job! Your spending is lower this month compared to last. Keep up the good work![/green]")

    # Recommendation 4: Income vs Expenses
    if total_income_current_month > total_expense_current_month * 1.2: # Significantly more income than expense
        console.print("- [green]Your income significantly exceeds your expenses. Consider increasing your investments or building a larger emergency fund.[/green]")
    elif total_expense_current_month >= total_income_current_month:
        console.print("- [red]Your expenses are currently equal to or exceeding your income. This is a critical area for improvement. Focus on reducing expenses or increasing income.[/red]")

    # General tips if no budgets are set
    if not budgets:
        console.print("- [cyan]Consider setting up budgets for your expense categories. This can help you track your spending and avoid overspending.[/cyan]")

# Placeholder functions for future expansion
def daily_financial_check():
    """Provides a daily financial overview including spending, budget, and alerts."""
    console.print("\n[bold blue]📊 Daily Financial Check[/bold blue]")
    today = datetime.now().date()
    all_transactions = _read_transactions()
    budgets = _read_budgets()

    console.print(f"\n[bold yellow]Date: {today.strftime('%b %d, %Y')}[/bold yellow]")

    # Today's Spending
    today_spending_paisa = sum(t["amount_paisa"] for t in all_transactions if t["type"] == "expense" and t["date"] == today)
    console.print(f"Today's Spending: [red]Rs {today_spending_paisa / 100:.2f}[/red]")

    # Daily Budget & Remaining
    current_month = today.month
    current_year = today.year
    total_monthly_budget_paisa = sum(budgets.values())
    
    # Calculate days in current month
    if current_month == 12:
        days_in_month = (date(current_year + 1, 1, 1) - date(current_year, current_month, 1)).days
    else:
        days_in_month = (date(current_year, current_month + 1, 1) - date(current_year, current_month, 1)).days
    
    daily_budget_paisa = (total_monthly_budget_paisa / days_in_month) if days_in_month > 0 else 0
    
    console.print(f"Average Daily Budget: [green]Rs {daily_budget_paisa / 100:.2f}[/green]")
    
    daily_remaining_paisa = daily_budget_paisa - today_spending_paisa
    status_emoji = "✅" if daily_remaining_paisa >= 0 else "❌"
    console.print(f"Daily Remaining: [{('green' if daily_remaining_paisa >= 0 else 'red')}]Rs {daily_remaining_paisa / 100:.2f}[/] {status_emoji}")

    # Alerts (simple integration)
    console.print("\n[bold yellow]⚠️ Alerts:[/bold yellow]")
    current_month_transactions = _get_transactions_for_month(all_transactions, current_month, current_year)
    spent_by_category_paisa = defaultdict(int)
    for t in current_month_transactions:
        if t["type"] == "expense":
            spent_by_category_paisa[t["category"]] += t["amount_paisa"]

    has_alerts = False
    for category, budget_amount_paisa in budgets.items():
        spent_paisa = spent_by_category_paisa.get(category, 0)
        utilization_percentage = (spent_paisa / budget_amount_paisa * 100) if budget_amount_paisa > 0 else 0
        if utilization_percentage >= 80:
            console.print(f"• [red]{category} category at {utilization_percentage:.0f}% of budget (Rs {spent_paisa/100:.2f} / Rs {budget_amount_paisa/100:.2f})[/red]")
            has_alerts = True
    
    # Large transaction alert (simple: > 20% of current month's average daily income, or a fixed amount)
    _, total_expense_current_month = analytics_calculate_total_income_expense(current_month_transactions)
    if total_monthly_budget_paisa > 0:
        large_transaction_threshold = total_monthly_budget_paisa * 0.05 # 5% of total monthly budget
        for t in all_transactions:
            if t["type"] == "expense" and t["date"] == today and t["amount_paisa"] > large_transaction_threshold:
                console.print(f"• [red]Large transaction detected: Rs {t['amount_paisa']/100:.2f} ({t['category']})[/red]")
                has_alerts = True

    if not has_alerts:
        console.print("[green]No immediate alerts.[/green]")

    # Quick Tip
    console.print("\n[bold cyan]💡 Quick Tip:[/bold cyan] Review your upcoming bills and plan your spending accordingly for the rest of the week!")

def spending_alerts_system():
    console.print("\n[bold yellow]Spending Alerts System: (Feature not yet implemented)[/bold yellow]")

def savings_opportunities():
    console.print("\n[bold yellow]Savings Opportunities: (Feature not yet implemented)[/bold yellow]")

def track_goals():
    console.print("\n[bold yellow]Financial Goals Tracking: (Feature not yet implemented)[/bold yellow]")


def run_smart_assistant():
    """Main function for the Smart Financial Assistant."""
    console.print("\n[bold green]Welcome to your Smart Financial Assistant![/bold green]")

    while True:
        choice = questionary.select(
            "How can I help you today?",
            choices=[
                "Daily Financial Check",
                "Get Smart Recommendations",
                "Analyze Spending",
                "Analyze Income",
                "Review Budgets",
                "Spending Alerts (Planned)",
                "Savings Opportunities (Planned)",
                "Financial Goals (Planned)",
                "Go Back",
            ],
        ).ask()

        if choice == "Daily Financial Check":
            daily_financial_check()
        elif choice == "Get Smart Recommendations":
            get_smart_recommendations()
        elif choice == "Analyze Spending":
            spending_analysis() # Using the existing analytics function for now
        elif choice == "Analyze Income":
            income_analysis() # Using the existing analytics function for now
        elif choice == "Review Budgets":
            from features.budgets.budgets import view_budgets # Local import to avoid circular dependency
            view_budgets()
        elif choice == "Spending Alerts (Planned)":
            spending_alerts_system()
        elif choice == "Savings Opportunities (Planned)":
            savings_opportunities()
        elif choice == "Financial Goals (Planned)":
            track_goals()
        elif choice == "Go Back" or choice is None:
            break