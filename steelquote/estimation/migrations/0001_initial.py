from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("accounts", "0001_initial"),
        ("rfq", "0001_initial"),
        ("suppliers", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Estimate",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_estimate_set", to=settings.AUTH_USER_MODEL)),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_estimate_set", to=settings.AUTH_USER_MODEL)),
                ("version", models.PositiveIntegerField(default=1)),
                ("status", models.CharField(choices=[("draft", "Draft"), ("under_review", "Under Review"), ("approved", "Approved"), ("sent", "Sent")], default="draft", max_length=32)),
                ("tonnage", models.DecimalField(decimal_places=2, default=Decimal("0"), max_digits=12)),
                ("direct_cost", models.DecimalField(decimal_places=2, default=Decimal("0"), max_digits=15)),
                ("contingency", models.DecimalField(decimal_places=2, default=Decimal("0"), max_digits=15)),
                ("overheads", models.DecimalField(decimal_places=2, default=Decimal("0"), max_digits=15)),
                ("margin_pct", models.DecimalField(decimal_places=2, default=Decimal("0"), max_digits=5)),
                ("sell_price", models.DecimalField(decimal_places=2, default=Decimal("0"), max_digits=15)),
                ("vat_5pct", models.DecimalField(decimal_places=2, default=Decimal("0"), max_digits=15)),
                ("grand_total", models.DecimalField(decimal_places=2, default=Decimal("0"), max_digits=15)),
                ("notes", models.TextField(blank=True)),
                ("approved_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="approved_estimate_set", to=settings.AUTH_USER_MODEL)),
                ("prepared_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="prepared_estimate_set", to=settings.AUTH_USER_MODEL)),
                ("project", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="estimates", to="rfq.project")),
            ],
            options={
                "ordering": ("-created_at",),
                "verbose_name": "Estimate",
                "verbose_name_plural": "Estimates",
                "unique_together": {("project", "version")},
            },
        ),
        migrations.CreateModel(
            name="EstimateItem",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_estimateitem_set", to=settings.AUTH_USER_MODEL)),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_estimateitem_set", to=settings.AUTH_USER_MODEL)),
                ("category", models.CharField(choices=[
                    ("material", "Material"),
                    ("fabrication", "Fabrication"),
                    ("connections", "Connections"),
                    ("surface_treatment", "Surface Treatment"),
                    ("erection", "Erection"),
                    ("logistics", "Logistics"),
                    ("overhead", "Overhead"),
                    ("contingency", "Contingency"),
                    ("margin", "Margin"),
                ], max_length=32)),
                ("description", models.CharField(blank=True, max_length=255)),
                ("quantity", models.DecimalField(decimal_places=2, max_digits=12)),
                ("unit", models.CharField(max_length=32)),
                ("unit_cost", models.DecimalField(decimal_places=2, max_digits=12)),
                ("total_cost", models.DecimalField(decimal_places=2, max_digits=15)),
                ("metadata", models.JSONField(blank=True, default=dict)),
                ("estimate", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="items", to="estimation.estimate")),
            ],
            options={
                "verbose_name": "Estimate Item",
                "verbose_name_plural": "Estimate Items",
            },
        ),
        migrations.CreateModel(
            name="UnitCost",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_unitcost_set", to=settings.AUTH_USER_MODEL)),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_unitcost_set", to=settings.AUTH_USER_MODEL)),
                ("description", models.CharField(max_length=255)),
                ("price", models.DecimalField(decimal_places=2, max_digits=12)),
                ("currency", models.CharField(default="AED", max_length=8)),
                ("validity_from", models.DateField()),
                ("validity_to", models.DateField()),
                ("supplier", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="unit_costs", to="suppliers.supplier")),
            ],
            options={
                "ordering": ("description",),
                "verbose_name": "Unit Cost",
                "verbose_name_plural": "Unit Costs",
            },
        ),
        migrations.CreateModel(
            name="RateSchedule",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_rateschedule_set", to=settings.AUTH_USER_MODEL)),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_rateschedule_set", to=settings.AUTH_USER_MODEL)),
                ("labor_shop_rate", models.DecimalField(decimal_places=2, max_digits=10)),
                ("labor_site_rate", models.DecimalField(decimal_places=2, max_digits=10)),
                ("crane_class_rate_per_hour", models.DecimalField(decimal_places=2, max_digits=10)),
                ("truck_rate_per_km", models.DecimalField(decimal_places=2, max_digits=10)),
                ("updated_at_external", models.DateTimeField(blank=True, null=True)),
            ],
            options={
                "verbose_name": "Rate Schedule",
                "verbose_name_plural": "Rate Schedules",
            },
        ),
        migrations.CreateModel(
            name="Rule",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_rule_set", to=settings.AUTH_USER_MODEL)),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_rule_set", to=settings.AUTH_USER_MODEL)),
                ("key", models.CharField(max_length=255)),
                ("value", models.JSONField()),
                ("effective_date", models.DateField()),
                ("notes", models.TextField(blank=True)),
            ],
            options={
                "verbose_name": "Rule",
                "verbose_name_plural": "Rules",
                "unique_together": {("key", "effective_date")},
            },
        ),
        migrations.CreateModel(
            name="Risk",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_risk_set", to=settings.AUTH_USER_MODEL)),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_risk_set", to=settings.AUTH_USER_MODEL)),
                ("description", models.CharField(max_length=255)),
                ("likelihood", models.DecimalField(decimal_places=2, max_digits=5)),
                ("impact", models.DecimalField(decimal_places=2, max_digits=5)),
                ("contingency_pct", models.DecimalField(decimal_places=2, max_digits=5)),
            ],
            options={
                "verbose_name": "Risk",
                "verbose_name_plural": "Risks",
            },
        ),
        migrations.CreateModel(
            name="SimilarJob",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_similarjob_set", to=settings.AUTH_USER_MODEL)),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_similarjob_set", to=settings.AUTH_USER_MODEL)),
                ("summary", models.CharField(max_length=255)),
                ("sector", models.CharField(max_length=50)),
                ("tonnage", models.DecimalField(decimal_places=2, max_digits=10)),
                ("finishes", models.CharField(blank=True, max_length=255)),
                ("shop_hours", models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True)),
                ("site_hours", models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True)),
                ("final_cost", models.DecimalField(decimal_places=2, max_digits=15)),
                ("embedding", models.JSONField(blank=True, default=list)),
            ],
            options={
                "verbose_name": "Similar Job",
                "verbose_name_plural": "Similar Jobs",
            },
        ),
        migrations.AddIndex(
            model_name="estimateitem",
            index=models.Index(fields=["estimate", "category"], name="estimation_e_estimat_a2ffd5_idx"),
        ),
        migrations.AddIndex(
            model_name="unitcost",
            index=models.Index(fields=["validity_to"], name="estimation_u_validit_58a4a4_idx"),
        ),
    ]
