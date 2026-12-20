from rest_framework import serializers
from apps.banking.models import BankImportBatch, BankTransaction, ReconciliationMatch
from apps.ledger.models import JournalLine


class BankImportBatchSerializer(serializers.ModelSerializer):
    cash_account_name = serializers.CharField(source="cash_account.name", read_only=True)

    class Meta:
        model = BankImportBatch
        fields = [
            "id",
            "cash_account",
            "cash_account_name",
            "filename",
            "imported_count",
            "skipped_duplicates",
            "matching_status",
            "created_at",
        ]


class CandidateLineSerializer(serializers.ModelSerializer):
    entry_number = serializers.CharField(source="journal_entry.entry_number", read_only=True)
    entry_date = serializers.DateField(source="journal_entry.entry_date", read_only=True)
    entry_description = serializers.CharField(source="journal_entry.description", read_only=True)
    net_amount = serializers.SerializerMethodField()

    class Meta:
        model = JournalLine
        fields = [
            "id",
            "entry_number",
            "entry_date",
            "entry_description",
            "debit",
            "credit",
            "net_amount",
            "memo",
        ]

    def get_net_amount(self, obj) -> str:
        return f"{(obj.debit - obj.credit):.2f}"


class BankTransactionSerializer(serializers.ModelSerializer):
    suggested_line_detail = CandidateLineSerializer(source="suggested_line", read_only=True)
    cash_account_code = serializers.CharField(source="cash_account.code", read_only=True)

    class Meta:
        model = BankTransaction
        fields = [
            "id",
            "batch",
            "cash_account",
            "cash_account_code",
            "tx_date",
            "description",
            "reference",
            "amount",
            "status",
            "suggested_line",
            "suggested_line_detail",
            "suggestion_score",
            "suggestion_reason",
            "created_at",
        ]


class ReconciliationMatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReconciliationMatch
        fields = [
            "id",
            "bank_transaction",
            "journal_line",
            "confidence_score",
            "note",
            "matched_at",
        ]
