"""Analytics endpoints."""
from __future__ import annotations

from datetime import timedelta
from statistics import mean

from django.db.models import Avg, F
from rest_framework.response import Response
from rest_framework.views import APIView

from steelquote.accounts.permissions import ROLE_ADMIN, ROLE_FINANCE, ROLE_SALES, RolePermission
from steelquote.common.viewsets import AuditModelViewSet
from steelquote.quotations.models import Quote
from steelquote.rfq.models import Project

from .models import WinLossRecord
from .serializers import KPIResponseSerializer, WinLossSerializer


class WinLossViewSet(AuditModelViewSet):
    queryset = WinLossRecord.objects.select_related("project")
    serializer_class = WinLossSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_SALES, ROLE_FINANCE}


class KPIView(APIView):
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_SALES, ROLE_FINANCE}

    def get(self, request):  # type: ignore[override]
        quotes = Quote.objects.filter(last_sent_at__isnull=False)
        turnaround: list[float] = []
        for quote in quotes.select_related("estimate"):
            if quote.estimate and quote.estimate.created_at:
                delta = quote.last_sent_at - quote.estimate.created_at  # type: ignore[operator]
                turnaround.append(delta.total_seconds() / 86400)
        quote_turnaround = mean(turnaround) if turnaround else 0.0

        wins = Project.objects.filter(status=Project.Status.WON).count()
        total = Project.objects.filter(status__in=[Project.Status.WON, Project.Status.LOST]).count()
        win_rate = (wins / total) * 100 if total else 0.0

        margin_accuracy = 0.0
        accuracy_samples = []
        for record in WinLossRecord.objects.exclude(margin_pct__isnull=True).select_related("project"):
            estimate = record.project.estimates.order_by("-created_at").first()
            if estimate and estimate.margin_pct is not None and record.margin_pct is not None:
                accuracy_samples.append(abs(float(estimate.margin_pct - record.margin_pct)))
        if accuracy_samples:
            margin_accuracy = max(0.0, 100 - mean(accuracy_samples))

        margin_by_job_type: dict[str, float] = {}
        aggregates = (
            Project.objects.values("sector")
            .filter(estimates__isnull=False)
            .annotate(avg_margin=Avg("estimates__margin_pct"))
        )
        for entry in aggregates:
            margin_by_job_type[entry["sector"]] = float(entry["avg_margin"] or 0)

        serializer = KPIResponseSerializer(
            {
                "quote_turnaround_days": round(quote_turnaround, 2),
                "win_rate": round(win_rate, 2),
                "margin_accuracy": round(margin_accuracy, 2),
                "margin_by_job_type": margin_by_job_type,
            }
        )
        return Response(serializer.data)
