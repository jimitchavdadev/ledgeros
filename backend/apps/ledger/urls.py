from django.urls import include, path
from rest_framework.routers import DefaultRouter
from apps.ledger.statement_views import (
    BalanceSheetView,
    DashboardSummaryView,
    IncomeStatementView,
    TrialBalanceView,
)
from apps.ledger.journal_views import JournalEntryViewSet
from apps.ledger.views import AccountViewSet, FiscalPeriodViewSet

router = DefaultRouter()
router.register("accounts", AccountViewSet, basename="ledger-account")
router.register("periods", FiscalPeriodViewSet, basename="ledger-period")
router.register("journals", JournalEntryViewSet, basename="ledger-journal")

urlpatterns = [
    path("", include(router.urls)),
    path("statements/trial-balance/", TrialBalanceView.as_view(), name="trial-balance"),
    path("statements/income-statement/", IncomeStatementView.as_view(), name="income-statement"),
    path("statements/balance-sheet/", BalanceSheetView.as_view(), name="balance-sheet"),
    path("summary/", DashboardSummaryView.as_view(), name="ledger-summary"),
]
