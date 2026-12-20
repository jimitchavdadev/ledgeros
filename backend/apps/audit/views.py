from rest_framework import generics
from apps.accounts.permissions import HasOrganization
from apps.audit.models import AuditEvent
from apps.audit.serializers import AuditEventSerializer


class AuditEventListView(generics.ListAPIView):
    """Read-only paginated audit trail scoped to the caller's organization."""

    serializer_class = AuditEventSerializer
    permission_classes = [HasOrganization]
    filterset_fields = ["action", "entity_type"]

    def get_queryset(self):
        return AuditEvent.objects.filter(
            organization_id=self.request.user.organization_id
        ).order_by("-created_at")
