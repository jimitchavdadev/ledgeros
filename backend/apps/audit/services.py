from typing import Any
from apps.audit.models import AuditEvent


def record_audit_event(
    *,
    organization,
    actor,
    action: str,
    entity_type: str,
    entity_id: Any,
    summary: str,
    metadata: dict[str, Any] | None = None,
) -> AuditEvent:
    """Append an immutable audit log entry for the given organization."""
    return AuditEvent.objects.create(
        organization=organization,
        actor=actor if actor and actor.is_authenticated else None,
        actor_email=getattr(actor, "email", "system@ledgeros.local"),
        actor_role=getattr(actor, "role", "SYSTEM"),
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        summary=summary[:255],
        metadata=metadata or {},
    )
