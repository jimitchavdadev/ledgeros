from datetime import date
from decimal import Decimal
from django.db.models import Q, Sum
from django.db.models.functions import Coalesce
from apps.ledger.models import Account, AccountType, EntryStatus, NormalBalance

POSTED_STATES = [EntryStatus.POSTED, EntryStatus.REVERSED]


def _round2(val: Decimal) -> float:
    return float(val.quantize(Decimal("0.01")))


def _account_aggregates(organization, *, start_date: date | None = None, end_date: date | None = None):
    line_filter = Q(
        journal_lines__journal_entry__organization=organization,
        journal_lines__journal_entry__status__in=POSTED_STATES,
    )
    if start_date:
        line_filter &= Q(journal_lines__journal_entry__entry_date__gte=start_date)
    if end_date:
        line_filter &= Q(journal_lines__journal_entry__entry_date__lte=end_date)

    rows = list(
        Account.objects.filter(organization=organization)
        .annotate(
            debit_sum=Coalesce(Sum("journal_lines__debit", filter=line_filter), Decimal("0.00")),
            credit_sum=Coalesce(Sum("journal_lines__credit", filter=line_filter), Decimal("0.00")),
        )
        .order_by("code")
        .values("id", "code", "name", "account_type", "normal_balance", "is_cash_account", "debit_sum", "credit_sum")
    )
    out = []
    for r in rows:
        d = r["debit_sum"] or Decimal("0.00")
        c = r["credit_sum"] or Decimal("0.00")
        net = (d - c) if r["normal_balance"] == NormalBalance.DEBIT else (c - d)
        out.append({
            **r,
            "debit_total": d,
            "credit_total": c,
            "net_decimal": net,
            "net_balance": _round2(net),
        })
    return out


def build_trial_balance(organization, *, as_of_date: date | None = None) -> dict:
    aggs = _account_aggregates(organization, end_date=as_of_date)
    active = [r for r in aggs if r["debit_total"] != 0 or r["credit_total"] != 0]
    total_debits = sum((r["debit_total"] for r in active), Decimal("0.00"))
    total_credits = sum((r["credit_total"] for r in active), Decimal("0.00"))
    rows = [
        {
            "account_id": str(r["id"]),
            "code": r["code"],
            "name": r["name"],
            "account_type": r["account_type"],
            "normal_balance": r["normal_balance"],
            "debit_total": _round2(r["debit_total"]),
            "credit_total": _round2(r["credit_total"]),
            "net_balance": r["net_balance"],
        }
        for r in active
    ]
    return {
        "as_of_date": as_of_date.isoformat() if as_of_date else None,
        "rows": rows,
        "total_debits": _round2(total_debits),
        "total_credits": _round2(total_credits),
        "is_balanced": total_debits == total_credits,
    }


def build_income_statement(organization, *, start_date: date | None = None, end_date: date | None = None) -> dict:
    aggs = _account_aggregates(organization, start_date=start_date, end_date=end_date)
    revs = [r for r in aggs if r["account_type"] == AccountType.REVENUE and r["net_decimal"] != 0]
    exps = [r for r in aggs if r["account_type"] == AccountType.EXPENSE and r["net_decimal"] != 0]
    total_rev = sum((r["net_decimal"] for r in revs), Decimal("0.00"))
    total_exp = sum((r["net_decimal"] for r in exps), Decimal("0.00"))
    return {
        "start_date": start_date.isoformat() if start_date else None,
        "end_date": end_date.isoformat() if end_date else None,
        "revenues": [{"code": r["code"], "name": r["name"], "net_balance": r["net_balance"]} for r in revs],
        "expenses": [{"code": r["code"], "name": r["name"], "net_balance": r["net_balance"]} for r in exps],
        "total_revenue": _round2(total_rev),
        "total_expenses": _round2(total_exp),
        "net_income": _round2(total_rev - total_exp),
    }


def build_balance_sheet(organization, *, as_of_date: date | None = None) -> dict:
    aggs = _account_aggregates(organization, end_date=as_of_date)
    assets = [r for r in aggs if r["account_type"] == AccountType.ASSET and r["net_decimal"] != 0]
    liabs = [r for r in aggs if r["account_type"] == AccountType.LIABILITY and r["net_decimal"] != 0]
    eqs = [r for r in aggs if r["account_type"] == AccountType.EQUITY and r["net_decimal"] != 0]
    income_stmt = build_income_statement(organization, end_date=as_of_date)
    net_inc = Decimal(str(income_stmt["net_income"]))

    equity_rows = [{"code": r["code"], "name": r["name"], "net_balance": r["net_balance"]} for r in eqs]
    if net_inc != 0:
        equity_rows.append({"code": "NET-INC", "name": "Current Period Net Income", "net_balance": _round2(net_inc)})

    total_assets = sum((r["net_decimal"] for r in assets), Decimal("0.00"))
    total_liab = sum((r["net_decimal"] for r in liabs), Decimal("0.00"))
    total_eq = sum((r["net_decimal"] for r in eqs), Decimal("0.00")) + net_inc
    return {
        "as_of_date": as_of_date.isoformat() if as_of_date else None,
        "assets": [
            {"code": r["code"], "name": r["name"], "net_balance": r["net_balance"], "is_cash_account": r["is_cash_account"]}
            for r in assets
        ],
        "liabilities": [{"code": r["code"], "name": r["name"], "net_balance": r["net_balance"]} for r in liabs],
        "equity": equity_rows,
        "total_assets": _round2(total_assets),
        "total_liabilities": _round2(total_liab),
        "total_equity": _round2(total_eq),
        "liabilities_plus_equity": _round2(total_liab + total_eq),
        "is_balanced": total_assets == (total_liab + total_eq),
    }
