
import sqlite3
from pathlib import Path
from datetime import datetime
from contextlib import contextmanager
from fastmcp import FastMCP

mcp = FastMCP(name="Expense Tracker MCP Server")


# ==================================
# DATABASE CONFIGURATION
# ==================================

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

# Create directory if it doesn't exist
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIR / "expenses.db"


# ==================================
# DATABASE CONNECTION
# ==================================

@contextmanager
def get_db_connection():

    conn = None

    try:
        # Create database automatically if missing
        conn = sqlite3.connect(DB_PATH)

        conn.row_factory = sqlite3.Row

        # Create table automatically if missing
        conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                subcategory TEXT DEFAULT '',
                note TEXT DEFAULT ''
            )
        """)

        yield conn

        # Commit successful transactions
        conn.commit()

    except Exception:
        if conn:
            conn.rollback()
        raise

    finally:
        if conn:
            conn.close()


# ==================================
# TOOL 1: ADD EXPENSE
# ==================================

@mcp.tool
def add_expense(
    date: str,
    amount: float,
    category: str,
    subcategory: str = "",
    note: str = ""
) -> dict:
    """
    Add and save a new expense into the SQLite database.

    This is a WRITE operation. Use this tool when the user
    wants to add, record, or save an expense.

    Args:
        date: Expense date in YYYY-MM-DD format.
        amount: Expense amount.
        category: Main expense category.
        subcategory: Optional expense subcategory.
        note: Optional expense description.
    """

    try:

        expense_date = datetime.strptime(
            date, "%Y-%m-%d"
        ).date()

        if amount <= 0:
            return {
                "status": "error",
                "message": "Amount must be greater than zero."
            }

        with get_db_connection() as conn:

            cursor = conn.execute("""
                INSERT INTO expenses
                (date, amount, category, subcategory, note)
                VALUES (?, ?, ?, ?, ?)
            """, (
                str(expense_date),
                amount,
                category,
                subcategory,
                note
            ))

            expense_id = cursor.lastrowid

            return {
                "status": "success",
                "message": "Expense added successfully.",
                "expense": {
                    "id": expense_id,
                    "date": str(expense_date),
                    "amount": amount,
                    "category": category,
                    "subcategory": subcategory,
                    "note": note
                }
            }

    except Exception as e:

        return {
            "status": "error",
            "message": str(e)
        }


# ==================================
# TOOL 2: LIST EXPENSES
# ==================================

@mcp.tool
def list_expense() -> dict:
    """
    Retrieve all expenses from the SQLite database.
    This is a READ operation.
    """

    try:

        with get_db_connection() as conn:

            cursor = conn.execute("""
                SELECT *
                FROM expenses
                ORDER BY date DESC, id DESC
            """)

            expenses = [
                dict(row) for row in cursor.fetchall()
            ]

            return {
                "status": "success",
                "total_expenses": len(expenses),
                "expenses": expenses
            }

    except Exception as e:

        return {
            "status": "error",
            "message": str(e)
        }


# ==================================
# TOOL 3: SUMMARIZE EXPENSES
# ==================================

@mcp.tool
def summarize_expense(
    start_date: str,
    end_date: str,
    category: str = None
) -> dict:
    """
    Summarize expenses between two dates.

    Optionally filter by category.

    Args:
        start_date: Starting date in YYYY-MM-DD format.
        end_date: Ending date in YYYY-MM-DD format.
        category: Optional expense category.
    """

    try:

        start = datetime.strptime(
            start_date, "%Y-%m-%d"
        ).date()

        end = datetime.strptime(
            end_date, "%Y-%m-%d"
        ).date()

        if start > end:
            return {
                "status": "error",
                "message": "Start date cannot be after end date."
            }

        query = """
            SELECT
                category,
                SUM(amount) AS total_amount
            FROM expenses
            WHERE date BETWEEN ? AND ?
        """

        params = [str(start), str(end)]

        if category:

            query += " AND category = ?"
            params.append(category)

        query += " GROUP BY category ORDER BY total_amount DESC"

        with get_db_connection() as conn:

            cursor = conn.execute(query, params)

            expenses = [
                dict(row) for row in cursor.fetchall()
            ]

            grand_total = sum(
                row["total_amount"] for row in expenses
            )

            return {
                "status": "success",
                "start_date": str(start),
                "end_date": str(end),
                "total_categories": len(expenses),
                "grand_total": grand_total,
                "expenses": expenses
            }

    except Exception as e:

        return {
            "status": "error",
            "message": str(e)
        }


# ==================================
# SERVER STARTUP
# ==================================

if __name__ == "__main__":

    # Initialize database and table before server starts
    with get_db_connection():
        print("Database initialized successfully!")
        print(f"Database location: {DB_PATH}")

    print("Starting Expense Tracker MCP Server...")

    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=8000
    )
