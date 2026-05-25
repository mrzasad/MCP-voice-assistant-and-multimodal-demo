"""
banking_mcp_lab.py  —  LAB SCAFFOLD

Welcome! Everything boring is already wired up:
  - Imports
  - Logging + the log() helper
  - FastMCP server initialization (mcp = FastMCP(...))
  - SQLite setup (accounts + transactions tables)
  - to_decimal() helper for safe money math
  - The run block at the bottom

YOUR JOB: paste the 7 snippets from snippets.txt one by one into the
marked sections below, in order. Don't worry about restarting the server
between pastes -- we'll start it once at the end and let the LLM agent
drive it.
"""

from fastmcp import FastMCP
from decimal import Decimal, InvalidOperation
import sqlite3
import uuid
import logging
import sys
from datetime import datetime
import os
from dotenv import load_dotenv, find_dotenv

dotenv_path = find_dotenv(usecwd=True)
if dotenv_path:
    load_dotenv(dotenv_path)

# =========================================================
# Logging setup
# =========================================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)

logger = logging.getLogger("banking_mcp_lab")

def log(method: str, status: str, **data):
    """Simple structured logging helper. Use inside every tool."""
    logger.info(f"method={method} status={status} data={data}")

# =========================================================
# MCP Server
# =========================================================
mcp = FastMCP("Banking MCP Server - Lab")

