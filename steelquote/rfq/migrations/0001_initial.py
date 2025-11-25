from __future__ import annotations

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("clients", "0001_initial"),
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Project",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_project_set", to=settings.AUTH_USER_MODEL)),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_project_set", to=settings.AUTH_USER_MODEL)),
                ("code", models.CharField(max_length=32, unique=True)),
                ("name", models.CharField(max_length=255)),
                ("site_location", models.CharField(blank=True, max_length=255)),
                ("sector", models.CharField(choices=[("warehouse", "Warehouse"), ("mezzanine", "Mezzanine"), ("facade", "Facade"), ("truss", "Truss"), ("misc", "Miscellaneous")], max_length=32)),
                ("status", models.CharField(choices=[("lead", "Lead"), ("estimating", "Estimating"), ("quoted", "Quoted"), ("won", "Won"), ("lost", "Lost"), ("on_hold", "On Hold")], default="lead", max_length=32)),
                ("currency", models.CharField(default="AED", max_length=8)),
                ("business_unit", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="projects", to="accounts.businessunit")),
                ("client", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="projects", to="clients.client")),
            ],
            options={
                "ordering": ("-created_at",),
                "verbose_name": "Project",
                "verbose_name_plural": "Projects",
            },
        ),
        migrations.CreateModel(
            name="RFQ",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_rfq_set", to=settings.AUTH_USER_MODEL)),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_rfq_set", to=settings.AUTH_USER_MODEL)),
                ("received_at", models.DateField()),
                ("due_date", models.DateField(blank=True, null=True)),
                ("source", models.CharField(default="email", max_length=50)),
                ("notes", models.TextField(blank=True)),
                ("status", models.CharField(choices=[("received", "Received"), ("parsing", "Parsing"), ("ready", "Ready"), ("completed", "Completed")], default="received", max_length=32)),
                ("summary", models.TextField(blank=True)),
                ("checklist", models.JSONField(blank=True, default=dict)),
                ("project", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="rfqs", to="rfq.project")),
            ],
            options={
                "ordering": ("-received_at",),
                "verbose_name": "RFQ",
                "verbose_name_plural": "RFQs",
            },
        ),
        migrations.CreateModel(
            name="RFQFile",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_rfqfile_set", to=settings.AUTH_USER_MODEL)),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_rfqfile_set", to=settings.AUTH_USER_MODEL)),
                ("file", models.FileField(upload_to="rfq/files")),
                ("file_type", models.CharField(choices=[("pdf", "PDF"), ("dwg", "DWG"), ("ifc", "IFC"), ("xlsx", "XLSX")], max_length=10)),
                ("pages", models.PositiveIntegerField(default=0)),
                ("parsed_text", models.JSONField(blank=True, default=dict)),
                ("parsed_at", models.DateTimeField(blank=True, null=True)),
                ("parse_status", models.CharField(default="pending", max_length=20)),
                ("rfq", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="files", to="rfq.rfq")),
            ],
            options={
                "ordering": ("file",),
                "verbose_name": "RFQ File",
                "verbose_name_plural": "RFQ Files",
            },
        ),
        migrations.CreateModel(
            name="Drawing",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_drawing_set", to=settings.AUTH_USER_MODEL)),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_drawing_set", to=settings.AUTH_USER_MODEL)),
                ("discipline", models.CharField(max_length=100)),
                ("revision", models.CharField(blank=True, max_length=32)),
                ("metadata", models.JSONField(blank=True, default=dict)),
                ("rfq", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="drawings", to="rfq.rfq")),
            ],
            options={
                "verbose_name": "Drawing",
                "verbose_name_plural": "Drawings",
            },
        ),
        migrations.CreateModel(
            name="BOQItem",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_boqitem_set", to=settings.AUTH_USER_MODEL)),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_boqitem_set", to=settings.AUTH_USER_MODEL)),
                ("code", models.CharField(max_length=64)),
                ("description", models.TextField()),
                ("quantity", models.DecimalField(decimal_places=2, max_digits=12)),
                ("unit", models.CharField(max_length=32)),
                ("weight_kg", models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True)),
                ("surface_area_m2", models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True)),
                ("grade", models.CharField(blank=True, max_length=64)),
                ("finish", models.CharField(blank=True, max_length=64)),
                ("connection_count", models.PositiveIntegerField(default=0)),
                ("rfq", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="boq_items", to="rfq.rfq")),
            ],
            options={
                "verbose_name": "BOQ Item",
                "verbose_name_plural": "BOQ Items",
            },
        ),
        migrations.AddIndex(
            model_name="project",
            index=models.Index(fields=["code"], name="rfq_projec_code_032b5f_idx"),
        ),
        migrations.AddIndex(
            model_name="project",
            index=models.Index(fields=["status"], name="rfq_projec_status_22d7b3_idx"),
        ),
        migrations.AddIndex(
            model_name="rfq",
            index=models.Index(fields=["status"], name="rfq_rfq_status_83979a_idx"),
        ),
        migrations.AddIndex(
            model_name="rfqfile",
            index=models.Index(fields=["file_type"], name="rfq_rfqfil_file_ty_f40ba9_idx"),
        ),
        migrations.AddIndex(
            model_name="boqitem",
            index=models.Index(fields=["code"], name="rfq_boqite_code_b1cf3f_idx"),
        ),
        migrations.AddIndex(
            model_name="boqitem",
            index=models.Index(fields=["rfq", "code"], name="rfq_boqite_rfq_id_5d6a76_idx"),
        ),
    ]
