import csv
from datetime import date
from django.http import HttpResponse
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.accounts.permissions import HasOrganization
from apps.banking.models import BankTransaction, TxMatchStatus
from apps.ledger.models import EntryStatus, JournalEntry
from apps.ledger.services.statements import (
    build_balance_sheet,
    build_income_statement,
    build_trial_balance,
)


def _parse_date(raw: str | None) -> date | None:
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise DRFValidationError(f"Invalid ISO date '{raw}'; expected YYYY-MM-DD.") from exc


def _csv_safe(value: object) -> object:
    if isinstance(value, str) and value and value[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{value}"
    return value


class TrialBalanceView(APIView):
    permission_classes = [HasOrganization]

    def get(self, request):
        as_of = _parse_date(request.query_params.get("as_of"))
        data = build_trial_balance(request.user.organization, as_of_date=as_of)
        if request.query_params.get("export") == "csv":
            response = HttpResponse(content_type="text/csv")
            response["Content-Disposition"] = 'attachment; filename="trial_balance.csv"'
            writer = csv.writer(response)
            writer.writerow(["Code", "Account", "Type", "Debit", "Credit", "Net Balance"])
            for row in data["rows"]:
                writer.writerow(
                    [_csv_safe(row["code"]), _csv_safe(row["name"]), row["account_type"], row["debit_total"], row["credit_total"], row["net_balance"]]
                )
            return response
        return Response(data)


class IncomeStatementView(APIView):
    permission_classes = [HasOrganization]

    def get(self, request):
        start = _parse_date(request.query_params.get("start_date"))
        end = _parse_date(request.query_params.get("end_date"))
        return Response(
            build_income_statement(request.user.organization, start_date=start, end_date=end)
        )


class BalanceSheetView(APIView):
    permission_classes = [HasOrganization]

    def get(self, request):
        as_of = _parse_date(request.query_params.get("as_of"))
        return Response(build_balance_sheet(request.user.organization, as_of_date=as_of))


class DashboardSummaryView(APIView):
    permission_classes = [HasOrganization]

    def get(self, request):
        org = request.user.organization
        balance_sheet = build_balance_sheet(org)
        income_stmt = build_income_statement(org)
        cash_balance = sum(
            a["net_balance"] for a in balance_sheet["assets"] if a.get("is_cash_account")
        )
        draft_entries = JournalEntry.objects.filter(
            organization=org, status=EntryStatus.DRAFT
        ).count()
        posted_entries = JournalEntry.objects.filter(
            organization=org, status=EntryStatus.POSTED
        ).count()
        unmatched_bank_tx = BankTransaction.objects.filter(
            organization=org, status=TxMatchStatus.UNMATCHED
        ).count()
        return Response(
            {
                "organization": org.name,
                "is_demo": org.is_demo,
                "cash_balance": round(cash_balance, 2),
                "total_revenue": income_stmt["total_revenue"],
                "total_expenses": income_stmt["total_expenses"],
                "net_income": income_stmt["net_income"],
                "total_assets": balance_sheet["total_assets"],
                "total_liabilities": balance_sheet["total_liabilities"],
                "balance_sheet_balanced": balance_sheet["is_balanced"],
                "draft_entries": draft_entries,
                "posted_entries": posted_entries,
                "unmatched_bank_transactions": unmatched_bank_tx,
            }
        )
