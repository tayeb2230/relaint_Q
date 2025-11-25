"""Estimation viewsets."""
from __future__ import annotations

import logging
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List

from django.db.models import Prefetch

from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication

logger = logging.getLogger(__name__)

from steelquote.accounts.permissions import (
    ROLE_ADMIN,
    ROLE_ESTIMATOR,
    ROLE_ENGINEERING,
    ROLE_FINANCE,
    ROLE_SALES,
    RolePermission,
)
from steelquote.common.viewsets import AuditModelViewSet

from .filters import EstimateFilter
from .models import Estimate, EstimateItem, RateSchedule, Risk, Rule, SimilarJob, UnitCost
from .serializers import (
    EstimateItemSerializer,
    EstimatePricePreviewSerializer,
    EstimateSerializer,
    GPTEstimateRequestSerializer,
    RateScheduleSerializer,
    RiskSerializer,
    RuleSerializer,
    SimilarJobSerializer,
    UnitCostSerializer,
)
from steelquote.common.gpt_service import GPTServiceError, generate_estimate


class CsrfExemptSessionAuthentication(SessionAuthentication):
    """Session auth that skips CSRF enforcement for trusted first-party calls."""

    def enforce_csrf(self, request):
        return


def _collect_project_ai_context(project) -> Dict[str, Any]:
    """Gather project, RFQ, and BOQ context to brief the AI model."""
    attachments: List[Dict[str, str]] = []
    context_lines: List[str] = []
    scope_fragments: List[str] = []
    area: float | None = None

    client = getattr(project, "client", None)
    if client:
        context_lines.append(f"Client: {client.name}.")

    if project.site_location:
        context_lines.append(f"Site location: {project.site_location}.")

    sector_display = getattr(project, "get_sector_display", lambda: project.sector)()
    scope_fragments.append(f"Sector: {sector_display}")

    latest_rfq = (
        project.rfqs.prefetch_related(Prefetch("boq_items"), Prefetch("files"))
        .order_by("-received_at")
        .first()
    )

    tonnage_tonnes: float | None = None
    connections_total: int | None = None
    finishes: set[str] = set()
    grades: set[str] = set()

    if latest_rfq:
        if latest_rfq.summary:
            scope_fragments.append(latest_rfq.summary.strip())
        if latest_rfq.notes:
            context_lines.append(f"RFQ notes: {latest_rfq.notes.strip()}")

        boq_items = list(latest_rfq.boq_items.all())

        weight_total = Decimal("0")
        surface_total = Decimal("0")
        connection_total_int = 0

        for item in boq_items:
            if item.weight_kg:
                weight_total += item.weight_kg
            if item.surface_area_m2:
                surface_total += item.surface_area_m2
            if item.connection_count:
                connection_total_int += item.connection_count
            if item.finish:
                finishes.add(item.finish)
            if item.grade:
                grades.add(item.grade)

        if weight_total > 0:
            tonnage_tonnes = float(weight_total / Decimal("1000"))
        if surface_total > 0:
            area = float(surface_total)
        if connection_total_int > 0:
            connections_total = connection_total_int

        top_items = boq_items[:3]
        if top_items:
            formatted_items = []
            for item in top_items:
                descriptor = f"{item.code}: {item.description[:80]}".strip()
                descriptor += f" (qty {float(item.quantity):g} {item.unit})"
                formatted_items.append(descriptor)
            context_lines.append("Sample BOQ lines: " + "; ".join(formatted_items))

        for rfq_file in latest_rfq.files.all():
            file_name = Path(rfq_file.file.name or "").name or "rfq-file"
            attachments.append(
                {
                    "name": file_name,
                    "description": f"{rfq_file.file_type.upper()} file (parse status: {rfq_file.parse_status})",
                }
            )

    latest_estimate = project.estimates.order_by("-created_at").first()
    if latest_estimate:
        if tonnage_tonnes is None and latest_estimate.tonnage:
            tonnage_tonnes = float(latest_estimate.tonnage)
        if latest_estimate.margin_pct:
            context_lines.append(f"Previous estimate margin: {float(latest_estimate.margin_pct):.1f}%.")
        if latest_estimate.grand_total:
            context_lines.append(f"Previous estimate total: {float(latest_estimate.grand_total):,.2f} AED.")

    if tonnage_tonnes:
        context_lines.append(f"Structural steel weight: {tonnage_tonnes:.2f} tonnes (from RFQ/estimate data).")
    if area:
        context_lines.append(f"Surface area referenced in RFQ: {area:.2f} m^2.")
    if connections_total:
        context_lines.append(f"Approximate connection count: {connections_total}.")
    if finishes:
        context_lines.append("Surface treatments specified: " + ", ".join(sorted(finishes)))
    if grades:
        context_lines.append("Steel grades specified: " + ", ".join(sorted(grades)))

    scope_text = ". ".join([fragment for fragment in scope_fragments if fragment]).strip()

    return {
        "scope": scope_text,
        "context_lines": context_lines,
        "attachments": attachments,
        "area": area,
    }


