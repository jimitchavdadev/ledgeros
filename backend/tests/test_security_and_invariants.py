from datetime import date
import uuid
import pytest
from django.core.exceptions import ValidationError
from rest_framework.test import APIClient
from apps.audit.models import AuditEvent
from apps.banking.models import BankTransaction, ReconciliationMatch, TxMatchStatus
from apps.ledger.models import Account


@pytest.mark.django_db
def test_cross_tenant_parent_idor_and_account_immutability(org, auth_client, coa_map):
    other = APIClient()
    reg = other.post(
        "/api/v1/auth/register/",
        {
            "email": "ceo@otherorg.test",
            "password": "StrongPassword123!",
            "organization_name": "Other Org",
            "base_currency": "USD",
        },
        format="json",
    )
    assert reg.status_code == 201
    other_acc = Account.objects.filter(organization__name="Other Org").first()

    acc_client, _ = auth_client("ACCOUNTANT")
    idor = acc_client.post(
        "/api/v1/ledger/accounts/",
        {
            "code": "1999",
            "name": "IDOR Probe",
            "account_type": "ASSET",
            "normal_balance": "DEBIT",
            "parent": str(other_acc.id),
        },
        format="json",
    )
    assert idor.status_code == 400

    bk_client, _ = auth_client("BOOKKEEPER")
    cash = coa_map["1010"]
    rev = coa_map["4000"]
    assert bk_client.patch(f"/api/v1/ledger/accounts/{cash.id}/", {"name": "Hacked"}, format="json").status_code == 403

    # Post an entry so cash has activity, then verify normal_balance cannot flip
    acc_client.post(
        "/api/v1/ledger/journals/",
        {
            "entry_date": date.today().isoformat(),
            "description": "Activity seed",
            "lines": [
                {"account_id": str(cash.id), "debit": "50.00", "credit": "0.00"},
                {"account_id": str(rev.id), "debit": "0.00", "credit": "50.00"},
            ],
        },
        format="json",
    )
    flip = acc_client.patch(
        f"/api/v1/ledger/accounts/{cash.id}/",
        {"account_type": "LIABILITY", "normal_balance": "CREDIT"},
        format="json",
    )
    assert flip.status_code == 400


@pytest.mark.django_db
def test_overlapping_fiscal_period_and_404_and_date_validation(org, auth_client):
    acc_client, _ = auth_client("ACCOUNTANT")
    p1 = acc_client.post(
        "/api/v1/ledger/periods/",
        {"name": "2026-Q1", "start_date": "2026-01-01", "end_date": "2026-03-31"},
        format="json",
    )
    assert p1.status_code == 201
    overlap = acc_client.post(
        "/api/v1/ledger/periods/",
        {"name": "2026-Overlap", "start_date": "2026-03-01", "end_date": "2026-04-30"},
        format="json",
    )
    assert overlap.status_code == 400

    assert acc_client.get("/api/v1/ledger/statements/trial-balance/?as_of=bad-date").status_code == 400
    missing_id = str(uuid.uuid4())
    assert acc_client.post(f"/api/v1/ledger/journals/{missing_id}/post_entry/").status_code == 404
    assert acc_client.post(f"/api/v1/ledger/periods/{missing_id}/close/").status_code == 404


@pytest.mark.django_db
def test_reverse_reconciled_entry_unreconciles_bank_tx_and_patch_draft(org, auth_client, coa_map):
    acc_client, _ = auth_client("ACCOUNTANT")
    cash = coa_map["1010"]
    rev = coa_map["4000"]

    draft = acc_client.post(
        "/api/v1/ledger/journals/",
        {
            "entry_date": date.today().isoformat(),
            "description": "Initial draft",
            "lines": [
                {"account_id": str(cash.id), "debit": "125.00", "credit": "0.00"},
                {"account_id": str(rev.id), "debit": "0.00", "credit": "125.00"},
            ],
        },
        format="json",
    )
    assert draft.status_code == 201
    jid = draft.data["id"]

    patched = acc_client.patch(
        f"/api/v1/ledger/journals/{jid}/",
        {"description": "Patched draft description"},
        format="json",
    )
    assert patched.status_code == 200
    assert patched.data["description"] == "Patched draft description"
    assert acc_client.post(f"/api/v1/ledger/journals/{jid}/post_entry/").status_code == 200

    csv_body = f"date,description,amount,reference\n{date.today().isoformat()},CLIENT PMT,125.00,PMT-1"
    batch = acc_client.post(
        "/api/v1/banking/batches/",
        {"cash_account_id": str(cash.id), "csv_content": csv_body, "filename": "t.csv"},
        format="json",
    )
    assert batch.status_code == 201
    tx = BankTransaction.objects.filter(organization=org, batch_id=batch.data["id"]).first()
    cash_line = [ln for ln in patched.data["lines"] if str(ln["account"]) == str(cash.id)][0]

    bad_adj = acc_client.post(
        f"/api/v1/banking/transactions/{tx.id}/adjust/",
        {"counter_account_id": str(cash.id)},
        format="json",
    )
    assert bad_adj.status_code == 409

    assert acc_client.post(
        f"/api/v1/banking/transactions/{tx.id}/reconcile/",
        {"journal_line_id": cash_line["id"]},
        format="json",
    ).status_code == 201
    assert acc_client.post(f"/api/v1/ledger/journals/{jid}/reverse/").status_code == 201
    tx.refresh_from_db()
    assert tx.status == TxMatchStatus.UNMATCHED
    assert ReconciliationMatch.objects.filter(bank_transaction=tx).count() == 0

    ev = AuditEvent.objects.filter(organization=org).first()
    ev.summary = "tampered"
    with pytest.raises(ValidationError):
        ev.save()
    with pytest.raises(ValidationError):
        ev.delete()
