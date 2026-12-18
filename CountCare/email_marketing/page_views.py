from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Sum
from django.shortcuts import render, get_object_or_404

from accounts.models import CompanyEmployee
from .models import (
    EmailCampaign,
    EmailCampaignRun,
)



def get_email_marketing_membership(request):
    membership = (
        CompanyEmployee.objects
        .select_related("company", "role")
        .filter(
            user=request.user,
            is_active=True,
        )
        .first()
    )

    if not membership:
        raise PermissionDenied(
            "You do not have an active company membership."
        )

    is_owner = membership.role.name == "OWNER"

    has_permission = membership.role.permissions.filter(
        codename="email_marketing_view"
    ).exists()

    if not is_owner and not has_permission:
        raise PermissionDenied(
            "You do not have permission to access Email Marketing."
        )

    return membership


@login_required
def email_marketing_dashboard(request):
    membership = get_email_marketing_membership(request)
    company = membership.company

    campaigns = EmailCampaign.objects.filter(
        company=company,
    ).exclude(
        status=EmailCampaign.Status.DELETED,
    )

    runs = EmailCampaignRun.objects.filter(
        campaign__company=company,
    )

    total_sent = runs.aggregate(
        total=Sum("sent_count")
    )["total"] or 0

    total_failed = runs.aggregate(
        total=Sum("failed_count")
    )["total"] or 0

    context = {
        "total_campaigns": campaigns.count(),
        "active_campaigns": campaigns.filter(
            status=EmailCampaign.Status.ACTIVE,
        ).count(),
        "total_sent": total_sent,
        "total_failed": total_failed,
        "recent_campaigns": campaigns.order_by(
            "-created_at"
        )[:5],
    }

    return render(
        request,
        "email_marketing/dashboard.html",
        context,
    )


@login_required
def email_campaign_list(request):
    membership = get_email_marketing_membership(request)

    campaigns = (
        EmailCampaign.objects
        .filter(company=membership.company)
        .exclude(status=EmailCampaign.Status.DELETED)
        .order_by("-created_at")
        .prefetch_related("recipients")
    )

    search = request.GET.get("search", "").strip()
    status_filter = request.GET.get("status", "").strip()

    if search:
        campaigns = campaigns.filter(name__icontains=search)

    valid_statuses = [
        choice[0] for choice in EmailCampaign.Status.choices
        if choice[0] != EmailCampaign.Status.DELETED
    ]

    if status_filter in valid_statuses:
        campaigns = campaigns.filter(status=status_filter)

    context = {
        "campaigns": campaigns,
        "search": search,
        "status_filter": status_filter,
        "status_choices": [
            choice for choice in EmailCampaign.Status.choices
            if choice[0] != EmailCampaign.Status.DELETED
        ],
    }

    return render(
        request,
        "email_marketing/campaign_list.html",
        context,
    )


@login_required
def email_campaign_create(request):
    membership = get_email_marketing_membership(request)

    # Only OWNER or employees with add permission can create campaigns.
    is_owner = membership.role.name == "OWNER"

    has_add_permission = membership.role.permissions.filter(
        codename="email_marketing_add"
    ).exists()

    if not is_owner and not has_add_permission:
        raise PermissionDenied(
            "You do not have permission to create email campaigns."
        )

    return render(
        request,
        "email_marketing/campaign_create.html"
    )


@login_required
def email_campaign_detail(request, pk):
    membership = get_email_marketing_membership(request)
    company = membership.company
    is_owner = membership.role.name == "OWNER"

    role_permissions = membership.role.permissions.values_list(
        "codename",
        flat=True
    )
    permission_codes = set(role_permissions)

    can_change = (
            is_owner or "email_marketing_change" in permission_codes
    )

    campaign = get_object_or_404(
        EmailCampaign.objects.prefetch_related("recipients"),
        pk=pk,
        company=company
    )

    runs = (
        EmailCampaignRun.objects
        .filter(campaign=campaign)
        .order_by("-created_at")
    )

    recipients = campaign.recipients.all().order_by("customer_name")

    context = {
        "campaign": campaign,
        "recipients": recipients,
        "runs": runs,
        "can_change": can_change,

        "can_approve": (
                is_owner or "email_marketing_approve" in permission_codes
        ),

        "can_delete": (
                is_owner or "email_marketing_delete" in permission_codes
        ),
    }

    return render(
        request,
        "email_marketing/campaign_detail.html",
        context
    )


@login_required
def email_campaign_edit(request, pk):
    membership = get_email_marketing_membership(request)

    is_owner = membership.role.name == "OWNER"

    has_change_permission = (
        membership.role.permissions.filter(
            codename="email_marketing_change"
        ).exists()
    )

    if not is_owner and not has_change_permission:
        raise PermissionDenied(
            "You do not have permission to edit email campaigns."
        )

    campaign = get_object_or_404(
        EmailCampaign.objects.prefetch_related("recipients"),
        pk=pk,
        company=membership.company
    )

    if campaign.status not in [
        EmailCampaign.Status.DRAFT,
        EmailCampaign.Status.PAUSED,
    ]:
        raise PermissionDenied(
            "Only Draft and Paused campaigns can be edited."
        )

    context = {
        "campaign": campaign,
        "recipients": campaign.recipients.all(),
        "existing_recipients": list(
            campaign.recipients.filter(
                customer__isnull=False
            ).values(
                "customer_id",
                "customer_name",
                "email_address",
            )
        ),
    }

    return render(
        request,
        "email_marketing/campaign_edit.html",
        context
    )