from datetime import date
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from apps.audit.services import record_audit_event
from apps.ledger.models import (
    Account,
    EntryStatus,
    FiscalPeriod,
    JournalEntry,
    JournalLine,
    PeriodStatus,
)


def next_entry_number(organization, entry_date: date) -> str:
    prefix = f"JE-{entry_date.year}-"
    existing = (
        JournalEntry.objects.filter(organization=organization, entry_number__startswith=prefix)
        .order_by("-entry_number")
        .values_list("entry_number", flat=True)
        .first()
    )
    seq = int(existing.split("-")[-1]) + 1 if existing else 1
    return f"{prefix}{seq:04d}"


def check_period_open(organization, entry_date: date) -> FiscalPeriod | None:
    period = FiscalPeriod.objects.filter(
        organization=organization, start_date__lte=entry_date, end_date__gte=entry_date
    ).first()
    if period and period.status == PeriodStatus.CLOSED:
        raise ValidationError(f"Cannot post or modify entries in closed fiscal period '{period.name}'.")
    return period


def validate_lines_payload(organization, lines_data: list[dict]) -> tuple[Decimal, Decimal]:
    if len(lines_data) < 2:
        raise ValidationError("A journal entry requires at least two lines.")

    total_debit = Decimal("0.00")
    total_credit = Decimal("0.00")
    account_ids = {str(item["account_id"]) for item in lines_data}
    valid_count = Account.objects.filter(
        organization=organization, id__in=account_ids, is_active=True
    ).count()
    if valid_count != len(account_ids):
        raise ValidationError("One or more accounts are invalid or inactive.")

    for line in lines_data:
        debit = Decimal(str(line.get("debit", "0.00")))
        credit = Decimal(str(line.get("credit", "0.00")))
        if debit < 0 or credit < 0:
            raise ValidationError("Debit and credit amounts must be non-negative.")
        if (debit > 0 and credit > 0) or (debit == 0 and credit == 0):
            raise ValidationError("Each line must have either a positive debit or a positive credit.")
        total_debit += debit
        total_credit += credit

    if total_debit != total_credit:
        raise ValidationError(f"Journal entry is unbalanced: debits ({total_debit}) != credits ({total_credit}).")
    return total_debit, total_credit


@transaction.atomic
def create_journal_entry(
    *, organization, actor, entry_date: date, description: str,
    lines_data: list[dict], reference: str = "", auto_post: bool = False,
) -> JournalEntry:
    validate_lines_payload(organization, lines_data)
    period = check_period_open(organization, entry_date)
    entry = JournalEntry.objects.create(
        organization=organization,
        entry_number=next_entry_number(organization, entry_date),
        entry_date=entry_date,
        description=description.strip(),
        reference=reference.strip(),
        status=EntryStatus.DRAFT,
        period=period,
        created_by=actor,
    )
    JournalLine.objects.bulk_create([
        JournalLine(
            journal_entry=entry,
            account_id=item["account_id"],
            debit=Decimal(str(item.get("debit", "0.00"))),
            credit=Decimal(str(item.get("credit", "0.00"))),
            memo=item.get("memo", "").strip(),
        )
        for item in lines_data
    ])
    if auto_post:
        return post_journal_entry(entry_id=entry.id, organization=organization, actor=actor)
    return entry


@transaction.atomic
def post_journal_entry(*, entry_id, organization, actor) -> JournalEntry:
    entry = JournalEntry.objects.select_for_update().get(id=entry_id, organization=organization)
    if entry.status != EntryStatus.DRAFT:
        raise ValidationError(f"Only DRAFT entries can be posted (current: {entry.status}).")

    period = check_period_open(organization, entry.entry_date)
    lines = list(entry.lines.select_related("account"))
    if len(lines) < 2:
        raise ValidationError("A posted entry must contain at least two lines.")
    total_debit = sum((line.debit for line in lines), Decimal("0.00"))
    total_credit = sum((line.credit for line in lines), Decimal("0.00"))
    if total_debit != total_credit or total_debit <= Decimal("0.00"):
        raise ValidationError("Entry debits and credits must balance and exceed zero.")

    entry.period = period
    entry.status = EntryStatus.POSTED
    entry.posted_by = actor
    entry.posted_at = timezone.now()
    entry.save(update_fields=["period", "status", "posted_by", "posted_at"])

    record_audit_event(
        organization=organization,
        actor=actor,
        action="JOURNAL_POSTED",
        entity_type="JournalEntry",
        entity_id=entry.id,
        summary=f"Posted {entry.entry_number}: {entry.description} (${total_debit})",
        metadata={"entry_number": entry.entry_number, "amount": str(total_debit)},
    )
    return entry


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

    record_audit_event(
        organization=organization,
        actor=actor,
        action="JOURNAL_REVERSED",
        entity_type="JournalEntry",
        entity_id=original.id,
        summary=f"Reversed {original.entry_number} via {reversal.entry_number}",
        metadata={"original": original.entry_number, "reversal": reversal.entry_number},
    )
    return reversal
