from django.db import connection
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def health_view(request):
    """Return service health including database connectivity."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return Response(
        {
            "status": "ok",
            "service": "ledgeros-api",
            "timestamp": timezone.now().isoformat(),
        }
    )
