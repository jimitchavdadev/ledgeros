import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from apps.accounts.models import Organization, RoleChoices, User
from apps.ledger.models import Account
from apps.ledger.services.coa_seed import seed_standard_coa


@pytest.fixture
def org(db):
    organization = Organization.objects.create(
        name="Acme Ledger Corp", slug="acme-ledger", base_currency="USD"
    )
    seed_standard_coa(organization)
    return organization


@pytest.fixture
def make_user(org):
    def _create(email: str, role: str):
        user = User.objects.create_user(
            username=email,
            email=email,
            password="StrongPassword123!",
            organization=org,
            role=role,
        )
        return user

    return _create


@pytest.fixture
def auth_client(make_user):
    def _client(role: str, email: str | None = None):
        user = make_user(email or f"{role.lower()}@acme.test", role)
        client = APIClient()
        token = str(RefreshToken.for_user(user).access_token)
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        return client, user

    return _client


@pytest.fixture
def coa_map(org):
    return {a.code: a for a in Account.objects.filter(organization=org)}
