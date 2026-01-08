import mysql.connector
from datetime import datetime
import pandas as pd
import numpy as np
from faker import Faker
import random
from datetime import datetime, timedelta

# Connection Python and MySQL
DB_CONFIG = dict(
    host="localhost",
    port=3308,
    user="appuser",
    password="apppass",
    database="je_audit_origin",
)


fake = Faker()

all_records = []

# List of the accounting accounts
asset_accounts = [
    ("1000", "Assets"),
    ("1105", "Cash"),
    ("110505", "General Cash"),
    ("110510", "Minor Cash Funds"),
    ("110515", "Savings Accounts"),
    ("1115", "Banks and other financial entities"),
    ("111505", "National Banks"),
    ("11150501", "Santander"),
    ("11150502", "HSBC"),
    ("11150503", "Monzo"),
    ("111510", "Foreign Banks"),
    ("11151001", "Banco de Bogota"),
    ("11151002", "Bancolombia"),
    ("1200", "Monetary market and related operations"),
    ("1220", "Simultaneous Operations"),
    ("122005", "Commitments for the transfer of investments in operations"),
    ("1300", "Investments"),
    ("1301", "Investments at fair value through profit or loss - debt instruments"),
    ("130105", "Treasury bonds"),
    ("130115", "Other national issuers"),
    ("1305", "Investments at fair value through profit or loss"),
    ("130505", "Treasury bonds"),
    ("1600", "Accounts receivable"),
    ("1605", "interest receivable"),
    ("160595", "Commissions"),
    ("1628", "Deposits"),
    ("162815", "For executive judgments"),
    ("162825", "As guarantee"),
    ("1630", "Taxes"),
    ("1632", "Advances to contractors and supliers"),
    ("1634", "To employees"),
    ("1700", "Non-current assets"),
    ("1701", "Assets received in payment"),
    ("170105", "Movable property"),
    ("170115", "Real state other than housing")
]

liability_accounts = [
    ("2000", "Accounts Payable"),
    ("2180", "Lease liability"),
    ("218001", "Financial lease liability"),
    ("2400", "Bank loans and other obligations"),
    ("2435", "Other banks and national financial entities"),
    ("2500", "Accounts payable"),
    ("2503", "Taxes payable"),
    ("250305", "Income tax and complementary taxes"),
    ("250310", "Industry and commerce tax"),
    ("250340", "VAT"),
    ("2511", "Suppliers and services payable"),
    ("2519", "Withholdings and labor contribution"),
    ("251905", "Withholdings tax payable"),
    ("25190501", "Salaries"),
    ("25190502", "Fees"),
    ("251935", "Family compensation"),
    ("251940", "Pension Fund"),
    ("2700", "Employee Benefits"),
    ("2705", "Salary, Payroll"),
    ("2710", "Obligation pay"),
    ("2720", "Accrued holiday pay"),
    ("2800", "Provisions"),
    ("2814", "Fines and penalties, litigation and lawsuits"),
    ("2900", "Other liabilities"),
    ("2990", "Miscellaneous")
]

equity_accounts = [
    ("3000", "Equity"),
    ("3100", "Share Capital"),
    ("3105", "Subscribed and paid capital"),
    ("3200", "Reserves"),
    ("3205", "Legal Reserve"),
    ("3215", "Occasional Reserve"),
    ("3900", "Profits or Losses"),
    ("3905", "Accumulated retained earnings"),
    ("3915", "Profit for the period"),
]

revenue_accounts = [
    ("4000", "Sales Revenue"),
    ("4100", "Service Revenue"),
    ("4103", "Financial Income"),
    ("410305", "Interest"),
    ("410395", "Other Interest"),
    ("4107", "From valuation of investments at fair value - debt instruments"),
    ("4108", "From valuation of investments at fair value - equity instruments"),
    ("4111", "Due to increase in present value"),
    ("4123", "From valuation of short positions"),
    ("4125", "From sale of investments"),
    ("4129", "Valuation of derivatives - trading"),
    ("4131", "From sale of property and equipment"),
    ("4191", "Operational risk recoveries"),
    ("4195", "Miscellaneous")
]

