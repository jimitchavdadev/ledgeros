from datetime import date
import pytest
from apps.accounts.models import RoleChoices
from apps.audit.models import AuditEvent


@pytest.mark.django_db
def test_unbalanced_journal_entry_rejected(auth_client, coa_map):
    acct_client, _ = auth_client(RoleChoices.ACCOUNTANT)
    res = acct_client.post(
        "/api/v1/ledger/journals/",
        {
            "entry_date": date.today().isoformat(),
            "description": "Unbalanced test",
            "lines": [
                {"account_id": str(coa_map["1000"].id), "debit": "100.00", "credit": "0.00"},
                {"account_id": str(coa_map["4000"].id), "debit": "0.00", "credit": "90.00"},
            ],
        },
        format="json",
    )
    assert res.status_code == 400
    assert "unbalanced" in res.data["detail"].lower()


@pytest.mark.django_db
def test_posted_entry_immutable_and_reversible(auth_client, coa_map, org):
    acct_client, _ = auth_client(RoleChoices.ACCOUNTANT)
    today_iso = date.today().isoformat()
    create_res = acct_client.post(
        "/api/v1/ledger/journals/",
        {
            "entry_date": today_iso,
            "description": "Client retainer",
            "reference": "RET-01",
            "lines": [
                {"account_id": str(coa_map["1000"].id), "debit": "1200.00", "credit": "0.00"},
                {"account_id": str(coa_map["4000"].id), "debit": "0.00", "credit": "1200.00"},
            ],
        },
        format="json",
    )
    assert create_res.status_code == 201
    entry_id = create_res.data["id"]

    post_res = acct_client.post(f"/api/v1/ledger/journals/{entry_id}/post_entry/")
    assert post_res.status_code == 200
    assert post_res.data["status"] == "POSTED"

    # Attempt mutation or deletion of posted entry must fail
    edit_res = acct_client.put(
        f"/api/v1/ledger/journals/{entry_id}/",
        {
            "entry_date": today_iso,
            "description": "Tampered",
            "lines": [
                {"account_id": str(coa_map["1000"].id), "debit": "1200.00", "credit": "0.00"},
                {"account_id": str(coa_map["4000"].id), "debit": "0.00", "credit": "1200.00"},
            ],
        },
        format="json",
    )
    assert edit_res.status_code == 409

    del_res = acct_client.delete(f"/api/v1/ledger/journals/{entry_id}/")
    assert del_res.status_code == 409

    # Reverse entry
    rev_res = acct_client.post(f"/api/v1/ledger/journals/{entry_id}/reverse/")
    assert rev_res.status_code == 201
    assert rev_res.data["status"] == "POSTED"
    assert str(rev_res.data["reversal_of"]) == str(entry_id)

    # Trial balance nets to 0 after full reversal
    tb = acct_client.get("/api/v1/ledger/statements/trial-balance/").data
    assert tb["is_balanced"] is True
    assert tb["total_debits"] == 2400.0
    assert tb["total_credits"] == 2400.0
    assert all(r["net_balance"] == 0.0 for r in tb["rows"])
    assert AuditEvent.objects.filter(organization=org, action="JOURNAL_REVERSED").exists()
