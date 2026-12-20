from datetime import date
import pytest
from django.core.management import call_command
from rest_framework.test import APIClient
from apps.accounts.models import RoleChoices
from apps.ledger.models import FiscalPeriod


@pytest.mark.django_db
def test_login_me_members_and_audit_trail(auth_client):
    admin_client, _ = auth_client(RoleChoices.ADMIN)
    add_res = admin_client.post(
        "/api/v1/auth/members/",
        {"email": "new.acct@acme.test", "password": "Password123!", "role": RoleChoices.BOOKKEEPER},
        format="json",
    )
    assert add_res.status_code == 201
    member_id = add_res.data["id"]

    patch_res = admin_client.patch(
        f"/api/v1/auth/members/{member_id}/",
        {"role": RoleChoices.ACCOUNTANT},
        format="json",
    )
    assert patch_res.status_code == 200
    assert patch_res.data["role"] == RoleChoices.ACCOUNTANT

    api = APIClient()
    login_res = api.post(
        "/api/v1/auth/login/",
        {"email": "new.acct@acme.test", "password": "Password123!"},
        format="json",
    )
    assert login_res.status_code == 200
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {login_res.data['access']}")
    assert api.get("/api/v1/auth/me/").status_code == 200

    audit = admin_client.get("/api/v1/audit/events/").data["results"]
    actions = {e["action"] for e in audit}
    assert {"MEMBER_ADDED", "ROLE_CHANGED"}.issubset(actions)


@pytest.mark.django_db
def test_draft_edit_delete_csv_export_and_close_blocked_with_draft(auth_client, coa_map, org):
    acct_client, _ = auth_client(RoleChoices.ACCOUNTANT)
    today_iso = date.today().isoformat()

    draft = acct_client.post(
        "/api/v1/ledger/journals/",
        {
            "entry_date": today_iso,
            "description": "Draft v1",
            "lines": [
                {"account_id": str(coa_map["1000"].id), "debit": "100.00", "credit": "0.00"},
                {"account_id": str(coa_map["4000"].id), "debit": "0.00", "credit": "100.00"},
            ],
        },
        format="json",
    ).data

    upd = acct_client.put(
        f"/api/v1/ledger/journals/{draft['id']}/",
        {
            "entry_date": today_iso,
            "description": "Draft v2",
            "lines": [
                {"account_id": str(coa_map["1000"].id), "debit": "150.00", "credit": "0.00"},
                {"account_id": str(coa_map["4000"].id), "debit": "0.00", "credit": "150.00"},
            ],
        },
        format="json",
    )
    assert upd.status_code == 200
    assert upd.data["total_debit"] == "150.00"

    period = FiscalPeriod.objects.filter(organization=org).first()
    close_blocked = acct_client.post(f"/api/v1/ledger/periods/{period.id}/close/")
    assert close_blocked.status_code == 409

    del_res = acct_client.delete(f"/api/v1/ledger/journals/{draft['id']}/")
    assert del_res.status_code == 204

    csv_res = acct_client.get("/api/v1/ledger/statements/trial-balance/?export=csv")
    assert csv_res.status_code == 200
    assert b"Code,Account,Type,Debit,Credit,Net Balance" in csv_res.content


@pytest.mark.django_db
def test_invalid_bank_csv_rejected_and_seed_demo_idempotent(auth_client, coa_map):
    acct_client, _ = auth_client(RoleChoices.ACCOUNTANT)
    bad_acc = acct_client.post(
        "/api/v1/banking/batches/",
        {"cash_account_id": str(coa_map["4000"].id), "csv_content": "date,description,amount\n"},
        format="json",
    )
    assert bad_acc.status_code == 400

    bad_cols = acct_client.post(
        "/api/v1/banking/batches/",
        {"cash_account_id": str(coa_map["1000"].id), "csv_content": "foo,bar\n1,2\n"},
        format="json",
    )
    assert bad_cols.status_code == 400

    call_command("seed_demo", "--if-empty")
    call_command("seed_demo", "--if-empty")
