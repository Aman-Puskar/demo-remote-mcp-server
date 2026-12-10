# import random
# from fastmcp import FastMCP
# import json
# mcp = FastMCP(name="remote MCP server")

# @mcp.tool
# def roll_dice(n_dice: int = 1) -> list[int]:
#     "Roll n_dice 6-sided dice and return the results"
#     return [random.randint(1, 6) for _ in range(n_dice)]

# @mcp.tool
# def add_numbers(a: float, b: float) -> float:
#     """add two numbers"""
#     return a+b

# @mcp.resource("info://server")
# def server_info() ->str:
#     "Get information about this server"
#     info = {
#         "name": "demo remote mcp server",
#         "version": "1.0.0",
#         "description": "this is basic demo remote mcp server",
#         "tools": ['rool_dice', 'add_numbers'],
#         "author": "Aman Puskar"
#     }
#     return json.dumps(info, indent = 2)


# if __name__ == "__main__":
#     mcp.run(transport="http", host="0.0.0.0", port=8000)



import sqlite3
from pathlib import Path
from datetime import datetime
from fastmcp import FastMCP

mcp = FastMCP(name="Expense Tracker MCP Server")

# Database configuration
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "expenses.db"


# Database initialization and connection
def get_db_connection():

    # sqlite3.connect() automatically creates the database
    # if it does not already exist.
    conn = sqlite3.connect(DB_PATH)

    conn.row_factory = sqlite3.Row

    # Create table if it does not exist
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

    return conn


@mcp.tool
def add_expense(
    date: str,
    amount: float,
    category: str,
    subcategory: str = "",
    note: str = ""
) -> dict:
    """Add a new expense to the expense tracker."""

    try:
        expense_date = datetime.strptime(date, "%Y-%m-%d").date()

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
                "message": "Expense added successfully",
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
        return {"status": "error", "message": str(e)}


@mcp.tool
def list_expense() -> dict:
    """Retrieve all expenses."""

    try:
        with get_db_connection() as conn:

            cursor = conn.execute("""
                SELECT * FROM expenses
                ORDER BY date DESC
            """)

            expenses = [dict(row) for row in cursor.fetchall()]

            return {
                "status": "success",
                "total_expenses": len(expenses),
                "expenses": expenses
            }

    except Exception as e:
        return {"status": "error", "message": str(e)}


@mcp.tool
def summarize_expense(
    start_date: str,
    end_date: str,
    category: str = None
) -> dict:
    """Summarize expenses within a date range."""

    try:
        datetime.strptime(start_date, "%Y-%m-%d")
        datetime.strptime(end_date, "%Y-%m-%d")

        query = """
            SELECT category, SUM(amount) AS total_amount
            FROM expenses
            WHERE date BETWEEN ? AND ?
        """

        params = [start_date, end_date]

        if category:
            query += " AND category = ?"
            params.append(category)

        query += " GROUP BY category"

        with get_db_connection() as conn:

            cursor = conn.execute(query, params)
            expenses = [dict(row) for row in cursor.fetchall()]

            return {
                "status": "success",
                "total_categories": len(expenses),
                "expenses": expenses
            }

    except Exception as e:
        return {"status": "error", "message": str(e)}


if __name__ == "__main__":

    # Initialize database before starting MCP server
    
    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=8000
    )
