import questionary
from rich.console import Console

from features.transactions.transactions import manage_transactions
from features.budgets.budgets import manage_budgets
from features.analytics.analytics import view_analytics
from features.smart_financial_assistant.smart_financial_assistant import run_smart_assistant
from features.data_management.data_management import manage_data


def main():
    """Main function to run the Personal Finance Tracker CLI."""
    console = Console()
    console.print("[bold green]Welcome to your Personal Finance Tracker![/bold green]")

    while True:
        choice = questionary.select(
            "What would you like to do?",
            choices=[
                "Manage Transactions",
                "Manage Budgets",
                "View Analytics",
                "Smart Financial Assistant",
                "Data Management",
                "Exit",
            ],
        ).ask()

        if choice == "Manage Transactions":
            manage_transactions()
        elif choice == "Manage Budgets":
            manage_budgets()
        elif choice == "View Analytics":
            view_analytics()
        elif choice == "Smart Financial Assistant":
            run_smart_assistant()
        elif choice == "Data Management":
            manage_data()
        elif choice == "Exit" or choice is None:
            console.print("[bold green]Goodbye![/bold green]")
            break


if __name__ == "__main__":
    main()