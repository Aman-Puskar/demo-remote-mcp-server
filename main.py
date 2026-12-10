
from fastmcp import FastMCP
import aiosqlite
import os
import tempfile
from datetime import date as Date


# --------------------------------
# Configuration
# --------------------------------

mcp = FastMCP("ExpenseTracker")

TEMP_DIR = tempfile.gettempdir()
DB_PATH = os.path.join(TEMP_DIR, "expenses.db")


# --------------------------------
# Database initialization
# --------------------------------

async def init_db():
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


# --------------------------------
# Date validation
# --------------------------------

def validate_dates(start_date, end_date):
    try:
        start = Date.fromisoformat(start_date)
        end = Date.fromisoformat(end_date)

        return start <= end

    except (ValueError, TypeError):
        return False


# --------------------------------
# Add Expense Tool
# --------------------------------

@mcp.tool()
async def add_expense(
    date: str,
    amount: float,
    category: str,
    subcategory: str = "",
    note: str = ""
):
    """Add a new expense to the database."""

    try:
        await init_db()

        # Validate required fields
        if not date or not category:
            return {
                "status": "error",
                "message": "Date and category are required."
            }

        # Validate date format
        try:
            Date.fromisoformat(date)
        except (ValueError, TypeError):
            return {
                "status": "error",
                "message": "Invalid date. Use YYYY-MM-DD format."
            }

        # Validate amount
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
                (date, amount, category, subcategory, note)
            )

            await conn.commit()

            expense_id = cursor.lastrowid

        return {
            "status": "success",
            "message": "Expense added successfully.",
            "expense": {
                "id": expense_id,
                "date": date,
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


# --------------------------------
# List Expenses Tool
# --------------------------------

@mcp.tool()
async def list_expenses(
    start_date: str,
    end_date: str
):
    """List all expenses within a given date range."""

    try:
        await init_db()

        if not validate_dates(start_date, end_date):
            return {
                "status": "error",
                "message": (
                    "Invalid date range. Use YYYY-MM-DD "
                    "and ensure start_date is not after end_date."
                )
            }

        async with aiosqlite.connect(DB_PATH) as conn:

            conn.row_factory = aiosqlite.Row

            cursor = await conn.execute(
                """
                SELECT *
                FROM expenses
                WHERE date BETWEEN ? AND ?
                ORDER BY date DESC
                """,
                (start_date, end_date)
            )

            rows = await cursor.fetchall()

            expenses = [dict(row) for row in rows]

        return {
            "status": "success",
            "total_expenses": len(expenses),
            "expenses": expenses
        }

    except Exception as e:
        return {
            "status": "error",
            "message": f"Database error: {str(e)}"
        }


# --------------------------------
# Summarize Expenses Tool
# --------------------------------

@mcp.tool()
async def summarize(
    start_date: str,
    end_date: str,
    category: str = None
):
    """Summarize expenses within a date range, optionally filtered by category."""

    try:
        await init_db()

        if not validate_dates(start_date, end_date):
            return {
                "status": "error",
                "message": (
                    "Invalid date range. Use YYYY-MM-DD "
                    "and ensure start_date is not after end_date."
                )
            }

        async with aiosqlite.connect(DB_PATH) as conn:

            # Overall summary
            query = """
                SELECT
                    COUNT(*) AS total_transactions,
                    COALESCE(SUM(amount), 0) AS total_amount
                FROM expenses
                WHERE date BETWEEN ? AND ?
            """

            params = [start_date, end_date]

            if category:
                query += " AND category = ?"
                params.append(category)

            cursor = await conn.execute(query, params)

            summary = await cursor.fetchone()

            # Category-wise breakdown
            category_query = """
                SELECT
                    category,
                    SUM(amount) AS total_amount,
                    COUNT(*) AS transactions
                FROM expenses
                WHERE date BETWEEN ? AND ?
            """

            category_params = [start_date, end_date]

            if category:
                category_query += " AND category = ?"
                category_params.append(category)

            category_query += """
                GROUP BY category
                ORDER BY total_amount DESC
            """

            cursor = await conn.execute(
                category_query,
                category_params
            )

            category_rows = await cursor.fetchall()

            breakdown = [
                {
                    "category": row[0],
                    "total_amount": row[1],
                    "transactions": row[2]
                }
                for row in category_rows
            ]

        return {
            "status": "success",
            "period": {
                "start_date": start_date,
                "end_date": end_date
            },
            "category_filter": category,
            "total_transactions": summary[0],
            "total_amount": summary[1],
            "category_breakdown": breakdown
        }

    except Exception as e:
        return {
            "status": "error",
            "message": f"Database error: {str(e)}"
        }


# --------------------------------
# Run MCP Server
# --------------------------------

if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=8000
    )
