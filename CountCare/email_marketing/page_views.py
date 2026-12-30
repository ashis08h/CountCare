
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Sum
from django.shortcuts import render, get_object_or_404

from accounts.models import CompanyEmployee

from .models import (
    EmailCampaign,
    EmailCampaignRun,
)


# ==========================================================
# COMPANY MEMBERSHIP
# ==========================================================

def get_email_marketing_membership(request):

    membership = (
        CompanyEmployee.objects
        .select_related("company", "role")
        .filter(
            user=request.user,
            user__is_active=True,
            is_active=True,
            company__is_active=True,
        )
        .first()
    )

    if not membership:
        raise PermissionDenied(
            "You do not have an active company membership."
        )

    return membership


# ==========================================================
# PERMISSION CHECK
# ==========================================================

def has_email_marketing_permission(membership, codename):

    # OWNER has access to all modules and actions.
    if membership.role.name == "OWNER":
        return True

    return membership.role.permissions.filter(
        codename=codename
    ).exists()


def require_email_marketing_permission(membership, codename):

    if not has_email_marketing_permission(membership, codename):
        raise PermissionDenied(
            f"You do not have permission: {codename}"
        )


# ==========================================================
# EMAIL MARKETING DASHBOARD
# Requires: email_marketing_view
# ==========================================================

@login_required
def email_marketing_dashboard(request):

    membership = get_email_marketing_membership(request)

    require_email_marketing_permission(
        membership,
        "email_marketing_view"
    )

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

        "can_view": True,

        "can_add": has_email_marketing_permission(
            membership,
            "email_marketing_add"
        ),

        "can_change": has_email_marketing_permission(
            membership,
            "email_marketing_change"
        ),

        "can_delete": has_email_marketing_permission(
            membership,
            "email_marketing_delete"
        ),

        "can_approve": has_email_marketing_permission(
            membership,
            "email_marketing_approve"
        ),

        "can_export": has_email_marketing_permission(
            membership,
            "email_marketing_export"
        ),
    }

    return render(
        request,
        "email_marketing/dashboard.html",
        context,
    )


# ==========================================================
# CAMPAIGN LIST
# Requires: email_marketing_view
# ==========================================================

@login_required
def email_campaign_list(request):

    membership = get_email_marketing_membership(request)

    require_email_marketing_permission(
        membership,
        "email_marketing_view"
    )

    campaigns = (
        EmailCampaign.objects
        .filter(company=membership.company)
        .exclude(status=EmailCampaign.Status.DELETED)
        .order_by("-created_at")
        .prefetch_related("recipients")
    )

    search = request.GET.get("search", "").strip()

    status_filter = request.GET.get(
        "status",
        ""
    ).strip()

    if search:
        campaigns = campaigns.filter(
            name__icontains=search
        )

    valid_statuses = [
        choice[0]
        for choice in EmailCampaign.Status.choices
        if choice[0] != EmailCampaign.Status.DELETED
    ]

    if status_filter in valid_statuses:
        campaigns = campaigns.filter(
            status=status_filter
        )

    context = {
        "campaigns": campaigns,
        "search": search,
        "status_filter": status_filter,

        "status_choices": [
            choice
            for choice in EmailCampaign.Status.choices
            if choice[0] != EmailCampaign.Status.DELETED
        ],

        "can_view": True,

        "can_add": has_email_marketing_permission(
            membership,
            "email_marketing_add"
        ),

        "can_change": has_email_marketing_permission(
            membership,
            "email_marketing_change"
        ),

        "can_delete": has_email_marketing_permission(
            membership,
            "email_marketing_delete"
        ),

        "can_approve": has_email_marketing_permission(
            membership,
            "email_marketing_approve"
        ),

        "can_export": has_email_marketing_permission(
            membership,
            "email_marketing_export"
        ),
    }

    return render(
        request,
        "email_marketing/campaign_list.html",
        context,
    )


# ==========================================================
# CREATE CAMPAIGN
# Requires: email_marketing_add
# ==========================================================

@login_required
def email_campaign_create(request):

    membership = get_email_marketing_membership(request)

    require_email_marketing_permission(
        membership,
        "email_marketing_add"
    )

    return render(
        request,
        "email_marketing/campaign_create.html",
        {
            "can_add": True,
        }
    )


# ==========================================================
# CAMPAIGN DETAIL
# Requires: email_marketing_view
# ==========================================================

@login_required
def email_campaign_detail(request, pk):

    membership = get_email_marketing_membership(request)

    require_email_marketing_permission(
        membership,
        "email_marketing_view"
    )

    company = membership.company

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

    recipients = campaign.recipients.all().order_by(
        "customer_name"
    )

    context = {
        "campaign": campaign,
        "recipients": recipients,
        "runs": runs,

        "can_change": has_email_marketing_permission(
            membership,
            "email_marketing_change"
        ),

        "can_approve": has_email_marketing_permission(
            membership,
            "email_marketing_approve"
        ),

        "can_delete": has_email_marketing_permission(
            membership,
            "email_marketing_delete"
        ),

        "can_export": has_email_marketing_permission(
            membership,
            "email_marketing_export"
        ),
    }

    return render(
        request,
        "email_marketing/campaign_detail.html",
        context
    )


# ==========================================================
# EDIT CAMPAIGN
# Requires: email_marketing_change
# ==========================================================

@login_required
def email_campaign_edit(request, pk):

    membership = get_email_marketing_membership(request)

    require_email_marketing_permission(
        membership,
        "email_marketing_change"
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

        "can_change": True,
    }

    return render(
        request,
        "email_marketing/campaign_edit.html",
        context
    )
