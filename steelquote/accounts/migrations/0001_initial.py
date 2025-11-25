from __future__ import annotations

from django.conf import settings
from django.db import migrations, models
import django.contrib.auth.models
import django.contrib.auth.validators
import django.utils.timezone


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [
        migrations.CreateModel(
            name="BusinessUnit",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("name", models.CharField(max_length=255, unique=True)),
                ("code", models.CharField(max_length=50, unique=True)),
            ],
            options={
                "verbose_name": "Business Unit",
                "verbose_name_plural": "Business Units",
                "ordering": ("name",),
            },
        ),
        migrations.CreateModel(
            name="Role",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("name", models.CharField(max_length=255, unique=True)),
                ("code", models.CharField(max_length=50, unique=True)),
                ("permissions", models.ManyToManyField(blank=True, to="auth.permission")),
            ],
            options={
                "verbose_name": "Role",
                "verbose_name_plural": "Roles",
                "ordering": ("name",),
            },
        ),
        migrations.CreateModel(
            name="SSOConfiguration",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("provider", models.CharField(max_length=50)),
                ("client_id", models.CharField(max_length=255)),
                ("metadata_url", models.URLField()),
                ("is_active", models.BooleanField(default=False)),
            ],
            options={
                "verbose_name": "SSO Configuration",
                "verbose_name_plural": "SSO Configurations",
            },
        ),
        migrations.CreateModel(
            name="User",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("password", models.CharField(max_length=128, verbose_name="password")),
                ("last_login", models.DateTimeField(blank=True, null=True, verbose_name="last login")),
                ("is_superuser", models.BooleanField(default=False, help_text="Designates that this user has all permissions without explicitly assigning them.", verbose_name="superuser status")),
                ("username", models.CharField(
                    error_messages={"unique": "A user with that username already exists."},
                    help_text="Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only.",
                    max_length=150,
                    unique=True,
                    validators=[django.contrib.auth.validators.UnicodeUsernameValidator()],
                    verbose_name="username",
                )),
                ("first_name", models.CharField(blank=True, max_length=150, verbose_name="first name")),
                ("last_name", models.CharField(blank=True, max_length=150, verbose_name="last name")),
                ("email", models.EmailField(blank=True, max_length=254, verbose_name="email address")),
                ("is_staff", models.BooleanField(default=False, help_text="Designates whether the user can log into this admin site.", verbose_name="staff status")),
                ("is_active", models.BooleanField(default=True, help_text="Designates whether this user should be treated as active. Unselect this instead of deleting accounts.", verbose_name="active")),
                ("date_joined", models.DateTimeField(default=django.utils.timezone.now, verbose_name="date joined")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("phone", models.CharField(blank=True, max_length=32)),
                ("job_title", models.CharField(blank=True, max_length=255)),
                ("business_unit", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="users", to="accounts.businessunit")),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_user_set", to=settings.AUTH_USER_MODEL)),
                ("updated_by", models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_user_set", to=settings.AUTH_USER_MODEL)),
                ("groups", models.ManyToManyField(blank=True, related_name="user_set", related_query_name="user", to="auth.group", verbose_name="groups")),
                ("roles", models.ManyToManyField(blank=True, related_name="users", to="accounts.role")),
                ("user_permissions", models.ManyToManyField(blank=True, related_name="user_set", related_query_name="user", to="auth.permission", verbose_name="user permissions")),
            ],
            options={
                "ordering": ("username",),
            },
            managers=[
                ("objects", django.contrib.auth.models.UserManager()),
            ],
        ),
        # Add audit fields after User is created to avoid circular dependency
        migrations.AddField(
            model_name="businessunit",
            name="created_by",
            field=models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_businessunit_set", to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name="businessunit",
            name="updated_by",
            field=models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_businessunit_set", to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name="role",
            name="created_by",
            field=models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_role_set", to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name="role",
            name="updated_by",
            field=models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_role_set", to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name="ssoconfiguration",
            name="created_by",
            field=models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="created_ssoconfiguration_set", to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name="ssoconfiguration",
            name="updated_by",
            field=models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name="updated_ssoconfiguration_set", to=settings.AUTH_USER_MODEL),
        ),
    ]