expense_accounts = [
    ("5000", "Expenses"),
    ("5100", "Operational Expenses"),
    ("5103", "Interest Expense on Lease Liabilities"),
    ("5104", "For Repo Op, Simu Op, Temp Transfer of Securities, and Other Interest"),
    ("5106", "For Decrease in Fair Value"),
    ("5120", "Employee Benefits"),
    ("512001", "Salaries"),
    ("512003", "Overtime hours"),
    ("512004", "Health contribution"),
    ("5130", "Professional Fees"),
    ("513001", "Board of Directors"),
    ("513002", "External Audit"),
    ("513003", "Legal consulting"),
    ("5140", "Taxes and Fees"),
    ("5145", "Leases"),
    ("5155", "Insurance"),
    ("5160", "Maintenance and Repairs"),
    ("5190", "Miscellaneous"),
    ("519005", "Cleaning and Vigilance service"),
    ("519010", "Temporary services"),
    ("519015", "Advertising"),
    ("5700", "Income taxes"),
    ("5705", "Income Tax"),
    ("5900", "Income and Losses"),
    ("5905", "Gains and Losses"),
]

# Defines structure for Journal Entries
INSERT_SQL = """
INSERT INTO Journal_Entries
(je_id, posting_date, account_number, account_name, account_type,
 debit_credit, amount, description, created_by, source_system)
VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
"""

# Define a Journal Entry ID
def get_next_je_id(conn) -> int:
    """Start at 1001 if table is empty; otherwise continue from MAX(je_id)+1."""
    cur = conn.cursor()
    cur.execute("SELECT MAX(je_id) FROM Journal_Entries")
    last_id = cur.fetchone()[0]
    cur.close()
    return 1001 if last_id is None else last_id + 1

# Data Parameters (Define Debit for assets and expenses and Credit for liabilities, equity and revenue)
def pick_debit_credit_accounts():
    debit_pool = asset_accounts + expense_accounts
    credit_pool = liability_accounts + equity_accounts + revenue_accounts
    return random.choice(debit_pool), random.choice(credit_pool)

# Define an amount
def generate_amount():
    if random.random () < 0.20:
        return round(random.uniform(80000, 100000), 2)

    amount = np.random.lognormal(mean=8, sigma=0.6)
    return round(min(amount, 50000), 2)

# Define D for debit accounts and C for credit accounts
def get_account_type(acct_tuple, side: str) -> str:
    """
    side='D' or 'C' only helps conceptual clarity; type depends on list membership.
    """
    if acct_tuple in asset_accounts:
        return "Asset"
    if acct_tuple in expense_accounts:
        return "Expense"
    if acct_tuple in liability_accounts:
        return "Liability"
    if acct_tuple in equity_accounts:
        return "Equity"
    return "Revenue"

# Define a time for each record, description, users and system used
def build_journal_entry(je_id: int):
    yesterday = datetime.now() - timedelta(days=1)
    posting_date = yesterday.replace(
        hour=random.randint(0, 23),
        minute=random.randint(0, 59),
        second=random.randint(0, 59)
    )
    description = fake.sentence(nb_words=10)
    created_by = random.choice(["angie.diaz","j.smith", "m.rodriguez", "s.williams", "finance_bot"])
    source_system = random.choice(["SAP", "SIFI"])
    # "finance_bot"

    if random.random() < 0.7:
        while posting_date.weekday() < 6:  # 0–4 = Mon–Fri
            posting_date -= timedelta(days=1)

# Creating one complete Journal Entry in two lines, maintain double-entry accounting, and ensure debit = credit
    debit_acct, credit_acct = pick_debit_credit_accounts()
    amount = generate_amount()

    debit_line = {
        "je_id": je_id,
        "posting_date": posting_date,
        "account_number": debit_acct[0],
        "account_name": debit_acct[1],
        "account_type": get_account_type(debit_acct, "D"),
        "debit_credit": "D",
        "amount": amount,
        "description": description,
        "created_by": created_by,
        "source_system": source_system,
    }

    credit_line = {
        "je_id": je_id,
        "posting_date": posting_date,
        "account_number": credit_acct[0],
        "account_name": credit_acct[1],
        "account_type": get_account_type(credit_acct, "C"),
        "debit_credit": "C",
        "amount": amount,
        "description": description,
        "created_by": created_by,
        "source_system": source_system,
    }

    return debit_line, credit_line

