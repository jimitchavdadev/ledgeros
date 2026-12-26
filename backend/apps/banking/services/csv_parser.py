import hashlib
from decimal import Decimal
import io
import math
import pandas as pd
from django.core.exceptions import ValidationError
from django.db import transaction
from apps.audit.services import record_audit_event
from apps.banking.models import BankImportBatch, BankTransaction


REQUIRED_COLUMNS = {"date", "description", "amount"}


def _row_fingerprint(cash_account_id: str, tx_date: str, description: str, amount: str, idx_occ: int) -> str:
    payload = f"{cash_account_id}|{tx_date}|{description.strip().lower()}|{amount}|{idx_occ}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@transaction.atomic
def ingest_bank_csv(
    *,
    organization,
    cash_account,
    actor,
    filename: str,
    csv_bytes: bytes,
) -> BankImportBatch:
    """Parse and validate a bank statement CSV with Pandas and persist idempotent rows."""
    if not cash_account.is_cash_account:
        raise ValidationError("Selected account must be flagged as a cash/bank account.")

    try:
        df = pd.read_csv(io.BytesIO(csv_bytes))
    except Exception as exc:
        raise ValidationError(f"Unable to parse CSV file: {exc}") from exc

    df.columns = [str(c).strip().lower() for c in df.columns]
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValidationError(f"CSV missing required columns: {', '.join(sorted(missing))}.")
    if df.empty:
        raise ValidationError("CSV contains no transaction rows.")

    df["parsed_date"] = pd.to_datetime(df["date"], errors="coerce").dt.date
    df["parsed_amount"] = pd.to_numeric(df["amount"], errors="coerce")
    if df["parsed_date"].isna().any() or df["parsed_amount"].isna().any():
        raise ValidationError("CSV contains invalid date or numeric amount values.")
    for val in df["parsed_amount"]:
        fval = float(val)
        if not math.isfinite(fval) or round(fval, 2) == 0:
            raise ValidationError("CSV contains non-finite or zero-amount rows.")

    if "reference" not in df.columns:
        df["reference"] = ""
    df["reference"] = df["reference"].fillna("").astype(str)
    df["description"] = df["description"].fillna("").astype(str).str.strip()

    batch = BankImportBatch.objects.create(
        organization=organization,
        cash_account=cash_account,
        filename=filename[:180],
        uploaded_by=actor,
    )

    candidate_rows = []
    candidate_fps = []
    seen_in_file: dict[str, int] = {}
    for _, row in df.iterrows():
        tx_date_str = row["parsed_date"].isoformat()
        amt = Decimal(f"{float(row['parsed_amount']):.2f}")
        key = f"{tx_date_str}|{row['description'].lower()}|{amt}"
        occ = seen_in_file.get(key, 0) + 1
        seen_in_file[key] = occ
        fp = _row_fingerprint(str(cash_account.id), tx_date_str, row["description"], str(amt), occ)
        candidate_fps.append(fp)
        candidate_rows.append((row, amt, fp))

    existing_fps = set(
        BankTransaction.objects.filter(
            organization=organization, fingerprint__in=candidate_fps
        ).values_list("fingerprint", flat=True)
    )

    to_create = []
    skipped = 0
    for row, amt, fp in candidate_rows:
        if fp in existing_fps:
            skipped += 1
            continue
        existing_fps.add(fp)
        to_create.append(
            BankTransaction(
                organization=organization,
                batch=batch,
                cash_account=cash_account,
                tx_date=row["parsed_date"],
                description=row["description"][:255],
                reference=row["reference"][:80],
                amount=amt,
                fingerprint=fp,
            )
        )

    BankTransaction.objects.bulk_create(to_create)
    batch.imported_count = len(to_create)
    batch.skipped_duplicates = skipped
    batch.save(update_fields=["imported_count", "skipped_duplicates"])

    record_audit_event(
        organization=organization,
        actor=actor,
        action="BANK_IMPORTED",
        entity_type="BankImportBatch",
        entity_id=batch.id,
        summary=f"Imported {batch.imported_count} bank rows from {batch.filename} ({skipped} duplicates skipped)",
        metadata={"imported": batch.imported_count, "skipped": skipped},
    )
    return batch
