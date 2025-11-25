from __future__ import annotations

from django.urls import path

from . import views

app_name = "ui"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("activity-feed/", views.activity_feed, name="activity-feed"),
    path("auth/login/", views.login, name="login"),
    path("auth/register/", views.register, name="register"),
    path("auth/password-reset/", views.password_reset, name="password-reset"),
    path("projects/", views.projects_list, name="projects-list"),
    path("projects/table/", views.projects_table, name="projects-table"),
    path("projects/create/", views.projects_create, name="projects-create"),
    path("projects/<int:pk>/edit/", views.projects_edit, name="projects-edit"),
    path("projects/<int:pk>/", views.project_detail, name="project-detail"),
    path("projects/<int:pk>/generate-quote/", views.project_generate_quote, name="project-generate-quote"),
    path("projects/<int:pk>/boq/", views.project_boq, name="project-boq"),
    path("projects/<int:project_pk>/rfq/upload/", views.rfq_upload, name="rfq-upload"),
    path("projects/<int:project_pk>/rfq/list/", views.rfq_list, name="rfq-list"),
    path("projects/<int:project_pk>/rfq/parse/", views.rfq_parse, name="rfq-parse"),
    path("projects/<int:project_pk>/estimation/", views.project_estimation, name="project-estimation"),
    path("estimates/<int:estimate_id>/generate-pdf/", views.estimate_generate_pdf, name="estimate-generate-pdf"),
    path("estimates/<int:estimate_id>/send-email/", views.estimate_send_email, name="estimate-send-email"),
    path("estimate-case/", views.estimate_case, name="estimate-case"),
    path("quotes/", views.quotes_list, name="quotes-list"),
    path("quotes/table/", views.quotes_table, name="quotes-table"),
    path("quotes/<int:pk>/", views.quote_detail, name="quotes-detail"),
    path("quotes/<int:pk>/edit/", views.quotes_edit, name="quotes-edit"),
    path("quotes/<int:pk>/generate-pdf/", views.quote_generate_pdf, name="quote-generate-pdf"),
    path("quotes/<int:pk>/pdf/", views.quote_pdf_download, name="quote-pdf-download"),
    path("quotes/<int:quote_pk>/revisions/<int:revision_id>/pdf/", views.quote_revision_pdf_download, name="quote-revision-pdf-download"),
    path("quotes/<int:pk>/items/", views.quote_items, name="quote-items"),
    path("settings/profile/", views.profile_settings, name="profile-settings"),
    path("settings/profile/password/", views.profile_password, name="profile-password"),
]
