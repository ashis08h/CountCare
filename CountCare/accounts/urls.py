
from django.urls import path, reverse_lazy
from django.contrib.auth import views as auth_views

from . import views


urlpatterns = [
    # Authentication
    path("register/", views.register_company, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    # Password Reset
    path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(
            template_name="accounts/password_reset_form.html",
            email_template_name="accounts/password_reset_email.txt",
            subject_template_name="accounts/password_reset_subject.txt",
            success_url=reverse_lazy("password_reset_done"),
        ),
        name="password_reset",
    ),
    path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="accounts/password_reset_done.html",
        ),
        name="password_reset_done",
    ),
    path(
        "reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="accounts/password_reset_confirm.html",
            success_url=reverse_lazy("password_reset_complete"),
        ),
        name="password_reset_confirm",
    ),
    path(
        "reset/done/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="accounts/password_reset_complete.html",
        ),
        name="password_reset_complete",
    ),

    # Staff management
    path(
        "api/staff/",
        views.StaffListCreateAPIView.as_view(),
        name="staff-list-create",
    ),
    path(
        "api/staff/<int:employee_id>/",
        views.StaffDetailAPIView.as_view(),
        name="staff-detail",
    ),

    # Role management
    path(
        "api/roles/",
        views.RoleListCreateAPIView.as_view(),
        name="role-list-create",
    ),
    path(
        "api/roles/<int:role_id>/",
        views.RoleDetailAPIView.as_view(),
        name="role-detail",
    ),

    # Permission catalogue
    path(
        "api/permissions/",
        views.PermissionListAPIView.as_view(),
        name="permission-list",
    ),

    # Staff Management Frontend
    path(
        "staff/",
        views.staff_list_page,
        name="staff-list-page",
    ),

    # Role Management Frontend
    path(
        "roles/",
        views.role_list_page,
        name="role-list-page",
    ),
]
