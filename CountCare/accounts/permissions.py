
from rest_framework.permissions import BasePermission

from .models import CompanyEmployee


def get_company_membership(user):
    if not user or not user.is_authenticated:
        return None

    return (
        CompanyEmployee.objects
        .select_related("company", "role")
        .filter(
            user=user,
            is_active=True,
            company__is_active=True,
            user__is_active=True,
        )
        .first()
    )


def is_company_owner(user):
    membership = get_company_membership(user)
    return bool(membership and membership.is_owner)


def has_company_permission(membership, codename):
    if not membership:
        return False

    # OWNER is the only privileged system role.
    if membership.is_owner:
        return True

    if not codename:
        return False

    return membership.role.permissions.filter(
        codename=codename
    ).exists()


class CashCountPermission(BasePermission):
    """
    Enforces active company membership and role permissions.

    Supports:
        required_permission = "customers_view"

    And method-specific permissions:
        permission_map = {
            "GET": "employees_view",
            "POST": "employees_add",
            "PATCH": "employees_change",
            "DELETE": "employees_delete",
        }
    """

    message = "You do not have permission to perform this action."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if not request.user.is_active:
            return False

        membership = get_company_membership(request.user)

        if not membership:
            return False

        request.company_membership = membership

        # Check whether this API allows any one of multiple permissions.
        any_permission_map = getattr(
            view,
            "any_permission_map",
            {},
        )

        allowed_permissions = any_permission_map.get(request.method)

        if allowed_permissions:
            return any(
                has_company_permission(membership, codename)
                for codename in allowed_permissions
            )

        # Existing single-permission behaviour.
        permission_map = getattr(view, "permission_map", {})

        required_permission = permission_map.get(
            request.method,
            getattr(view, "required_permission", None),
        )

        # Fail closed when a protected API has no permission configured.
        if not required_permission:
            return False

        return has_company_permission(
            membership,
            required_permission,
        )

    def has_object_permission(self, request, view, obj):
        membership = getattr(
            request,
            "company_membership",
            None,
        )

        if not membership:
            return False

        object_company_id = getattr(obj, "company_id", None)

        if object_company_id is None:
            company = getattr(obj, "company", None)
            object_company_id = getattr(company, "id", None)

        return object_company_id == membership.company_id
