from django.urls import path
from apps.banking.views import (
    AdjustAndMatchView,
    BankBatchListUploadView,
    BankTransactionListView,
    BankTxCandidatesView,
    ConfirmReconciliationView,
)

urlpatterns = [
    path("batches/", BankBatchListUploadView.as_view(), name="bank-batches"),
    path("transactions/", BankTransactionListView.as_view(), name="bank-transactions"),
    path("transactions/<uuid:pk>/candidates/", BankTxCandidatesView.as_view(), name="bank-tx-candidates"),
    path("transactions/<uuid:pk>/reconcile/", ConfirmReconciliationView.as_view(), name="bank-tx-reconcile"),
    path("transactions/<uuid:pk>/adjust/", AdjustAndMatchView.as_view(), name="bank-tx-adjust"),
]
