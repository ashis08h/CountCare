from django.urls import path

from . import page_views

app_name = "email_marketing_pages"

urlpatterns = [
    path(
        "",
        page_views.email_marketing_dashboard,
        name="dashboard",
    ),
    path(
        "campaigns/",
        page_views.email_campaign_list,
        name="campaign-list",
    ),
    path(
        "campaigns/create/",
        page_views.email_campaign_create,
        name="campaign-create",
    ),
    path(
        "campaigns/<int:pk>/",
        page_views.email_campaign_detail,
        name="campaign-detail",
    ),
    path(
        "campaigns/<int:pk>/edit/",
        page_views.email_campaign_edit,
        name="campaign-edit",
    ),
]