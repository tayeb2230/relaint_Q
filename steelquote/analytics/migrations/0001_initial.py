from __future__ import annotations

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("accounts", "0001_initial"),
        ("rfq", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="WinLossRecord",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_winlossrecord_set", to=settings.AUTH_USER_MODEL)),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_winlossrecord_set", to=settings.AUTH_USER_MODEL)),
                ("status", models.CharField(choices=[("won", "Won"), ("lost", "Lost")], max_length=20)),
                ("reason", models.TextField(blank=True)),
                ("margin_pct", models.DecimalField(blank=True, decimal_places=2, max_digits=6, null=True)),
                ("project", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="winloss_record", to="rfq.project")),
            ],
            options={
                "verbose_name": "Win/Loss Record",
                "verbose_name_plural": "Win/Loss Records",
            },
        ),
    ]
