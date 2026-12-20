from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.accounts.permissions import CanDraftOrViewLedger, CanPostOrReconcile
from apps.audit.services import record_audit_event
from apps.ledger.models import Account, EntryStatus, FiscalPeriod, JournalEntry, JournalLine
from apps.ledger.serializers import (
    AccountSerializer,
    FiscalPeriodSerializer,
    JournalEntryCreateSerializer,
    JournalEntryReadSerializer,
)
from apps.ledger.services.periods import close_fiscal_period
from apps.ledger.services.posting import (
    check_period_open,
    create_journal_entry,
    post_journal_entry,
    reverse_journal_entry,
    validate_lines_payload,
)


class AccountViewSet(viewsets.ModelViewSet):
    serializer_class = AccountSerializer
    permission_classes = [CanDraftOrViewLedger]
    filterset_fields = ["account_type", "is_active", "is_cash_account"]

    def get_queryset(self):
        return Account.objects.filter(
            organization_id=self.request.user.organization_id
        ).order_by("code")

    def perform_create(self, serializer):
        acc = serializer.save(organization=self.request.user.organization)
        record_audit_event(
            organization=self.request.user.organization,
            actor=self.request.user,
            action="ACCOUNT_CREATED",
            entity_type="Account",
            entity_id=acc.id,
            summary=f"Created account {acc.code} {acc.name}",
        )


class FiscalPeriodViewSet(viewsets.ModelViewSet):
    serializer_class = FiscalPeriodSerializer
    permission_classes = [CanDraftOrViewLedger]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        return FiscalPeriod.objects.filter(
            organization_id=self.request.user.organization_id
        ).order_by("-start_date")

    def perform_create(self, serializer):
        serializer.save(organization=self.request.user.organization)

    @action(detail=True, methods=["post"], permission_classes=[CanPostOrReconcile])
    def close(self, request, pk=None):
        try:
            period = close_fiscal_period(
                period_id=pk,
                organization=request.user.organization,
                actor=request.user,
            )
            return Response(FiscalPeriodSerializer(period).data)
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_409_CONFLICT)


class JournalEntryViewSet(viewsets.ModelViewSet):
    permission_classes = [CanDraftOrViewLedger]
    filterset_fields = ["status", "entry_date"]

    def get_queryset(self):
        return (
            JournalEntry.objects.filter(organization_id=self.request.user.organization_id)
            .select_related("created_by", "posted_by", "period")
            .prefetch_related("lines__account")
            .order_by("-entry_date", "-created_at")
        )

    def get_serializer_class(self):
        if self.action in {"create", "update", "partial_update"}:
            return JournalEntryCreateSerializer
        return JournalEntryReadSerializer

    def create(self, request, *args, **kwargs):
        serializer = JournalEntryCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            entry = create_journal_entry(
                organization=request.user.organization,
                actor=request.user,
                entry_date=data["entry_date"],
                description=data["description"],
                reference=data.get("reference", ""),
                lines_data=data["lines"],
            )
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            JournalEntryReadSerializer(self.get_queryset().get(pk=entry.pk)).data,
            status=status.HTTP_201_CREATED,
        )

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        entry = self.get_object()
        if entry.status != EntryStatus.DRAFT:
            return Response(
                {"detail": "Posted or reversed entries are immutable."},
                status=status.HTTP_409_CONFLICT,
            )
        serializer = JournalEntryCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            validate_lines_payload(request.user.organization, data["lines"])
            period = check_period_open(request.user.organization, data["entry_date"])
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_400_BAD_REQUEST)

        entry.entry_date = data["entry_date"]
        entry.description = data["description"].strip()
        entry.reference = data.get("reference", "").strip()
        entry.period = period
        entry.save()
        entry.lines.all().delete()
        JournalLine.objects.bulk_create(
            [
                JournalLine(
                    journal_entry=entry,
                    account_id=item["account_id"],
                    debit=item["debit"],
                    credit=item["credit"],
                    memo=item.get("memo", "").strip(),
                )
                for item in data["lines"]
            ]
        )
        return Response(JournalEntryReadSerializer(self.get_queryset().get(pk=entry.pk)).data)

    def destroy(self, request, *args, **kwargs):
        entry = self.get_object()
        if entry.status != EntryStatus.DRAFT:
            return Response(
                {"detail": "Posted or reversed entries cannot be deleted; create a reversal."},
                status=status.HTTP_409_CONFLICT,
            )
        entry.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"], permission_classes=[CanPostOrReconcile])
    def post_entry(self, request, pk=None):
        try:
            entry = post_journal_entry(
                entry_id=pk, organization=request.user.organization, actor=request.user
            )
            return Response(JournalEntryReadSerializer(self.get_queryset().get(pk=entry.pk)).data)
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_409_CONFLICT)

    @action(detail=True, methods=["post"], permission_classes=[CanPostOrReconcile])
    def reverse(self, request, pk=None):
        try:
            reversal = reverse_journal_entry(
                entry_id=pk, organization=request.user.organization, actor=request.user
            )
            return Response(
                JournalEntryReadSerializer(self.get_queryset().get(pk=reversal.pk)).data,
                status=status.HTTP_201_CREATED,
            )
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_409_CONFLICT)
