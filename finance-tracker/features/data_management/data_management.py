import questionary
from rich.console import Console
from rich.prompt import Prompt
from datetime import datetime
import os
import csv
import json

# Assuming TRANSACTIONS_FILE and BUDGETS_FILE are available from other features
TRANSACTIONS_FILE = "database/transactions.txt"
BUDGETS_FILE = "database/budgets.txt"
BACKUP_DIR = "database/backups"

console = Console()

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
            except (ValueError, IndexError):
                continue
    return transactions

def _write_transactions(transactions):
    """Writes transactions to the transactions file."""
    # Sort transactions by date before writing
    transactions.sort(key=lambda x: x["date"], reverse=True)
    with open(TRANSACTIONS_FILE, "w") as f:
        for t in transactions:
            f.write(f"{t['date'].strftime('%Y-%m-%d')}|{t['type']}|{t['category']}|{t['description']}|{t['amount_paisa']}\n")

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
            except (ValueError, IndexError):
                continue
    return budgets

def _write_budgets(budgets):
    """Writes budgets to the budgets file."""
    with open(BUDGETS_FILE, "w") as f:
        for category, amount_paisa in budgets.items():
            f.write(f"{category}|{amount_paisa}\n")

# --- Data Management Functions ---

def export_data():
    """Exports transaction and/or budget data to CSV or JSON."""
    console.print("\n[bold blue]Export Data[/bold blue]")

    data_type = questionary.select(
        "What data would you like to export?",
        choices=["Transactions", "Budgets", "All"]
    ).ask()

    if data_type is None:
        console.print("[yellow]Export cancelled.[/yellow]")
        return

    export_format = questionary.select(
        "Select export format:",
        choices=["CSV", "JSON"]
    ).ask()

    if export_format is None:
        console.print("[yellow]Export cancelled.[/yellow]")
        return

    filename = Prompt.ask("Enter filename (e.g., my_data)", default="exported_data")
    if not filename:
        console.print("[yellow]Export cancelled. Filename cannot be empty.[/yellow]")
        return

    output_file = f"{filename}.{export_format.lower()}"

    data_to_export = {}
    if data_type == "Transactions" or data_type == "All":
        transactions = _read_transactions()
        data_to_export["transactions"] = [{
            "date": t["date"].strftime("%Y-%m-%d"),
            "type": t["type"],
            "category": t["category"],
            "description": t["description"],
            "amount": t["amount_paisa"] / 100
        } for t in transactions]

    if data_type == "Budgets" or data_type == "All":
        budgets = _read_budgets()
        data_to_export["budgets"] = [{
            "category": k,
            "amount": v / 100
        } for k, v in budgets.items()]

    try:
        with open(output_file, "w", newline="") as f:
            if export_format == "CSV":
                if "transactions" in data_to_export:
                    writer = csv.DictWriter(f, fieldnames=["date", "type", "category", "description", "amount"])
                    writer.writeheader()
                    writer.writerows(data_to_export["transactions"])
                if "budgets" in data_to_export:
                    if "transactions" in data_to_export: # Add separator if both
                        f.write("\n")
                    writer = csv.DictWriter(f, fieldnames=["category", "amount"])
                    writer.writeheader()
                    writer.writerows(data_to_export["budgets"])
            elif export_format == "JSON":
                json.dump(data_to_export, f, indent=4)
        console.print(f"[bold green]Data successfully exported to {output_file}[/bold green]")
    except IOError as e:
        console.print(f"[bold red]Error exporting data: {e}[/bold red]")


def import_data():
    """Imports transaction and/or budget data from CSV or JSON."""
    console.print("\n[bold blue]Import Data[/bold blue]")

    input_file = Prompt.ask("Enter path to import file (e.g., my_data.csv)")
    if not input_file:
        console.print("[yellow]Import cancelled. File path cannot be empty.[/yellow]")
        return
    
    if not os.path.exists(input_file):
        console.print("[bold red]Error: File not found.[/bold red]")
        return

    file_extension = input_file.split(".")[-1].lower()
    if file_extension not in ["csv", "json"]:
        console.print("[bold red]Error: Unsupported file format. Only CSV and JSON are supported.[/bold red]")
        return

    imported_transactions = []
    imported_budgets = {}

    try:
        with open(input_file, "r", newline="") as f:
            if file_extension == "csv":
                # Assuming transactions and budgets might be in separate sections or files
                # For simplicity, we'll try to detect headers
                reader = csv.reader(f)
                header = next(reader)
                if all(col in header for col in ["date", "type", "category", "description", "amount"]):
                    # Assume transactions
                    f.seek(0) # Reset file pointer
                    reader = csv.DictReader(f)
                    for row in reader:
                        try:
                            imported_transactions.append({
                                "date": datetime.strptime(row["date"], "%Y-%m-%d").date(),
                                "type": row["type"],
                                "category": row["category"],
                                "description": row["description"],
                                "amount_paisa": int(float(row["amount"]) * 100)
                            })
                        except (ValueError, KeyError) as e:
                            console.print(f"[bold red]Skipping invalid transaction row: {row} - {e}[/bold red]")
                elif all(col in header for col in ["category", "amount"]):
                    # Assume budgets
                    f.seek(0) # Reset file pointer
                    reader = csv.DictReader(f)
                    for row in reader:
                        try:
                            imported_budgets[row["category"]] = int(float(row["amount"]) * 100)
                        except (ValueError, KeyError) as e:
                            console.print(f"[bold red]Skipping invalid budget row: {row} - {e}[/bold red]")
                else:
                    console.print("[bold red]Error: CSV file headers not recognized as transactions or budgets.[/bold red]")

            elif file_extension == "json":
                data = json.load(f)
                if "transactions" in data:
                    for t in data["transactions"]:
                        try:
                            imported_transactions.append({
                                "date": datetime.strptime(t["date"], "%Y-%m-%d").date(),
                                "type": t["type"],
                                "category": t["category"],
                                "description": t["description"],
                                "amount_paisa": int(float(t["amount"]) * 100)
                            })
                        except (ValueError, KeyError) as e:
                            console.print(f"[bold red]Skipping invalid transaction entry: {t} - {e}[/bold red]")
                if "budgets" in data:
                    for b in data["budgets"]:
                        try:
                            imported_budgets[b["category"]] = int(float(b["amount"]) * 100)
                        except (ValueError, KeyError) as e:
                            console.print(f"[bold red]Skipping invalid budget entry: {b} - {e}[/bold red]")

        if imported_transactions or imported_budgets:
            if imported_transactions:
                existing_transactions = _read_transactions()
                # Simple append for now; duplicate handling can be enhanced later
                _write_transactions(existing_transactions + imported_transactions)
                console.print(f"[bold green]Successfully imported {len(imported_transactions)} transactions.[/bold green]")
            if imported_budgets:
                existing_budgets = _read_budgets()
                # Overwrite existing budgets for simplicity
                existing_budgets.update(imported_budgets)
                _write_budgets(existing_budgets)
                console.print(f"[bold green]Successfully imported {len(imported_budgets)} budgets.[/bold green]")
        else:
            console.print("[bold yellow]No valid data found to import from the file.[/bold yellow]")

    except IOError as e:
        console.print(f"[bold red]Error importing data: {e}[/bold red]")
    except json.JSONDecodeError as e:
        console.print(f"[bold red]Error parsing JSON file: {e}[/bold red]")


