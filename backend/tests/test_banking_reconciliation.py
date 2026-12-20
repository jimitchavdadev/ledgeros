from datetime import date
import pytest
from apps.accounts.models import RoleChoices


@pytest.mark.django_db
def test_csv_import_dedup_suggestion_match_and_adjustment(auth_client, coa_map):
    acct_client, _ = auth_client(RoleChoices.ACCOUNTANT)
    today_iso = date.today().isoformat()

    # Create & post a matching revenue entry
    je = acct_client.post(
        "/api/v1/ledger/journals/",
        {
            "entry_date": today_iso,
            "description": "Acme Widget Payment",
            "reference": "ACH-771",
            "lines": [
                {"account_id": str(coa_map["1000"].id), "debit": "2500.00", "credit": "0.00"},
                {"account_id": str(coa_map["4000"].id), "debit": "0.00", "credit": "2500.00"},
            ],
        },
        format="json",
    ).data
    acct_client.post(f"/api/v1/ledger/journals/{je['id']}/post_entry/")

    csv_content = (
        "date,description,amount,reference\n"
        f"{today_iso},ACME WIDGET ACH,2500.00,ACH-771\n"
        f"{today_iso},BANK WIRE FEE,-35.00,FEE-12\n"
    )
    batch_res = acct_client.post(
        "/api/v1/banking/batches/",
        {"cash_account_id": str(coa_map["1000"].id), "filename": "stmt.csv", "csv_content": csv_content},
        format="json",
    )
    assert batch_res.status_code == 201
    assert batch_res.data["imported_count"] == 2

    # Re-importing identical CSV skips duplicates idempotently
    dup_res = acct_client.post(
        "/api/v1/banking/batches/",
        {"cash_account_id": str(coa_map["1000"].id), "filename": "stmt.csv", "csv_content": csv_content},
        format="json",
    )
    assert dup_res.status_code == 201
    assert dup_res.data["imported_count"] == 0
    assert dup_res.data["skipped_duplicates"] == 2

    txs = acct_client.get("/api/v1/banking/transactions/").data["results"]
    suggested = next(t for t in txs if t["amount"] == "2500.00")
    assert suggested["status"] == "SUGGESTED"
    assert suggested["suggested_line"] is not None

    # Confirm suggested reconciliation
    rec_res = acct_client.post(
        f"/api/v1/banking/transactions/{suggested['id']}/reconcile/",
        {"journal_line_id": suggested["suggested_line"], "note": "Verified ACH"},
        format="json",
    )
    assert rec_res.status_code == 201

    # Adjust & match remaining bank fee
    fee_tx = next(t for t in txs if t["amount"] == "-35.00")
    adj_res = acct_client.post(
        f"/api/v1/banking/transactions/{fee_tx['id']}/adjust/",
        {"counter_account_id": str(coa_map["6300"].id), "description": "Wire fee"},
        format="json",
    )
    assert adj_res.status_code == 201

    summary = acct_client.get("/api/v1/ledger/summary/").data
    assert summary["unmatched_bank_transactions"] == 0
