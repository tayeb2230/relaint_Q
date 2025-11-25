"""AI Parser app configuration."""
from django.apps import AppConfig


class AiParserConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "steelquote.ai_parser"
    verbose_name = "AI Parser"


