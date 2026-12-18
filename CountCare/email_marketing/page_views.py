from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Sum
from django.shortcuts import render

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