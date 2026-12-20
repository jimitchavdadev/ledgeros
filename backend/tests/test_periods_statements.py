from datetime import date
import pytest
from apps.accounts.models import RoleChoices
from apps.ledger.models import FiscalPeriod


@pytest.mark.django_db
def test_financial_statements_balance_and_period_close_locks_posting(auth_client, coa_map, org):
    acct_client, _ = auth_client(RoleChoices.ACCOUNTANT)
    today_iso = date.today().isoformat()

    # Post capital + revenue + expense
    entries = [
        ("Capital", coa_map["1000"].id, coa_map["3000"].id, "10000.00"),
        ("Service Revenue", coa_map["1000"].id, coa_map["4000"].id, "4500.00"),
        ("Cloud Expense", coa_map["6100"].id, coa_map["1000"].id, "1500.00"),
    ]
    for desc, dr_id, cr_id, amt in entries:
        res = acct_client.post(
            "/api/v1/ledger/journals/",
            {
                "entry_date": today_iso,
                "description": desc,
                "lines": [
                    {"account_id": str(dr_id), "debit": amt, "credit": "0.00"},
                    {"account_id": str(cr_id), "debit": "0.00", "credit": amt},
                ],
            },
            format="json",
        )
        assert res.status_code == 201
        assert acct_client.post(f"/api/v1/ledger/journals/{res.data['id']}/post_entry/").status_code == 200

    pnl = acct_client.get("/api/v1/ledger/statements/income-statement/").data
    assert pnl["total_revenue"] == 4500.0
    assert pnl["total_expenses"] == 1500.0
    assert pnl["net_income"] == 3000.0

    bs = acct_client.get("/api/v1/ledger/statements/balance-sheet/").data
    assert bs["total_assets"] == 13000.0
    assert bs["total_equity"] == 13000.0
    assert bs["is_balanced"] is True

    # Close period
    period = FiscalPeriod.objects.filter(organization=org).first()
    close_res = acct_client.post(f"/api/v1/ledger/periods/{period.id}/close/")
    assert close_res.status_code == 200
    assert close_res.data["status"] == "CLOSED"

    # Attempt posting into closed period fails
    blocked = acct_client.post(
        "/api/v1/ledger/journals/",
        {
            "entry_date": today_iso,
            "description": "Late entry",
            "lines": [
                {"account_id": str(coa_map["1000"].id), "debit": "100.00", "credit": "0.00"},
                {"account_id": str(coa_map["4000"].id), "debit": "0.00", "credit": "100.00"},
            ],
        },
        format="json",
    )
    assert blocked.status_code == 400
    assert "closed fiscal period" in blocked.data["detail"].lower()
