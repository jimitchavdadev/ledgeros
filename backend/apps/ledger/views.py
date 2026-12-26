from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.accounts.permissions import CanDraftOrViewLedger, CanPostOrReconcile
from apps.audit.services import record_audit_event
from apps.ledger.models import Account, FiscalPeriod
from apps.ledger.serializers import AccountSerializer, FiscalPeriodSerializer
from apps.ledger.services.periods import close_fiscal_period


class AccountViewSet(viewsets.ModelViewSet):
    serializer_class = AccountSerializer
    permission_classes = [CanDraftOrViewLedger]
    filterset_fields = ["account_type", "is_active", "is_cash_account"]

    def get_permissions(self):
        if self.action in {"update", "partial_update", "destroy"}:
            return [CanPostOrReconcile()]
        return [CanDraftOrViewLedger()]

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

    def perform_update(self, serializer):
        acc = serializer.save()
        record_audit_event(
            organization=self.request.user.organization,
            actor=self.request.user,
            action="ACCOUNT_UPDATED",
            entity_type="Account",
            entity_id=acc.id,
            summary=f"Updated account {acc.code} {acc.name}",
        )

    def destroy(self, request, *args, **kwargs):
        acc = self.get_object()
        if acc.journal_lines.exists() or acc.bank_transactions.exists():
            return Response(
                {"detail": "Cannot delete an account with journal lines or bank transactions; deactivate it instead."},
                status=status.HTTP_409_CONFLICT,
            )
        code, name, acc_id = acc.code, acc.name, acc.id
        acc.delete()
        record_audit_event(
            organization=request.user.organization,
            actor=request.user,
            action="ACCOUNT_DELETED",
            entity_type="Account",
            entity_id=acc_id,
            summary=f"Deleted account {code} {name}",
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class FiscalPeriodViewSet(viewsets.ModelViewSet):
    serializer_class = FiscalPeriodSerializer
    permission_classes = [CanDraftOrViewLedger]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        return FiscalPeriod.objects.filter(
            organization_id=self.request.user.organization_id
        ).order_by("-start_date")

    def perform_create(self, serializer):
        period = serializer.save(organization=self.request.user.organization)
        record_audit_event(
            organization=self.request.user.organization,
            actor=self.request.user,
            action="PERIOD_CREATED",
            entity_type="FiscalPeriod",
            entity_id=period.id,
            summary=f"Created fiscal period '{period.name}' ({period.start_date} to {period.end_date})",
        )

    @action(detail=True, methods=["post"], permission_classes=[CanPostOrReconcile])
    def close(self, request, pk=None):
        try:
            period = close_fiscal_period(
                period_id=pk,
                organization=request.user.organization,
                actor=request.user,
            )
            return Response(FiscalPeriodSerializer(period).data)
        except FiscalPeriod.DoesNotExist:
            return Response({"detail": "Fiscal period not found."}, status=status.HTTP_404_NOT_FOUND)
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_409_CONFLICT)
