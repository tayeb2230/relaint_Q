"""Viewsets for RFQ domain."""
from __future__ import annotations

from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from steelquote.accounts.permissions import (
    ROLE_ADMIN,
    ROLE_ENGINEERING,
    ROLE_ESTIMATOR,
    ROLE_SALES,
    RolePermission,
)
from steelquote.common.viewsets import AuditModelViewSet

from .filters import ProjectFilter, RFQFilter
from .models import BOQItem, Project, RFQ, RFQFile
from .serializers import BOQItemSerializer, ProjectSerializer, RFQFileSerializer, RFQSerializer
from .tasks import orchestrate_rfq_parsing


class ProjectViewSet(AuditModelViewSet):
    queryset = Project.objects.select_related("client")
    serializer_class = ProjectSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_ESTIMATOR, ROLE_SALES, ROLE_ENGINEERING}
    filterset_class = ProjectFilter
    search_fields = ("name", "code")
    ordering_fields = ("created_at", "status", "code")
    
    @action(methods=["post"], detail=True, url_path="process")
    def process_rfq_files(self, request, pk=None):
        """
        Trigger AI parsing + cost estimation for project RFQ files.
        
        POST /api/rfq/projects/{id}/process/
        """
        project = self.get_object()
        
        # Check if project has RFQ files
        if not project.rfqs.exists():
            return Response(
                {"error": "No RFQ files found for this project"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        rfq = project.rfqs.first()
        if not rfq.files.exists():
            return Response(
                {"error": "No files uploaded yet"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Trigger async processing
        from steelquote.ai_parser.tasks import parse_rfq_files
        task = parse_rfq_files.delay(project.id)
        
        return Response({
            "status": "processing",
            "message": "AI parsing and estimation started",
            "task_id": task.id,
            "project_id": project.id
        }, status=status.HTTP_202_ACCEPTED)


class RFQViewSet(AuditModelViewSet):
    queryset = RFQ.objects.select_related("project", "project__client").prefetch_related("files", "boq_items")
    serializer_class = RFQSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_ESTIMATOR, ROLE_ENGINEERING, ROLE_SALES}
    filterset_class = RFQFilter
    search_fields = ("project__name", "project__code")
    ordering_fields = ("received_at", "due_date", "status")

    @action(methods=["post"], detail=True, url_path="parse")
    def trigger_parse(self, request, pk=None):
        """
        Trigger AI parsing for RFQ files, followed by automatic estimation.
        
        POST /api/rfq/rfqs/{id}/parse/
        """
        rfq = self.get_object()
        
        # Check if RFQ has files
        if not rfq.files.exists():
            return Response(
                {"success": False, "message": "No files to parse"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Try to trigger AI parsing task
        try:
            from steelquote.ai_parser.tasks import parse_rfq_files
            task = parse_rfq_files.delay(rfq.project.id)
            
            return Response({
                "success": True,
                "message": "AI parsing started! Results will appear shortly.",
                "task_id": task.id,
                "rfq_id": rfq.pk
            }, status=status.HTTP_202_ACCEPTED)
        except Exception as e:
            # Fallback if Celery is not available - run synchronously
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"Celery not available, running parse synchronously: {e}")
            
            try:
                from steelquote.ai_parser.tasks import parse_rfq_files
                result = parse_rfq_files(rfq.project.id)  # Call without .delay()
                
                return Response({
                    "success": True,
                    "message": "AI parsing completed!",
                    "status": result.get("status", "completed"),
                    "rfq_id": rfq.pk
                })
            except Exception as sync_error:
                logger.error(f"Synchronous parse failed: {sync_error}")
                return Response({
                    "success": False,
                    "message": f"Parsing failed: {str(sync_error)}",
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class RFQFileViewSet(AuditModelViewSet):
    queryset = RFQFile.objects.select_related("rfq")
    serializer_class = RFQFileSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_ESTIMATOR, ROLE_ENGINEERING}


class BOQItemViewSet(AuditModelViewSet):
    queryset = BOQItem.objects.select_related("rfq")
    serializer_class = BOQItemSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_ESTIMATOR, ROLE_ENGINEERING}
    search_fields = ("code", "description")
    ordering_fields = ("code", "quantity")
