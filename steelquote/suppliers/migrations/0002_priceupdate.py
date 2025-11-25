from __future__ import annotations

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("estimation", "0001_initial"),
        ("suppliers", "0001_initial"),
        ("quotations", "0001_initial"),
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="PriceUpdate",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_priceupdate_set", to=settings.AUTH_USER_MODEL)),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_priceupdate_set", to=settings.AUTH_USER_MODEL)),
                ("new_price", models.DecimalField(decimal_places=2, max_digits=12)),
                ("effective_from", models.DateField()),
                ("source_document", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="price_updates", to="quotations.quoterevision")),
                ("unit_cost", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="price_updates", to="estimation.unitcost")),
            ],
            options={
                "ordering": ("-effective_from",),
                "verbose_name": "Price Update",
                "verbose_name_plural": "Price Updates",
            },
        ),
    ]
