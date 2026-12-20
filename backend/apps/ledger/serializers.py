from decimal import Decimal
from rest_framework import serializers
from apps.ledger.models import Account, FiscalPeriod, JournalEntry, JournalLine


class AccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = Account
        fields = [
            "id",
            "code",
            "name",
            "account_type",
            "normal_balance",
            "parent",
            "is_cash_account",
            "is_active",
            "description",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def validate_code(self, value: str) -> str:
        org = self.context["request"].user.organization
        qs = Account.objects.filter(organization=org, code=value.strip())
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Account code already exists in this organization.")
        return value.strip()


class FiscalPeriodSerializer(serializers.ModelSerializer):
    closed_by_email = serializers.EmailField(source="closed_by.email", read_only=True)

    class Meta:
        model = FiscalPeriod
        fields = [
            "id",
            "name",
            "start_date",
            "end_date",
            "status",
            "closed_by_email",
            "closed_at",
        ]
        read_only_fields = ["id", "status", "closed_by_email", "closed_at"]

    def validate(self, attrs):
        start = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end = attrs.get("end_date", getattr(self.instance, "end_date", None))
        if start and end and start > end:
            raise serializers.ValidationError("start_date must precede end_date.")
        return attrs


class JournalLineReadSerializer(serializers.ModelSerializer):
    account_code = serializers.CharField(source="account.code", read_only=True)
    account_name = serializers.CharField(source="account.name", read_only=True)

    class Meta:
        model = JournalLine
        fields = [
            "id",
            "account",
            "account_code",
            "account_name",
            "debit",
            "credit",
            "memo",
            "is_reconciled",
        ]


class JournalLineWriteSerializer(serializers.Serializer):
    account_id = serializers.UUIDField()
    debit = serializers.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    credit = serializers.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    memo = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")


class JournalEntryReadSerializer(serializers.ModelSerializer):
    lines = JournalLineReadSerializer(many=True, read_only=True)
    created_by_email = serializers.EmailField(source="created_by.email", read_only=True)
    posted_by_email = serializers.EmailField(source="posted_by.email", read_only=True)
    total_debit = serializers.SerializerMethodField()

    class Meta:
        model = JournalEntry
        fields = [
            "id",
            "entry_number",
            "entry_date",
            "description",
            "reference",
            "status",
            "period",
            "created_by_email",
            "posted_by_email",
            "posted_at",
            "reversal_of",
            "is_closing_entry",
            "total_debit",
            "lines",
            "created_at",
        ]

    def get_total_debit(self, obj) -> str:
        total = sum((line.debit for line in obj.lines.all()), Decimal("0.00"))
        return f"{total:.2f}"


class JournalEntryCreateSerializer(serializers.Serializer):
    entry_date = serializers.DateField()
    description = serializers.CharField(max_length=255)
    reference = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")
    lines = JournalLineWriteSerializer(many=True)
