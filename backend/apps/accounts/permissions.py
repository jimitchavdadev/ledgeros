from rest_framework.permissions import BasePermission, SAFE_METHODS
from apps.accounts.models import RoleChoices


class HasOrganization(BasePermission):
    """Ensure authenticated user belongs to an organization."""

    def has_permission(self, request, view) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.organization_id is not None
        )


class CanDraftOrViewLedger(HasOrganization):
    """All org roles can read; Admin, Accountant, Bookkeeper can draft/import."""

    WRITE_ROLES = {
        RoleChoices.ADMIN,
        RoleChoices.ACCOUNTANT,
        RoleChoices.BOOKKEEPER,
    }

    def has_permission(self, request, view) -> bool:
        if not super().has_permission(request, view):
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.user.role in self.WRITE_ROLES


class CanPostOrReconcile(HasOrganization):
    """Only Admin and Accountant can post/reverse entries, reconcile, or close."""

    POST_ROLES = {RoleChoices.ADMIN, RoleChoices.ACCOUNTANT}

    def has_permission(self, request, view) -> bool:
        if not super().has_permission(request, view):
            return False
        return request.user.role in self.POST_ROLES


class IsOrgAdmin(HasOrganization):
    """Only Admin can manage org members, roles, and settings."""

    def has_permission(self, request, view) -> bool:
        return super().has_permission(request, view) and request.user.role == RoleChoices.ADMIN
