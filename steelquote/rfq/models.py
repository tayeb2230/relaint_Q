"""RFQ domain models."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from steelquote.clients.models import Client
from steelquote.common.models import AuditModel


class Project(AuditModel):
    class Sector(models.TextChoices):
        WAREHOUSE = "warehouse", _("Warehouse")
        MEZZANINE = "mezzanine", _("Mezzanine")
        FACADE = "facade", _("Facade")
        TRUSS = "truss", _("Truss")
        MISC = "misc", _("Miscellaneous")

    class Status(models.TextChoices):
        LEAD = "lead", _("Lead")
        ESTIMATING = "estimating", _("Estimating")
        QUOTED = "quoted", _("Quoted")
        WON = "won", _("Won")
        LOST = "lost", _("Lost")
        ON_HOLD = "on_hold", _("On Hold")

    code = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=255)
    client = models.ForeignKey(Client, related_name="projects", on_delete=models.PROTECT)
    site_location = models.CharField(max_length=255, blank=True)
    sector = models.CharField(max_length=32, choices=Sector.choices)
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.LEAD)
    currency = models.CharField(max_length=8, default="AED")
    business_unit = models.ForeignKey(
        "accounts.BusinessUnit",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="projects",
    )
    team_members_json = models.JSONField(
        default=list,
        blank=True,
        help_text=_("List of team members: [{'name': str, 'role': str, 'initials': str}]")
    )

    class Meta:
        ordering = ("-created_at",)
        verbose_name = _("Project")
        verbose_name_plural = _("Projects")
        indexes = [models.Index(fields=["code"]), models.Index(fields=["status"])]

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"


class RFQ(AuditModel):
    class Status(models.TextChoices):
        RECEIVED = "received", _("Received")
        PARSING = "parsing", _("Parsing")
        READY = "ready", _("Ready")
        COMPLETED = "completed", _("Completed")

    project = models.ForeignKey(Project, related_name="rfqs", on_delete=models.CASCADE)
    received_at = models.DateField()
    due_date = models.DateField(null=True, blank=True)
    source = models.CharField(max_length=50, default="email")
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.RECEIVED)
    summary = models.TextField(blank=True)
    checklist = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ("-received_at",)
        verbose_name = _("RFQ")
        verbose_name_plural = _("RFQs")
        indexes = [models.Index(fields=["status"])]

    def __str__(self) -> str:
        return f"RFQ for {self.project} ({self.received_at})"


class RFQFile(AuditModel):
    class FileType(models.TextChoices):
        PDF = "pdf", _("PDF")
        DWG = "dwg", _("DWG")
        IFC = "ifc", _("IFC")
        XLSX = "xlsx", _("XLSX")

    rfq = models.ForeignKey(RFQ, related_name="files", on_delete=models.CASCADE)
    file = models.FileField(upload_to="rfq/files")
    file_type = models.CharField(max_length=10, choices=FileType.choices)
    pages = models.PositiveIntegerField(default=0)
    parsed_text = models.JSONField(default=dict, blank=True)
    parsed_at = models.DateTimeField(null=True, blank=True)
    parse_status = models.CharField(max_length=20, default="pending")

    class Meta:
        ordering = ("file",)
        verbose_name = _("RFQ File")
        verbose_name_plural = _("RFQ Files")
        indexes = [models.Index(fields=["file_type"])]


class Drawing(AuditModel):
    rfq = models.ForeignKey(RFQ, related_name="drawings", on_delete=models.CASCADE)
    discipline = models.CharField(max_length=100)
    revision = models.CharField(max_length=32, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = _("Drawing")
        verbose_name_plural = _("Drawings")

    def __str__(self) -> str:
        return f"{self.discipline} ({self.revision})"


class BOQItem(AuditModel):
    rfq = models.ForeignKey(RFQ, related_name="boq_items", on_delete=models.CASCADE)
    code = models.CharField(max_length=64)
    description = models.TextField()
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    unit = models.CharField(max_length=32)
    weight_kg = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    surface_area_m2 = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    grade = models.CharField(max_length=64, blank=True)
    finish = models.CharField(max_length=64, blank=True)
    connection_count = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = _("BOQ Item")
        verbose_name_plural = _("BOQ Items")
        indexes = [models.Index(fields=["code"]), models.Index(fields=["rfq", "code"])]

    def __str__(self) -> str:
        return f"{self.code}: {self.description[:50]}"
