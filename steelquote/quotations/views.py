"""Quotation viewsets and utilities."""
from __future__ import annotations

import io
from django.conf import settings
from django.core.mail import EmailMessage
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from steelquote.accounts.permissions import ROLE_ADMIN, ROLE_ESTIMATOR, ROLE_FINANCE, ROLE_SALES, RolePermission
from steelquote.common.viewsets import AuditModelViewSet
from steelquote.estimation.models import EstimateItem

from .models import Quote, QuoteRevision, TermsTemplate
from .serializers import (
    QuotePDFResponseSerializer,
    QuoteRevisionSerializer,
    QuoteSendSerializer,
    QuoteSerializer,
    TermsTemplateSerializer,
)
from .services import generate_quote_revision


class QuoteViewSet(AuditModelViewSet):
    queryset = Quote.objects.select_related("estimate", "estimate__project", "terms_template")
    serializer_class = QuoteSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_ESTIMATOR, ROLE_SALES, ROLE_FINANCE}
    ordering_fields = ("last_sent_at", "status")

    @action(detail=True, methods=["get"], url_path="pdf")
    def pdf(self, request, pk=None):
        quote = self.get_object()
        revision = generate_quote_revision(quote, request.user)
        data = QuotePDFResponseSerializer(
            {"pdf_url": revision.pdf_file.url, "generated_at": revision.created_at}
        ).data
        return Response(data)

    @action(detail=True, methods=["post"], url_path="send")
    def send(self, request, pk=None):
        quote = self.get_object()
        serializer = QuoteSendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        revision = generate_quote_revision(quote, request.user)
        email = EmailMessage(
            subject=f"Quote for {quote.estimate.project.name}",
            body=serializer.validated_data.get("message", ""),
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=serializer.validated_data["recipients"],
        )
        if revision.pdf_file:
            revision.pdf_file.open("rb")
            email.attach(revision.pdf_file.name, revision.pdf_file.read(), "application/pdf")
            revision.pdf_file.close()
        email.send(fail_silently=True)
        revision.sent_at = timezone.now()
        revision.recipient_emails = serializer.validated_data["recipients"]
        revision.save(update_fields=["sent_at", "recipient_emails", "updated_at"])
        quote.status = Quote.Status.SENT
        quote.last_sent_at = revision.sent_at
        quote.save(update_fields=["status", "last_sent_at", "updated_at"])
        return Response(status=status.HTTP_202_ACCEPTED)


class QuoteRevisionViewSet(AuditModelViewSet):
    queryset = QuoteRevision.objects.select_related("quote")
    serializer_class = QuoteRevisionSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_SALES, ROLE_FINANCE}


class TermsTemplateViewSet(AuditModelViewSet):
    queryset = TermsTemplate.objects.all()
    serializer_class = TermsTemplateSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_ESTIMATOR, ROLE_SALES, ROLE_FINANCE}
