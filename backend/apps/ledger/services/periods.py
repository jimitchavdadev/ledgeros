from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from apps.audit.services import record_audit_event
from apps.ledger.models import EntryStatus, FiscalPeriod, JournalEntry, JournalLine, PeriodStatus


@transaction.atomic
def close_fiscal_period(*, period_id, organization, actor) -> FiscalPeriod:
    """Validate and close an open fiscal period, locking further postings."""
    period = FiscalPeriod.objects.select_for_update().get(
        id=period_id, organization=organization
    )
    if period.status == PeriodStatus.CLOSED:
        raise ValidationError(f"Fiscal period '{period.name}' is already closed.")

    draft_count = JournalEntry.objects.filter(
        organization=organization,
        status=EntryStatus.DRAFT,
        entry_date__gte=period.start_date,
        entry_date__lte=period.end_date,
    ).count()
    if draft_count > 0:
        raise ValidationError(
            f"Cannot close period '{period.name}': {draft_count} draft journal entries remain in range."
        )

    totals = JournalLine.objects.filter(
        journal_entry__organization=organization,
        journal_entry__status__in=[EntryStatus.POSTED, EntryStatus.REVERSED],
        journal_entry__entry_date__gte=period.start_date,
        journal_entry__entry_date__lte=period.end_date,
    ).aggregate(debits=Sum("debit"), credits=Sum("credit"))
    debits = totals["debits"] or Decimal("0.00")
    credits = totals["credits"] or Decimal("0.00")
    if debits != credits:
        raise ValidationError(
            f"Period '{period.name}' trial balance does not match: {debits} != {credits}."
        )

    period.status = PeriodStatus.CLOSED
    period.closed_by = actor
    period.closed_at = timezone.now()
    period.save(update_fields=["status", "closed_by", "closed_at"])

    record_audit_event(
        organization=organization,
        actor=actor,
        action="PERIOD_CLOSED",
        entity_type="FiscalPeriod",
        entity_id=period.id,
        summary=f"Closed fiscal period '{period.name}' ({period.start_date} to {period.end_date})",
        metadata={"period_debits": str(debits), "period_credits": str(credits)},
    )
    return period
