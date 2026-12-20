from datetime import date
from decimal import Decimal
import pandas as pd
from django.db.models import Q, Sum
from django.db.models.functions import Coalesce
from apps.ledger.models import Account, AccountType, EntryStatus, NormalBalance


POSTED_STATES = [EntryStatus.POSTED, EntryStatus.REVERSED]


def _account_aggregates(organization, *, start_date: date | None = None, end_date: date | None = None):
    line_filter = Q(
        journal_lines__journal_entry__organization=organization,
        journal_lines__journal_entry__status__in=POSTED_STATES,
    )
    if start_date:
        line_filter &= Q(journal_lines__journal_entry__entry_date__gte=start_date)
    if end_date:
        line_filter &= Q(journal_lines__journal_entry__entry_date__lte=end_date)

    rows = (
        Account.objects.filter(organization=organization)
        .annotate(
            debit_sum=Coalesce(Sum("journal_lines__debit", filter=line_filter), Decimal("0.00")),
            credit_sum=Coalesce(Sum("journal_lines__credit", filter=line_filter), Decimal("0.00")),
        )
        .order_by("code")
        .values("id", "code", "name", "account_type", "normal_balance", "debit_sum", "credit_sum")
    )
    df = pd.DataFrame(list(rows))
    if df.empty:
        return df
    df["debit_total"] = df["debit_sum"].apply(lambda x: round(float(x), 2))
    df["credit_total"] = df["credit_sum"].apply(lambda x: round(float(x), 2))
    df["net_balance"] = df.apply(
        lambda r: round(r["debit_total"] - r["credit_total"], 2)
        if r["normal_balance"] == NormalBalance.DEBIT
        else round(r["credit_total"] - r["debit_total"], 2),
        axis=1,
    )
    return df


def build_trial_balance(organization, *, as_of_date: date | None = None) -> dict:
    df = _account_aggregates(organization, end_date=as_of_date)
    if df.empty:
        return {"rows": [], "total_debits": 0.0, "total_credits": 0.0, "is_balanced": True}

    active = df[(df["debit_total"] != 0) | (df["credit_total"] != 0)]
    total_debits = round(float(active["debit_total"].sum()), 2)
    total_credits = round(float(active["credit_total"].sum()), 2)
    rows = [
        {
            "account_id": str(r["id"]),
            "code": r["code"],
            "name": r["name"],
            "account_type": r["account_type"],
            "normal_balance": r["normal_balance"],
            "debit_total": r["debit_total"],
            "credit_total": r["credit_total"],
            "net_balance": r["net_balance"],
        }
        for _, r in active.iterrows()
    ]
    return {
        "as_of_date": as_of_date.isoformat() if as_of_date else None,
        "rows": rows,
        "total_debits": total_debits,
        "total_credits": total_credits,
        "is_balanced": abs(total_debits - total_credits) < 0.005,
    }


def build_income_statement(organization, *, start_date: date | None = None, end_date: date | None = None) -> dict:
    df = _account_aggregates(organization, start_date=start_date, end_date=end_date)
    if df.empty:
        return {"revenues": [], "expenses": [], "total_revenue": 0.0, "total_expenses": 0.0, "net_income": 0.0}

    rev_df = df[(df["account_type"] == AccountType.REVENUE) & (df["net_balance"] != 0)]
    exp_df = df[(df["account_type"] == AccountType.EXPENSE) & (df["net_balance"] != 0)]
    total_revenue = round(float(rev_df["net_balance"].sum()), 2)
    total_expenses = round(float(exp_df["net_balance"].sum()), 2)
    return {
        "start_date": start_date.isoformat() if start_date else None,
        "end_date": end_date.isoformat() if end_date else None,
        "revenues": rev_df[["code", "name", "net_balance"]].to_dict("records"),
        "expenses": exp_df[["code", "name", "net_balance"]].to_dict("records"),
        "total_revenue": total_revenue,
        "total_expenses": total_expenses,
        "net_income": round(total_revenue - total_expenses, 2),
    }


def build_balance_sheet(organization, *, as_of_date: date | None = None) -> dict:
    df = _account_aggregates(organization, end_date=as_of_date)
    if df.empty:
        return {
            "assets": [],
            "liabilities": [],
            "equity": [],
            "total_assets": 0.0,
            "total_liabilities": 0.0,
            "total_equity": 0.0,
            "is_balanced": True,
        }

    assets_df = df[(df["account_type"] == AccountType.ASSET) & (df["net_balance"] != 0)]
    liab_df = df[(df["account_type"] == AccountType.LIABILITY) & (df["net_balance"] != 0)]
    eq_df = df[(df["account_type"] == AccountType.EQUITY) & (df["net_balance"] != 0)]
    income_stmt = build_income_statement(organization, end_date=as_of_date)
    net_income = income_stmt["net_income"]

    equity_rows = eq_df[["code", "name", "net_balance"]].to_dict("records")
    if net_income != 0:
        equity_rows.append({"code": "NET-INC", "name": "Current Period Net Income", "net_balance": net_income})

    total_assets = round(float(assets_df["net_balance"].sum()), 2)
    total_liabilities = round(float(liab_df["net_balance"].sum()), 2)
    total_equity = round(sum(row["net_balance"] for row in equity_rows), 2)
    return {
        "as_of_date": as_of_date.isoformat() if as_of_date else None,
        "assets": assets_df[["code", "name", "net_balance"]].to_dict("records"),
        "liabilities": liab_df[["code", "name", "net_balance"]].to_dict("records"),
        "equity": equity_rows,
        "total_assets": total_assets,
        "total_liabilities": total_liabilities,
        "total_equity": total_equity,
        "liabilities_plus_equity": round(total_liabilities + total_equity, 2),
        "is_balanced": abs(total_assets - (total_liabilities + total_equity)) < 0.005,
    }