def backup_data():
    """Creates a timestamped backup of transactions.txt and budgets.txt."""
    console.print("\n[bold blue]Backup Data[/bold blue]")
    
    os.makedirs(BACKUP_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    transactions_backup_file = os.path.join(BACKUP_DIR, f"transactions_backup_{timestamp}.txt")
    budgets_backup_file = os.path.join(BACKUP_DIR, f"budgets_backup_{timestamp}.txt")

    try:
        if os.path.exists(TRANSACTIONS_FILE):
            with open(TRANSACTIONS_FILE, 'r') as src, open(transactions_backup_file, 'w') as dst:
                dst.write(src.read())
            console.print(f"[green]Transactions backed up to {transactions_backup_file}[/green]")
        else:
            console.print("[yellow]No transactions file to backup.[/yellow]")

        if os.path.exists(BUDGETS_FILE):
            with open(BUDGETS_FILE, 'r') as src, open(budgets_backup_file, 'w') as dst:
                dst.write(src.read())
            console.print(f"[green]Budgets backed up to {budgets_backup_file}[/green]")
        else:
            console.print("[yellow]No budgets file to backup.[/yellow]")

        console.print("[bold green]Data backup complete.[/bold green]")
    except IOError as e:
        console.print(f"[bold red]Error during backup: {e}[/bold red]")


def restore_data():
    """Restores transactions and budgets from a selected backup."""
    console.print("\n[bold blue]Restore Data[/bold blue]")

    if not os.path.exists(BACKUP_DIR) or not os.listdir(BACKUP_DIR):
        console.print("[yellow]No backups found.[/yellow]")
        return

    backup_files = [f for f in os.listdir(BACKUP_DIR) if f.endswith(".txt")]
    if not backup_files:
        console.print("[yellow]No backup files (.txt) found in backup directory.[/yellow]")
        return

    selected_backup_file_base = questionary.select(
        "Select a backup file to restore (e.g., transactions_backup_YYYYMMDD_HHMMSS.txt or budgets_backup_YYYYMMDD_HHMMSS.txt):",
        choices=backup_files
    ).ask()

    if selected_backup_file_base is None:
        console.print("[yellow]Restore cancelled.[/yellow]")
        return
    
    selected_backup_path = os.path.join(BACKUP_DIR, selected_backup_file_base)

    confirm_restore = questionary.confirm(
        f"WARNING: This will overwrite your current data with the content of {selected_backup_file_base}. Are you sure?"
    ).ask()

    if not confirm_restore:
        console.print("[yellow]Restore cancelled.[/yellow]")
        return

    try:
        if "transactions_backup" in selected_backup_file_base:
            with open(selected_backup_path, 'r') as src, open(TRANSACTIONS_FILE, 'w') as dst:
                dst.write(src.read())
            console.print(f"[green]Transactions restored from {selected_backup_file_base}[/green]")
        elif "budgets_backup" in selected_backup_file_base:
            with open(selected_backup_path, 'r') as src, open(BUDGETS_FILE, 'w') as dst:
                dst.write(src.read())
            console.print(f"[green]Budgets restored from {selected_backup_file_base}[/green]")
        else:
            console.print("[bold red]Error: Selected file is not a recognized transactions or budgets backup.[/bold red]")

        console.print("[bold green]Data restore complete.[/bold green]")

    except IOError as e:
        console.print(f"[bold red]Error during restore: {e}[/bold red]")


def manage_data():
    """Main function to manage data, presenting a menu of options."""
    while True:
        choice = questionary.select(
            "Data Management Menu:",
            choices=[
                "Export Data",
                "Import Data",
                "Backup Data",
                "Restore Data",
                "Go Back",
            ],
        ).ask()

        if choice == "Export Data":
            export_data()
        elif choice == "Import Data":
            import_data()
        elif choice == "Backup Data":
            backup_data()
        elif choice == "Restore Data":
            restore_data()
        elif choice == "Go Back" or choice is None:
            break
