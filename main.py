
from fastmcp import FastMCP
import os
import aiosqlite
import tempfile
from datetime import datetime

# ==================================
# CONFIGURATION
# ==================================

mcp = FastMCP("ExpenseTracker")

# Temporary writable directory
TEMP_DIR = tempfile.gettempdir()
DB_PATH = os.path.join(TEMP_DIR, "expenses.db")

# Optional categories file
CATEGORIES_PATH = os.path.join(
    os.path.dirname(__file__),
    "categories.json"
)

print(f"Database path: {DB_PATH}")


# ==================================
# DATABASE INITIALIZATION
# ==================================

async def init_db():

    try:
        async with aiosqlite.connect(DB_PATH) as conn:

            await conn.execute("""
                CREATE TABLE IF NOT EXISTS expenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    amount REAL NOT NULL,
                    category TEXT NOT NULL,
                    subcategory TEXT DEFAULT '',
                    note TEXT DEFAULT ''
                )
            """)

            await conn.commit()

        print("Database initialized successfully!")

    except Exception as e:
        print(f"Database initialization failed: {e}")
        raise


# ==================================
# TOOL 1: ADD EXPENSE
# ==================================

@mcp.tool
async def add_expense(
    date: str,
    amount: float,
    category: str,
    subcategory: str = "",
    note: str = ""
) -> dict:
    """
    Add a new expense entry to the database.

    This is a WRITE operation.
    Use when the user wants to record or save an expense.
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

        async with aiosqlite.connect(DB_PATH) as conn:

            cursor = await conn.execute(
                """
                INSERT INTO expenses
                (date, amount, category, subcategory, note)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    str(expense_date),
                    amount,
                    category,
                    subcategory,
                    note
                )
            )

            expense_id = cursor.lastrowid

            await conn.commit()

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
            "message": f"Database error: {str(e)}"
        }


# ==================================
# TOOL 2: LIST EXPENSES
# ==================================

@mcp.tool
async def list_expenses(
    start_date: str,
    end_date: str
) -> dict:
    """
    List expenses within an inclusive date range.
    This is a READ operation.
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

        async with aiosqlite.connect(DB_PATH) as conn:

            conn.row_factory = aiosqlite.Row

            async with conn.execute(
                """
                SELECT
                    id, date, amount, category,
                    subcategory, note
                FROM expenses
                WHERE date BETWEEN ? AND ?
                ORDER BY date DESC, id DESC
                """,
                (str(start), str(end))
            ) as cursor:

                rows = await cursor.fetchall()

                expenses = [
                    dict(row) for row in rows
                ]

            return {
                "status": "success",
                "total_expenses": len(expenses),
                "expenses": expenses
            }

    except Exception as e:

        return {
            "status": "error",
            "message": f"Error listing expenses: {str(e)}"
        }


# ==================================
# TOOL 3: SUMMARIZE EXPENSES
# ==================================

@mcp.tool
async def summarize(
    start_date: str,
    end_date: str,
    category: str = None
) -> dict:
    """
    Summarize expenses by category within an inclusive date range.
    Optionally filter by category.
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
                SUM(amount) AS total_amount,
                COUNT(*) AS count
            FROM expenses
            WHERE date BETWEEN ? AND ?
        """

        params = [str(start), str(end)]

        if category:
            query += " AND category = ?"
            params.append(category)

        query += """
            GROUP BY category
            ORDER BY total_amount DESC
        """

        async with aiosqlite.connect(DB_PATH) as conn:

            async with conn.execute(query, params) as cursor:

                rows = await cursor.fetchall()

                expenses = [
                    {
                        "category": row[0],
                        "total_amount": row[1],
                        "count": row[2]
                    }
                    for row in rows
                ]

            grand_total = sum(
                item["total_amount"] for item in expenses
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
            "message": f"Error summarizing expenses: {str(e)}"
        }


# ==================================
# SERVER STARTUP
# ==================================

if __name__ == "__main__":

    import asyncio

    # Initialize database before starting server
    asyncio.run(init_db())

    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=8000
    )
