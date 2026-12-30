
from .models import CompanyEmployee


def cashcount_access(request):
    context = {
        "company_membership": None,
        "current_role_name": "",
        "is_company_owner": False,
        "cashcount_permissions": set(),

        # Module-level sidebar access
        "can_access_dashboard": False,
        "can_access_customers": False,
        "can_access_email_marketing": False,
        "can_access_employees": False,
        "can_access_roles": False,
        "can_access_inventory": False,
        "can_access_products": False,
        "can_access_sales": False,
        "can_access_quotations": False,
        "can_access_payments": False,
        "can_access_reports": False,

        # Employee permissions
        "can_view_employees": False,
        "can_add_employee": False,
        "can_change_employee": False,
        "can_delete_employee": False,

        # Role permissions
        "can_view_roles": False,
        "can_add_role": False,
        "can_change_role": False,
        "can_delete_role": False,
    }

    user = getattr(request, "user", None)

    if not user or not user.is_authenticated:
        return context

    membership = (
        CompanyEmployee.objects
        .select_related("company", "role")
        .prefetch_related("role__permissions")
        .filter(
            user=user,
            user__is_active=True,
            is_active=True,
            company__is_active=True,
        )
        .first()
    )

    if not membership:
        return context

    is_owner = membership.is_owner

    permissions = set(
        membership.role.permissions.values_list(
            "codename",
            flat=True,
        )
    )

    def allowed(codename):
        return is_owner or codename in permissions

    def has_module_access(module):
        if is_owner:
            return True

        prefix = f"{module}_"

        return any(
            permission.startswith(prefix)
            for permission in permissions
        )

    context.update({
        "company_membership": membership,
        "current_role_name": membership.role.name,
        "is_company_owner": is_owner,
        "cashcount_permissions": permissions,

        # Module-level access
        "can_access_dashboard": has_module_access("dashboard"),
        "can_access_customers": has_module_access("customers"),
        "can_access_email_marketing": has_module_access("email_marketing"),
        "can_access_employees": has_module_access("employees"),
        "can_access_roles": has_module_access("roles"),
        "can_access_inventory": has_module_access("inventory"),
        "can_access_products": has_module_access("products"),
        "can_access_sales": has_module_access("sales"),
        "can_access_quotations": has_module_access("quotations"),
        "can_access_payments": has_module_access("payments"),
        "can_access_reports": has_module_access("reports"),

        # Employee permissions
        "can_view_employees": allowed("employees_view"),
        "can_add_employee": allowed("employees_add"),
        "can_change_employee": allowed("employees_change"),
        "can_delete_employee": allowed("employees_delete"),

        # Role permissions
        "can_view_roles": allowed("roles_view"),
        "can_add_role": allowed("roles_add"),
        "can_change_role": allowed("roles_change"),
        "can_delete_role": allowed("roles_delete"),
    })

    return context
