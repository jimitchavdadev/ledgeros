import pytest
from apps.accounts.models import RoleChoices


@pytest.mark.django_db
def test_register_org_seeds_coa_and_returns_jwt(client):
    from rest_framework.test import APIClient

    api = APIClient()
    res = api.post(
        "/api/v1/auth/register/",
        {
            "email": "founder@harbor.io",
            "password": "Password123!",
            "first_name": "Alex",
            "last_name": "Rivera",
            "organization_name": "Harbor Labs",
            "base_currency": "USD",
        },
        format="json",
    )
    assert res.status_code == 201
    assert "access" in res.data
    assert res.data["user"]["role"] == RoleChoices.ADMIN

    api.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
    accounts = api.get("/api/v1/ledger/accounts/")
    assert accounts.status_code == 200
    assert accounts.data["count"] >= 15


@pytest.mark.django_db
def test_auditor_cannot_create_accounts_or_post_journals(auth_client, coa_map):
    auditor_client, _ = auth_client(RoleChoices.AUDITOR)
    res = auditor_client.post(
        "/api/v1/ledger/accounts/",
        {
            "code": "1999",
            "name": "Temp Asset",
            "account_type": "ASSET",
            "normal_balance": "DEBIT",
        },
        format="json",
    )
    assert res.status_code == 403


@pytest.mark.django_db
def test_bookkeeper_can_draft_but_cannot_post_journal(auth_client, coa_map):
    bookkeeper_client, _ = auth_client(RoleChoices.BOOKKEEPER)
    draft_res = bookkeeper_client.post(
        "/api/v1/ledger/journals/",
        {
            "entry_date": "2026-12-10",
            "description": "Draft consulting fee",
            "lines": [
                {"account_id": str(coa_map["1000"].id), "debit": "500.00", "credit": "0.00"},
                {"account_id": str(coa_map["4000"].id), "debit": "0.00", "credit": "500.00"},
            ],
        },
        format="json",
    )
    assert draft_res.status_code == 201
    entry_id = draft_res.data["id"]

    post_res = bookkeeper_client.post(f"/api/v1/ledger/journals/{entry_id}/post_entry/")
    assert post_res.status_code == 403


@pytest.mark.django_db
def test_admin_cannot_demote_last_active_admin(auth_client):
    admin_client, admin_user = auth_client(RoleChoices.ADMIN)
    res = admin_client.patch(
        f"/api/v1/auth/members/{admin_user.id}/",
        {"role": RoleChoices.AUDITOR},
        format="json",
    )
    assert res.status_code == 400
