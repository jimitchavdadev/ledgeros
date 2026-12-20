from django.urls import include, path
from config.health import health_view

urlpatterns = [
    path("api/v1/health/", health_view, name="health"),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/ledger/", include("apps.ledger.urls")),
    path("api/v1/banking/", include("apps.banking.urls")),
    path("api/v1/audit/", include("apps.audit.urls")),
]
