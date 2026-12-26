from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.accounts.permissions import CanDraftOrViewLedger, CanPostOrReconcile, HasOrganization
from apps.banking.models import BankImportBatch, BankTransaction
from apps.banking.serializers import (
    BankImportBatchSerializer,
    BankTransactionSerializer,
    CandidateLineSerializer,
    ReconciliationMatchSerializer,
)
from apps.banking.services.csv_parser import ingest_bank_csv
from apps.banking.services.matcher import (
    confirm_reconciliation,
    create_adjustment_and_match,
    run_auto_matching_for_batch,
    score_candidate,
)
from apps.banking.tasks import run_auto_matching_task
from apps.ledger.models import Account, EntryStatus, JournalLine


class BankBatchListUploadView(APIView):
    permission_classes = [CanDraftOrViewLedger]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request):
        batches = (
            BankImportBatch.objects.filter(organization_id=request.user.organization_id)
            .select_related("cash_account")
            .order_by("-created_at")
        )
        return Response(BankImportBatchSerializer(batches, many=True).data)

    def post(self, request):
        cash_account_id = request.data.get("cash_account_id")
        if not cash_account_id:
            return Response({"detail": "cash_account_id is required."}, status=status.HTTP_400_BAD_REQUEST)
        cash_account = get_object_or_404(
            Account, id=cash_account_id, organization=request.user.organization
        )
        uploaded = request.FILES.get("file")
        if uploaded:
            csv_bytes = uploaded.read()
            filename = uploaded.name
        elif "csv_content" in request.data:
            csv_bytes = str(request.data["csv_content"]).encode("utf-8")
            filename = str(request.data.get("filename", "inline_import.csv"))
        else:
            return Response({"detail": "Provide 'file' or 'csv_content'."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            batch = ingest_bank_csv(
                organization=request.user.organization,
                cash_account=cash_account,
                actor=request.user,
                filename=filename,
                csv_bytes=csv_bytes,
            )
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_400_BAD_REQUEST)

        try:
            run_auto_matching_task.delay(str(batch.id))
        except Exception:
            run_auto_matching_for_batch(batch.id)

        batch.refresh_from_db()
        return Response(BankImportBatchSerializer(batch).data, status=status.HTTP_201_CREATED)


class BankTransactionListView(generics.ListAPIView):
    serializer_class = BankTransactionSerializer
    permission_classes = [HasOrganization]
    filterset_fields = ["status", "batch", "cash_account"]

    def get_queryset(self):
        return (
            BankTransaction.objects.filter(organization_id=self.request.user.organization_id)
            .select_related("cash_account", "suggested_line__journal_entry")
            .order_by("-tx_date", "-created_at")
        )


class BankTxCandidatesView(APIView):
    permission_classes = [HasOrganization]

    def get(self, request, pk):
        tx = get_object_or_404(BankTransaction, pk=pk, organization=request.user.organization)
        lines = JournalLine.objects.filter(
            account=tx.cash_account,
            is_reconciled=False,
            journal_entry__organization=request.user.organization,
            journal_entry__status=EntryStatus.POSTED,
        ).select_related("journal_entry")

        candidates = []
        for line in lines:
            scored = score_candidate(tx, line)
            if scored:
                payload = CandidateLineSerializer(line).data
                payload["score"] = scored[0]
                payload["reason"] = scored[1]
                candidates.append(payload)
        candidates.sort(key=lambda item: item["score"], reverse=True)
        return Response(candidates)


class ConfirmReconciliationView(APIView):
    permission_classes = [CanPostOrReconcile]

    def post(self, request, pk):
        journal_line_id = request.data.get("journal_line_id")
        if not journal_line_id:
            return Response({"detail": "journal_line_id is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            match = confirm_reconciliation(
                bank_tx_id=pk,
                journal_line_id=journal_line_id,
                organization=request.user.organization,
                actor=request.user,
                note=request.data.get("note", ""),
            )
            return Response(ReconciliationMatchSerializer(match).data, status=status.HTTP_201_CREATED)
        except (BankTransaction.DoesNotExist, JournalLine.DoesNotExist):
            return Response({"detail": "Bank transaction or journal line not found."}, status=status.HTTP_404_NOT_FOUND)
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_409_CONFLICT)


class AdjustAndMatchView(APIView):
    permission_classes = [CanPostOrReconcile]

    def post(self, request, pk):
        counter_account_id = request.data.get("counter_account_id")
        if not counter_account_id:
            return Response({"detail": "counter_account_id is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            match = create_adjustment_and_match(
                bank_tx_id=pk,
                counter_account_id=counter_account_id,
                organization=request.user.organization,
                actor=request.user,
                description=request.data.get("description"),
            )
            return Response(ReconciliationMatchSerializer(match).data, status=status.HTTP_201_CREATED)
        except (BankTransaction.DoesNotExist, Account.DoesNotExist):
            return Response({"detail": "Bank transaction or counter account not found."}, status=status.HTTP_404_NOT_FOUND)
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_409_CONFLICT)
