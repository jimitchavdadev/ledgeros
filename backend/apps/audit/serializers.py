from rest_framework import serializers
from apps.audit.models import AuditEvent


class AuditEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditEvent
        fields = [
            "id",
            "actor_email",
            "actor_role",
            "action",
            "entity_type",
            "entity_id",
            "summary",
            "metadata",
            "created_at",
        ]
        read_only_fields = fields
