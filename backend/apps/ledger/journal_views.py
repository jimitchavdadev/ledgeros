from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.accounts.permissions import CanDraftOrViewLedger, CanPostOrReconcile
from apps.audit.services import record_audit_event
from apps.ledger.models import EntryStatus, JournalEntry, JournalLine
from apps.ledger.serializers import JournalEntryCreateSerializer, JournalEntryReadSerializer
from apps.ledger.services.posting import (
    check_period_open,
    create_journal_entry,
    post_journal_entry,
    validate_lines_payload,
)
from apps.ledger.services.reversal import reverse_journal_entry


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
        record_audit_event(
            organization=request.user.organization,
            actor=request.user,
            action="JOURNAL_DRAFT_CREATED",
            entity_type="JournalEntry",
            entity_id=entry.id,
            summary=f"Created draft {entry.entry_number}: {entry.description}",
        )
        return Response(
            JournalEntryReadSerializer(self.get_queryset().get(pk=entry.pk)).data,
            status=status.HTTP_201_CREATED,
        )

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        entry = self.get_object()
        if entry.status != EntryStatus.DRAFT:
            return Response({"detail": "Posted or reversed entries are immutable."}, status=status.HTTP_409_CONFLICT)
        serializer = JournalEntryCreateSerializer(data=request.data, partial=kwargs.get("partial", False))
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        new_date = data.get("entry_date", entry.entry_date)
        new_lines = data.get("lines")
        try:
            if new_lines is not None:
                validate_lines_payload(request.user.organization, new_lines)
            period = check_period_open(request.user.organization, new_date)
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_400_BAD_REQUEST)

        entry.entry_date = new_date
        if "description" in data:
            entry.description = data["description"].strip()
        if "reference" in data:
            entry.reference = data["reference"].strip()
        entry.period = period
        entry.save()
        if new_lines is not None:
            entry.lines.all().delete()
            JournalLine.objects.bulk_create([
                JournalLine(
                    journal_entry=entry,
                    account_id=item["account_id"],
                    debit=item["debit"],
                    credit=item["credit"],
                    memo=item.get("memo", "").strip(),
                )
                for item in new_lines
            ])
        record_audit_event(
            organization=request.user.organization,
            actor=request.user,
            action="JOURNAL_DRAFT_UPDATED",
            entity_type="JournalEntry",
            entity_id=entry.id,
            summary=f"Updated draft {entry.entry_number}",
        )
        return Response(JournalEntryReadSerializer(self.get_queryset().get(pk=entry.pk)).data)

    def destroy(self, request, *args, **kwargs):
        entry = self.get_object()
        if entry.status != EntryStatus.DRAFT:
            return Response(
                {"detail": "Posted or reversed entries cannot be deleted; create a reversal."},
                status=status.HTTP_409_CONFLICT,
            )
        num, eid = entry.entry_number, entry.id
        entry.delete()
        record_audit_event(
            organization=request.user.organization,
            actor=request.user,
            action="JOURNAL_DRAFT_DELETED",
            entity_type="JournalEntry",
            entity_id=eid,
            summary=f"Deleted draft {num}",
        )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"], permission_classes=[CanPostOrReconcile])
    def post_entry(self, request, pk=None):
        try:
            entry = post_journal_entry(entry_id=pk, organization=request.user.organization, actor=request.user)
            return Response(JournalEntryReadSerializer(self.get_queryset().get(pk=entry.pk)).data)
        except JournalEntry.DoesNotExist:
            return Response({"detail": "Journal entry not found."}, status=status.HTTP_404_NOT_FOUND)
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_409_CONFLICT)

    @action(detail=True, methods=["post"], permission_classes=[CanPostOrReconcile])
    def reverse(self, request, pk=None):
        try:
            reversal = reverse_journal_entry(entry_id=pk, organization=request.user.organization, actor=request.user)
            return Response(
                JournalEntryReadSerializer(self.get_queryset().get(pk=reversal.pk)).data,
                status=status.HTTP_201_CREATED,
            )
        except JournalEntry.DoesNotExist:
            return Response({"detail": "Journal entry not found."}, status=status.HTTP_404_NOT_FOUND)
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_409_CONFLICT)
