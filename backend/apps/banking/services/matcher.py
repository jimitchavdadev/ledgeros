from decimal import Decimal
import re
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from apps.audit.services import record_audit_event
from apps.banking.models import (
    BankImportBatch,
    BankTransaction,
    ReconciliationMatch,
    TxMatchStatus,
)
from apps.ledger.models import Account, EntryStatus, JournalLine
from apps.ledger.services.posting import create_journal_entry


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]{3,}", (text or "").lower()))


def score_candidate(tx: BankTransaction, line: JournalLine) -> tuple[float, str] | None:
    line_amount = line.debit - line.credit
    if line_amount != tx.amount:
        return None

    days_diff = abs((tx.tx_date - line.journal_entry.entry_date).days)
    if days_diff > 10:
        return None

    score = 0.55 + max(0.0, (10 - days_diff) / 10.0) * 0.25
    reasons = [f"exact amount ${tx.amount}", f"{days_diff}d date delta"]

    if tx.reference and line.journal_entry.reference and tx.reference.lower() == line.journal_entry.reference.lower():
        score += 0.20
        reasons.append("reference match")
    else:
        tx_toks = _tokens(f"{tx.description} {tx.reference}")
        je_toks = _tokens(f"{line.journal_entry.description} {line.memo} {line.journal_entry.reference}")
        overlap = tx_toks & je_toks
        if overlap:
            bonus = min(0.18, 0.06 * len(overlap))
            score += bonus
            reasons.append(f"text overlap ({', '.join(sorted(overlap)[:2])})")

    return round(min(score, 0.99), 2), "; ".join(reasons)


@transaction.atomic
def run_auto_matching_for_batch(batch_id) -> int:
    batch = BankImportBatch.objects.select_related("organization", "cash_account").get(id=batch_id)
    txs = list(
        BankTransaction.objects.filter(
            batch=batch, status__in=[TxMatchStatus.UNMATCHED, TxMatchStatus.SUGGESTED]
        )
    )
    candidate_lines = list(
        JournalLine.objects.filter(
            account=batch.cash_account,
            is_reconciled=False,
            journal_entry__organization=batch.organization,
            journal_entry__status=EntryStatus.POSTED,
        ).select_related("journal_entry")
    )

    taken_lines = set()
    suggested_count = 0
    for tx in txs:
        best_line = None
        best_score = 0.0
        best_reason = ""
        for line in candidate_lines:
            if line.id in taken_lines:
                continue
            scored = score_candidate(tx, line)
            if scored and scored[0] > best_score:
                best_score, best_reason = scored
                best_line = line

        if best_line:
            taken_lines.add(best_line.id)
            tx.suggested_line = best_line
            tx.suggestion_score = best_score
            tx.suggestion_reason = best_reason[:255]
            tx.status = TxMatchStatus.SUGGESTED
            tx.save(update_fields=["suggested_line", "suggestion_score", "suggestion_reason", "status"])
            suggested_count += 1

    batch.matching_status = "COMPLETED"
    batch.save(update_fields=["matching_status"])
    return suggested_count


@transaction.atomic
def confirm_reconciliation(
    *, bank_tx_id, journal_line_id, organization, actor, note: str = ""
) -> ReconciliationMatch:
    tx = BankTransaction.objects.select_for_update().get(id=bank_tx_id, organization=organization)
    if tx.status == TxMatchStatus.MATCHED:
        raise ValidationError("Bank transaction is already matched.")

    line = JournalLine.objects.select_for_update().select_related("journal_entry").get(
        id=journal_line_id, journal_entry__organization=organization
    )
    if line.is_reconciled:
        raise ValidationError("Journal line is already reconciled.")
    if line.account_id != tx.cash_account_id:
        raise ValidationError("Journal line account does not match bank transaction cash account.")
    if line.journal_entry.status != EntryStatus.POSTED:
        raise ValidationError("Only lines from POSTED journal entries can be reconciled.")
    if (line.debit - line.credit) != tx.amount:
        raise ValidationError("Bank transaction amount does not equal journal line net amount.")

    match = ReconciliationMatch.objects.create(
        organization=organization,
        bank_transaction=tx,
        journal_line=line,
        matched_by=actor,
        confidence_score=tx.suggestion_score or 1.0,
        note=note[:255],
    )
    tx.status = TxMatchStatus.MATCHED
    tx.suggested_line = line
    tx.save(update_fields=["status", "suggested_line"])

    line.is_reconciled = True
    line.reconciled_at = timezone.now()
    line.save(update_fields=["is_reconciled", "reconciled_at"])

    record_audit_event(
        organization=organization,
        actor=actor,
        action="RECONCILIATION_MATCHED",
        entity_type="ReconciliationMatch",
        entity_id=match.id,
        summary=f"Matched bank tx '{tx.description}' (${tx.amount}) to {line.journal_entry.entry_number}",
        metadata={"bank_tx_id": str(tx.id), "journal_entry": line.journal_entry.entry_number},
    )
    return match


@transaction.atomic
def create_adjustment_and_match(
    *, bank_tx_id, counter_account_id, organization, actor, description: str | None = None
) -> ReconciliationMatch:
    tx = BankTransaction.objects.select_for_update().get(id=bank_tx_id, organization=organization)
    if tx.status == TxMatchStatus.MATCHED:
        raise ValidationError("Bank transaction is already matched.")
    counter_account = Account.objects.get(id=counter_account_id, organization=organization)
    if counter_account.id == tx.cash_account_id:
        raise ValidationError("Counter account cannot be the same as the bank transaction cash account.")
    if not counter_account.is_active:
        raise ValidationError("Counter account must be active.")

    abs_amt = abs(tx.amount)
    if tx.amount > Decimal("0.00"):
        lines_data = [
            {"account_id": tx.cash_account_id, "debit": abs_amt, "credit": Decimal("0.00"), "memo": tx.description},
            {"account_id": counter_account.id, "debit": Decimal("0.00"), "credit": abs_amt, "memo": tx.description},
        ]
    else:
        lines_data = [
            {"account_id": counter_account.id, "debit": abs_amt, "credit": Decimal("0.00"), "memo": tx.description},
            {"account_id": tx.cash_account_id, "debit": Decimal("0.00"), "credit": abs_amt, "memo": tx.description},
        ]

    entry = create_journal_entry(
        organization=organization,
        actor=actor,
        entry_date=tx.tx_date,
        description=(description or f"Bank Adj: {tx.description}")[:255],
        reference=tx.reference,
        lines_data=lines_data,
        auto_post=True,
    )
    cash_line = entry.lines.get(account_id=tx.cash_account_id)
    return confirm_reconciliation(
        bank_tx_id=tx.id,
        journal_line_id=cash_line.id,
        organization=organization,
        actor=actor,
        note="Created via bank adjustment",
    )
