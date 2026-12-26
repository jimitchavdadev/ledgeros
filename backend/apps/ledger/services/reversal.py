from datetime import date
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from apps.audit.services import record_audit_event
from apps.banking.models import ReconciliationMatch, TxMatchStatus
from apps.ledger.models import EntryStatus, JournalEntry, JournalLine
from apps.ledger.services.posting import check_period_open, next_entry_number


@transaction.atomic
def reverse_journal_entry(
    *, entry_id, organization, actor, reversal_date: date | None = None
) -> JournalEntry:
    original = JournalEntry.objects.select_for_update().get(id=entry_id, organization=organization)
    if original.status != EntryStatus.POSTED:
        raise ValidationError("Only POSTED journal entries can be reversed.")
    if JournalEntry.objects.filter(reversal_of=original).exists():
        raise ValidationError("This journal entry has already been reversed.")

    target_date = reversal_date or timezone.now().date()
    period = check_period_open(organization, target_date)
    reversal = JournalEntry.objects.create(
        organization=organization,
        entry_number=next_entry_number(organization, target_date),
        entry_date=target_date,
        description=f"Reversal of {original.entry_number}: {original.description}"[:255],
        reference=f"REV-{original.entry_number}",
        status=EntryStatus.POSTED,
        period=period,
        created_by=actor,
        posted_by=actor,
        posted_at=timezone.now(),
        reversal_of=original,
    )
    JournalLine.objects.bulk_create([
        JournalLine(
            journal_entry=reversal,
            account=line.account,
            debit=line.credit,
            credit=line.debit,
            memo=f"Reversal: {line.memo}"[:200],
        )
        for line in original.lines.all()
    ])
    original.status = EntryStatus.REVERSED
    original.save(update_fields=["status"])

    reconciled_lines = list(original.lines.filter(is_reconciled=True))
    unreconciled_txs = 0
    if reconciled_lines:
        matches = list(
            ReconciliationMatch.objects.select_for_update()
            .select_related("bank_transaction")
            .filter(journal_line__in=reconciled_lines)
        )
        for match in matches:
            tx = match.bank_transaction
            tx.status = TxMatchStatus.UNMATCHED
            tx.suggested_line = None
            tx.suggestion_score = None
            tx.suggestion_reason = ""
            tx.save(update_fields=["status", "suggested_line", "suggestion_score", "suggestion_reason"])
            match.delete()
            unreconciled_txs += 1
        JournalLine.objects.filter(id__in=[ln.id for ln in reconciled_lines]).update(
            is_reconciled=False, reconciled_at=None
        )

    record_audit_event(
        organization=organization,
        actor=actor,
        action="JOURNAL_REVERSED",
        entity_type="JournalEntry",
        entity_id=original.id,
        summary=f"Reversed {original.entry_number} via {reversal.entry_number}",
        metadata={
            "original": original.entry_number,
            "reversal": reversal.entry_number,
            "unreconciled_bank_txs": unreconciled_txs,
        },
    )
    return reversal
