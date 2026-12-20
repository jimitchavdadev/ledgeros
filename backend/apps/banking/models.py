import uuid
from django.conf import settings
from django.db import models


class BankImportBatch(models.Model):
    """Tracks a single CSV bank statement upload and async matching job."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        "accounts.Organization", on_delete=models.CASCADE, related_name="bank_batches"
    )
    cash_account = models.ForeignKey(
        "ledger.Account", on_delete=models.PROTECT, related_name="bank_batches"
    )
    filename = models.CharField(max_length=180)
    imported_count = models.PositiveIntegerField(default=0)
    skipped_duplicates = models.PositiveIntegerField(default=0)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    matching_status = models.CharField(max_length=24, default="PENDING")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class TxMatchStatus(models.TextChoices):
    UNMATCHED = "UNMATCHED", "Unmatched"
    SUGGESTED = "SUGGESTED", "Suggested"
    MATCHED = "MATCHED", "Matched"
    EXCLUDED = "EXCLUDED", "Excluded"


class BankTransaction(models.Model):
    """Normalized bank statement line imported via CSV."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        "accounts.Organization", on_delete=models.CASCADE, related_name="bank_transactions"
    )
    batch = models.ForeignKey(
        BankImportBatch, on_delete=models.CASCADE, related_name="transactions"
    )
    cash_account = models.ForeignKey(
        "ledger.Account", on_delete=models.PROTECT, related_name="bank_transactions"
    )
    tx_date = models.DateField(db_index=True)
    description = models.CharField(max_length=255)
    reference = models.CharField(max_length=80, blank=True, default="")
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    fingerprint = models.CharField(max_length=64)
    status = models.CharField(
        max_length=16, choices=TxMatchStatus.choices, default=TxMatchStatus.UNMATCHED
    )
    suggested_line = models.ForeignKey(
        "ledger.JournalLine",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="suggested_for_bank_tx",
    )
    suggestion_score = models.FloatField(null=True, blank=True)
    suggestion_reason = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("organization", "fingerprint")]
        ordering = ["-tx_date", "-created_at"]
        indexes = [models.Index(fields=["organization", "status", "-tx_date"])]


class ReconciliationMatch(models.Model):
    """Confirmed 1-to-1 link between a bank transaction and a GL journal line."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        "accounts.Organization", on_delete=models.CASCADE, related_name="reconciliations"
    )
    bank_transaction = models.OneToOneField(
        BankTransaction, on_delete=models.CASCADE, related_name="reconciliation"
    )
    journal_line = models.OneToOneField(
        "ledger.JournalLine", on_delete=models.PROTECT, related_name="reconciliation"
    )
    matched_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    confidence_score = models.FloatField(default=1.0)
    note = models.CharField(max_length=255, blank=True, default="")
    matched_at = models.DateTimeField(auto_now_add=True)