# =========================================================
# DB Setup
# =========================================================
DB_FILE = os.path.join(os.path.dirname(__file__), "bank_data.db")

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def initialize_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS accounts (
        account_number TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        balance TEXT NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        account_number TEXT NOT NULL,
        type TEXT NOT NULL,
        amount TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        FOREIGN KEY(account_number) REFERENCES accounts(account_number)
    )
    """)

    conn.commit()
    conn.close()
    log("system", "initialized")

initialize_db()

# =========================================================
# Helper
# =========================================================
def to_decimal(value) -> Decimal:
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Invalid amount format. Must be numeric.")


# =========================================================
# TOOLS — Paste from snippets.txt, one at a time
# =========================================================

# ─────────────────────────────────────────────────────────
# === STEP 1: open_account ===
# Paste SNIPPET 1 below this line.
# ─────────────────────────────────────────────────────────

@mcp.tool(description="Open a new user account.")
def open_account(name: str) -> str:

    method = "open_account"

    if not name or not isinstance(name, str):
        log(method, "failed", reason="invalid_name", name=name)
        return "Invalid name."

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM accounts WHERE LOWER(name)=?", (name.lower(),))
    if cursor.fetchone():
        conn.close()
        log(method, "failed", reason="already_exists", name=name)
        return f"Account already exists for {name}"

    account_number = "ACC" + uuid.uuid4().hex[:8].upper()

    cursor.execute(
        "INSERT INTO accounts VALUES (?, ?, ?)",
        (account_number, name, "0.00")
    )

    conn.commit()
    conn.close()

    log(method, "success",
        name=name,
        account_number=account_number)

    return f"Account created successfully: {account_number}"





# ─────────────────────────────────────────────────────────
# === STEP 2: list_accounts ===
# Paste SNIPPET 2 below this line.
# ─────────────────────────────────────────────────────────


@mcp.tool(description="List all accounts.")
def list_accounts() -> str:

    method = "list_accounts"

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT distinct account_number, name FROM accounts")
    rows = cursor.fetchall()

    conn.close()

    log(method, "success", count=len(rows))

    if not rows:
        return "No accounts."

    return "\n".join([f"{r['account_number']} | {r['name']}" for r in rows])



# ─────────────────────────────────────────────────────────
# === STEP 3: deposit ===
# Paste SNIPPET 3 below this line.
# ─────────────────────────────────────────────────────────


@mcp.tool(description="Deposit money.")
def deposit(account_number: str, amount) -> str:

    method = "deposit"

    try:
        amount = Decimal(str(amount))
    except:
        log(method, "failed", reason="invalid_amount", raw_amount=str(amount))
        return "Invalid amount."

    if amount <= 0:
        log(method, "failed", reason="non_positive_amount", amount=str(amount))
        return "Amount must be greater than zero."

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT balance FROM accounts WHERE account_number=?", (account_number,))
    row = cursor.fetchone()

    if not row:
        conn.close()
        log(method, "failed", reason="account_not_found", account_number=account_number)
        return "Account not found."

    new_balance = Decimal(row["balance"]) + amount

    cursor.execute(
        "UPDATE accounts SET balance=? WHERE account_number=?",
        (str(new_balance), account_number)
    )

    cursor.execute(
        "INSERT INTO transactions VALUES (NULL, ?, ?, ?, ?)",
        (account_number, "deposit", str(amount), datetime.utcnow().isoformat())
    )

    conn.commit()
    conn.close()

    log(method, "success",
        account_number=account_number,
        amount=str(amount),
        new_balance=str(new_balance))

    return f"{amount} deposited. New balance: {new_balance}"



# ─────────────────────────────────────────────────────────
# === STEP 4: check_balance ===
# Paste SNIPPET 4 below this line.
# ─────────────────────────────────────────────────────────

@mcp.tool(description="Check balance.")
def check_balance(account_number: str) -> str:

    method = "check_balance"

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT name, balance FROM accounts WHERE account_number=?", (account_number,))
    row = cursor.fetchone()

    conn.close()

    if not row:
        log(method, "failed", reason="account_not_found")
        return "Invalid account number."

    log(method, "success", account_number=account_number)

    return f"Account: {account_number} | Name: {row['name']} | Balance: {row['balance']}"




# ─────────────────────────────────────────────────────────
# === STEP 5: withdraw ===
# Paste SNIPPET 5 below this line.
# ─────────────────────────────────────────────────────────
@mcp.tool(description="Withdraw money.")
def withdraw(account_number: str, amount) -> str:

    method = "withdraw"

    try:
        amount = abs(Decimal(str(amount)))
    except:
        return "Invalid amount."

    if amount <= 0:
        return "Amount must be greater than zero."

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT balance FROM accounts WHERE account_number=?", (account_number,))
    row = cursor.fetchone()

    if not row:
        conn.close()
        log(method, "failed", reason="account_not_found")
        return "Invalid account number."

    balance = Decimal(row["balance"])

    if amount > balance:
        conn.close()
        log(method, "failed", reason="insufficient_funds",
            balance=str(balance),
            attempted=str(amount))
        return f"Insufficient funds. Balance: {balance}"

    new_balance = balance - amount

    cursor.execute(
        "UPDATE accounts SET balance=? WHERE account_number=?",
        (str(new_balance), account_number)
    )

    cursor.execute(
        "INSERT INTO transactions VALUES (NULL, ?, ?, ?, ?)",
        (account_number, "withdraw", str(amount), datetime.utcnow().isoformat())
    )

    conn.commit()
    conn.close()

    log(method, "success",
        account_number=account_number,
        amount=str(amount),
        new_balance=str(new_balance))

    return f"{amount} withdrawn. New balance: {new_balance}"





# ─────────────────────────────────────────────────────────
# === STEP 6: list_transactions ===
# Paste SNIPPET 6 below this line.
# ─────────────────────────────────────────────────────────

@mcp.tool(description="List transactions.")
def list_transactions(account_number: str) -> str:

    method = "list_transactions"

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT type, amount, timestamp FROM transactions WHERE account_number=?",
        (account_number,)
    )

    rows = cursor.fetchall()
    conn.close()

    log(method, "success", count=len(rows))

    if not rows:
        return "No transactions."

    return "\n".join([f"{r['timestamp']} | {r['type']} | {r['amount']}" for r in rows])




# ─────────────────────────────────────────────────────────
# === STEP 7: search_account ===
# Paste SNIPPET 7 below this line.
# ─────────────────────────────────────────────────────────
@mcp.tool(description="Search account.")
def search_account(name: str) -> str:

    method = "search_account"

    if not name:
        log(method, "failed", reason="invalid_name")
        return "Invalid name."

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT account_number FROM accounts WHERE LOWER(name)=?", (name.lower(),))
    row = cursor.fetchone()

    if row:
        conn.close()
        log(method, "success", type="exact_match", name=name)
        return f"Account found: {row['account_number']}"

    cursor.execute("SELECT account_number, name, balance FROM accounts")
    matches = [
        f"{r['account_number']}: {r['name']}"
        for r in cursor.fetchall()
        if name.lower() in r["name"].lower()
    ]

    conn.close()

    if matches:
        log(method, "success", type="partial_match", matches=len(matches))
        return "Matches:\n" + "\n".join(matches)

    log(method, "failed", reason="not_found", name=name)
    return "No account found."




# =========================================================
# Run Server
# =========================================================
if __name__ == "__main__":
    log("system", "starting_server")
    mcp.run(transport="streamable-http", host="0.0.0.0", port=5173, log_level="info")