class EstimateViewSet(AuditModelViewSet):
    queryset = Estimate.objects.select_related("project", "project__client", "prepared_by", "approved_by").prefetch_related("items")
    serializer_class = EstimateSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_ESTIMATOR, ROLE_FINANCE}
    search_fields = ("project__code", "project__name")
    ordering_fields = ("created_at", "status", "version")
    filterset_class = EstimateFilter

    @action(detail=True, methods=["post"], url_path="price-preview")
    def price_preview(self, request, pk=None):
        estimate = self.get_object()
        serializer = EstimatePricePreviewSerializer(data=request.data, context={"estimate": estimate})
        serializer.is_valid(raise_exception=True)
        preview = serializer.save()
        return Response(preview, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['post'], url_path='calculate')
    def calculate_cost(self, request):
        """
        Calculate cost breakdown for a steel project (NEW FEATURE).
        
        POST /api/estimation/estimates/calculate/
        {
            "tonnage": 600,
            "surface_area": 5000,
            "connections": 4000,
            "distance_km": 100,
            "building_type": "warehouse",
            "finish": "blast_prime"
        }
        """
        try:
            from .services.calc import CalcInputs, compute_breakdown
            
            data = request.data
            
            inputs = CalcInputs(
                tonnage_t=Decimal(str(data.get('tonnage', 600))),
                surface_area_m2=Decimal(str(data.get('surface_area', 5000))),
                connections_count=int(data.get('connections', 4000)),
                distance_km=Decimal(str(data.get('distance_km', 100))),
                building_type=data.get('building_type', 'warehouse'),
                finish=data.get('finish', 'blast_prime'),
            )
            
            breakdown = compute_breakdown(inputs)
            
            return Response({
                'success': True,
                'breakdown': breakdown,
                'summary': {
                    'tonnage': breakdown['tonnage'],
                    'direct_cost': breakdown['direct_cost'],
                    'sell_price': breakdown['sell_price'],
                    'grand_total': breakdown['grand_total'],
                    'margin_pct': breakdown['margin_pct'],
                }
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(methods=['post'], detail=True, url_path='generate-pdf')
    def generate_pdf(self, request, pk=None):
        """
        Generate PDF quotation for estimate.
        
        POST /api/estimation/estimates/{id}/generate-pdf/
        """
        estimate = self.get_object()
        project = estimate.project
        
        try:
            from steelquote.quotations.pdf_generator import generate_quotation_pdf
            
            language = request.data.get('language', 'en')
            file_path, is_pdf, error_message = generate_quotation_pdf(project, estimate, language)
            
            if is_pdf:
                return Response({
                    'success': True,
                    'message': 'PDF generated successfully',
                    'pdf_filename': file_path.name,
                    'pdf_path': str(file_path),
                    'is_pdf': True
                })
            else:
                return Response({
                    'success': False,
                    'error': error_message or 'PDF generation failed. A text file was generated instead.',
                    'pdf_filename': file_path.name,
                    'pdf_path': str(file_path),
                    'is_pdf': False,
                    'fallback_file': True
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
        except Exception as e:
            logger.error(f"PDF generation failed: {e}")
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(methods=['post'], detail=True, url_path='send-email')
    def send_email(self, request, pk=None):
        """
        Send quotation via email.
        
        POST /api/estimation/estimates/{id}/send-email/
        {
            "recipients": ["client@example.com"],
            "cc": ["sales@company.com"],
            "message": "Optional custom message"
        }
        """
        estimate = self.get_object()
        project = estimate.project
        
        recipients = request.data.get('recipients', [])
        if not recipients:
            return Response({
                'success': False,
                'error': 'No recipients provided'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            from steelquote.quotations.pdf_generator import generate_quotation_pdf
            from steelquote.quotations.email_sender import send_quotation_email
            
            # Generate PDF first
            file_path, is_pdf, error_message = generate_quotation_pdf(project, estimate)
            
            if not is_pdf:
                return Response({
                    'success': False,
                    'error': error_message or 'PDF generation failed. Cannot send email without PDF.'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            # Send email
            success = send_quotation_email(
                project=project,
                estimate=estimate,
                pdf_path=file_path,
                recipients=recipients,
                cc=request.data.get('cc', []),
                message=request.data.get('message', '')
            )
            
            if success:
                return Response({
                    'success': True,
                    'message': f'Quotation sent to {", ".join(recipients)}'
                })
            else:
                return Response({
                    'success': False,
                    'error': 'Email delivery failed'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
        except Exception as e:
            logger.error(f"Email sending failed: {e}")
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class EstimateItemViewSet(AuditModelViewSet):
    queryset = EstimateItem.objects.select_related("estimate", "estimate__project")
    serializer_class = EstimateItemSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_ESTIMATOR}
    search_fields = ("description",)
    ordering_fields = ("category", "total_cost")


class UnitCostViewSet(AuditModelViewSet):
    queryset = UnitCost.objects.select_related("supplier")
    serializer_class = UnitCostSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_FINANCE}
    search_fields = ("description",)
    ordering_fields = ("validity_to", "price")


class ReliantEstimateAPIView(APIView):
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_ESTIMATOR, ROLE_ENGINEERING, ROLE_SALES, ROLE_FINANCE}
    authentication_classes = (CsrfExemptSessionAuthentication, JWTAuthentication)

    def post(self, request):
        serializer = GPTEstimateRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        project = data.get("project")
        project_context: Dict[str, Any] = {"scope": "", "context_lines": [], "attachments": [], "area": None}
        if project:
            project_context = _collect_project_ai_context(project)

        project_name: str = data.get("project_name") or getattr(project, "name", "Unnamed Project")
        scope: str = (data.get("scope") or project_context.get("scope") or "").strip()
        area_value = data.get("area") or project_context.get("area") or 0.0
        instructions: str = data.get("instructions", "")
        response_format: str = data.get("response_format", "text")
        attachments = list(data.get("attachments") or [])
        attachments.extend(project_context.get("attachments", []))
        temperature: float = data.get("temperature", 0.2)

        prompt_lines = [
            f"Prepare a cost estimate, pricing breakdown, and executive summary for project {project_name}.",
        ]
        if scope:
            prompt_lines.append(f"Scope: {scope}")
        if area_value and area_value > 0:
            prompt_lines.append(f"Total area: {float(area_value):.2f} m^2")

        context_lines = project_context.get("context_lines", [])
        if context_lines:
            prompt_lines.append("Project context:")
            prompt_lines.extend(context_lines)

        prompt_lines.append("Ensure figures align with Q4-2025 Middle East cost baselines.")
        if instructions:
            prompt_lines.append(f"Additional instructions: {instructions}")
        prompt = "\n".join(prompt_lines)

        try:
            report = generate_estimate(
                prompt,
                attachments=attachments,
                temperature=temperature,
                response_format="json" if response_format == "json" else None,
            )
        except GPTServiceError as exc:
            return Response({"success": False, "error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response({"success": True, "report": report})


class RateScheduleViewSet(AuditModelViewSet):
    queryset = RateSchedule.objects.all()
    serializer_class = RateScheduleSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_FINANCE}


class RuleViewSet(AuditModelViewSet):
    queryset = Rule.objects.all()
    serializer_class = RuleSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_FINANCE}
    search_fields = ("key",)


class RiskViewSet(AuditModelViewSet):
    queryset = Risk.objects.all()
    serializer_class = RiskSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_ESTIMATOR, ROLE_FINANCE}


class SimilarJobViewSet(AuditModelViewSet):
    queryset = SimilarJob.objects.all()
    serializer_class = SimilarJobSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_ESTIMATOR, ROLE_FINANCE}
    search_fields = ("summary", "sector")
