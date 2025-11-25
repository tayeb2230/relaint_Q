from __future__ import annotations

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("accounts", "0001_initial"),
        ("estimation", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="TermsTemplate",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_termstemplate_set", to=settings.AUTH_USER_MODEL)),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_termstemplate_set", to=settings.AUTH_USER_MODEL)),
                ("name", models.CharField(max_length=255)),
                ("language", models.CharField(choices=[("en", "English"), ("ar", "Arabic")], max_length=2)),
                ("body_html", models.TextField()),
            ],
            options={
                "verbose_name": "Terms Template",
                "verbose_name_plural": "Terms Templates",
                "unique_together": {("name", "language")},
            },
        ),
        migrations.CreateModel(
            name="Quote",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_quote_set", to=settings.AUTH_USER_MODEL)),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_quote_set", to=settings.AUTH_USER_MODEL)),
                ("language", models.CharField(choices=[("en", "English"), ("ar", "Arabic")], default="en", max_length=2)),
                ("margin_pct", models.DecimalField(decimal_places=2, max_digits=5)),
                ("validity_days", models.PositiveIntegerField(default=30)),
                ("status", models.CharField(choices=[("draft", "Draft"), ("sent", "Sent"), ("approved", "Approved"), ("declined", "Declined")], default="draft", max_length=20)),
                ("last_sent_at", models.DateTimeField(blank=True, null=True)),
                ("approved_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="approved_quote_set", to=settings.AUTH_USER_MODEL)),
                ("prepared_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="prepared_quote_set", to=settings.AUTH_USER_MODEL)),
                ("estimate", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="quote", to="estimation.estimate")),
                ("terms_template", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="quotes", to="quotations.termstemplate")),
            ],
            options={
                "verbose_name": "Quote",
                "verbose_name_plural": "Quotes",
            },
        ),
        migrations.CreateModel(
            name="QuoteRevision",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_quoterevision_set", to=settings.AUTH_USER_MODEL)),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_quoterevision_set", to=settings.AUTH_USER_MODEL)),
                ("pdf_file", models.FileField(upload_to="quotes/revisions")),
                ("sent_at", models.DateTimeField(blank=True, null=True)),
                ("recipient_emails", models.JSONField(blank=True, default=list)),
                ("change_log", models.JSONField(blank=True, default=dict)),
                ("quote", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="revisions", to="quotations.quote")),
            ],
            options={
                "ordering": ("-created_at",),
                "verbose_name": "Quote Revision",
                "verbose_name_plural": "Quote Revisions",
            },
        ),
    ]