# A journal entry is inserted as a unit, debit and credit lines are never separated to show if the journal entry exists or it does not exist at all
def insert_journal_entry(conn, debit_line: dict, credit_line: dict):
    """
    Inserts a debit+credit pair atomically.
    If something fails, neither line is committed.
    """
    cur = conn.cursor()
    try:

        cur.execute(INSERT_SQL, (
            debit_line["je_id"],
            debit_line["posting_date"],
            debit_line["account_number"],
            debit_line["account_name"],
            debit_line["account_type"],
            "D",
            debit_line["amount"],
            debit_line.get("description"),
            debit_line["created_by"],
            debit_line["source_system"],
        ))

        cur.execute(INSERT_SQL, (
            credit_line["je_id"],
            credit_line["posting_date"],
            credit_line["account_number"],
            credit_line["account_name"],
            credit_line["account_type"],
            "C",
            credit_line["amount"],
            credit_line.get("description"),
            credit_line["created_by"],
            credit_line["source_system"],
        ))

        conn.commit()
    except:
        conn.rollback()
        raise
    finally:
        cur.close()


# Connect to MySQL and ensure a safe execution control
if __name__ == "__main__":
    conn = mysql.connector.connect(**DB_CONFIG)

    conn.autocommit = False

    start_je_id = get_next_je_id(conn)

# Indicate how many journal entries to create and continuous sequence of entries
    N = 1
    for i in range(N):
        je_id = start_je_id + i
        d_line, c_line = build_journal_entry(je_id)
        insert_journal_entry(conn, d_line, c_line)

    conn.close()
    print(f"Inserted {N} journal entries ({N * 2} lines), starting at JE {start_je_id}.")



    # print("Inserted JE 1 (debit+credit).")


    # def build_je(je_id: int):
    #     posting_date = fake.date_time_between(start_date="-30d", end_date="now")
    #     description = fake.sentence(nb_words=6)
    #     created_by = fake.user_name()
    #     source_system = random.choice(["SAP", "SIFI"])
    #
    #     debit_acct, credit_acct = pick_debit_credit_accounts()
    #     amount = generate_amount()
    #
    #     # Determine account_type
    #     debit_type = "Asset" if debit_acct in asset_accounts else "Expense"
    #
    #     if credit_acct in liability_accounts:
    #         credit_type = "Liability"
    #     elif credit_acct in equity_accounts:
    #         credit_type = "Equity"
    #     else:
    #         credit_type = "Revenue"
    #
    # # Imagine these are coming in “live” from your app / API / file stream
    # debit_line = {
    #      "je_id": je_id,
    #      "posting_date": posting_date,
    #      "account_number": debit_acct[0],
    #      "account_name": debit_acct[1],
    #      "account_type": debit_type,
    #      "amount": amount,
    #      "description": description,
    #      "created_by": created_by,
    #      "source_system": source_system,
    # }
    #
    #
    #
    # credit_line = {
    #      "je_id": je_id,
    #      "posting_date": posting_date,
    #      "account_number": credit_acct[0],
    #      "account_name": credit_acct[1],
    #      "account_type": credit_type,
    #      "amount": amount,
    #      "description": description,
    #      "created_by": created_by,
    #      "source_system": source_system,
    #  }
    #
    # return debit_line, credit_line
    #
    # # Insert 1 JE live (you can loop this for many)
    # debit_line, credit_line = build_je(je_id=1)
    # insert_journal_entry(conn, debit_line=debit_line, credit_line=credit_line)
    #
    #


    # insert_journal_entry(conn, asset_accounts, expense_accounts), credit_line=(liability_accounts, equity_accounts, revenue_accounts))
    # conn.close()

