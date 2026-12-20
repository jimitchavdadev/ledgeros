from datetime import date
import calendar
from apps.ledger.models import Account, AccountType, FiscalPeriod, NormalBalance, PeriodStatus

STANDARD_COA = [
    ("1000", "Operating Cash", AccountType.ASSET, NormalBalance.DEBIT, True, "Primary business checking account"),
    ("1010", "Reserve Savings", AccountType.ASSET, NormalBalance.DEBIT, True, "Liquid reserve cash account"),
    ("1200", "Accounts Receivable", AccountType.ASSET, NormalBalance.DEBIT, False, "Unpaid customer invoices"),
    ("1400", "Prepaid Expenses", AccountType.ASSET, NormalBalance.DEBIT, False, "Prepaid software and insurance"),
    ("1500", "Office Equipment", AccountType.ASSET, NormalBalance.DEBIT, False, "Hardware and fixtures"),
    ("2000", "Accounts Payable", AccountType.LIABILITY, NormalBalance.CREDIT, False, "Outstanding vendor bills"),
    ("2100", "Accrued Payroll", AccountType.LIABILITY, NormalBalance.CREDIT, False, "Salaries and taxes payable"),
    ("2200", "Sales Tax Payable", AccountType.LIABILITY, NormalBalance.CREDIT, False, "Collected indirect taxes"),
    ("3000", "Owner Equity", AccountType.EQUITY, NormalBalance.CREDIT, False, "Contributed capital"),
    ("3200", "Retained Earnings", AccountType.EQUITY, NormalBalance.CREDIT, False, "Accumulated net earnings"),
    ("4000", "Service Revenue", AccountType.REVENUE, NormalBalance.CREDIT, False, "Core advisory and operations revenue"),
    ("4100", "Subscription Revenue", AccountType.REVENUE, NormalBalance.CREDIT, False, "Recurring platform contracts"),
    ("4900", "Interest Income", AccountType.REVENUE, NormalBalance.CREDIT, False, "Bank and reserve interest"),
    ("5000", "Direct Contractor Costs", AccountType.EXPENSE, NormalBalance.DEBIT, False, "Cost of delivery"),
    ("6000", "Payroll & Benefits", AccountType.EXPENSE, NormalBalance.DEBIT, False, "Staff compensation"),
    ("6100", "Cloud & Software", AccountType.EXPENSE, NormalBalance.DEBIT, False, "Infrastructure and SaaS tools"),
    ("6200", "Office & Rent", AccountType.EXPENSE, NormalBalance.DEBIT, False, "Workspace lease and utilities"),
    ("6300", "Bank & Merchant Fees", AccountType.EXPENSE, NormalBalance.DEBIT, False, "Wire and card processing charges"),
]


def seed_standard_coa(organization) -> list[Account]:
    """Create the default Chart of Accounts and current open fiscal period."""
    accounts = []
    for code, name, acc_type, normal, is_cash, desc in STANDARD_COA:
        acc, _ = Account.objects.get_or_create(
            organization=organization,
            code=code,
            defaults={
                "name": name,
                "account_type": acc_type,
                "normal_balance": normal,
                "is_cash_account": is_cash,
                "description": desc,
            },
        )
        accounts.append(acc)

    today = date.today()
    last_day = calendar.monthrange(today.year, today.month)[1]
    FiscalPeriod.objects.get_or_create(
        organization=organization,
        name=today.strftime("%Y-%m"),
        defaults={
            "start_date": today.replace(day=1),
            "end_date": today.replace(day=last_day),
            "status": PeriodStatus.OPEN,
        },
    )
    return accounts
