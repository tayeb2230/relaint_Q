"""Document endpoints."""
from __future__ import annotations

import hashlib
from typing import Iterable

import numpy as np
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from steelquote.accounts.permissions import ROLE_ADMIN, ROLE_ESTIMATOR, ROLE_FINANCE, RolePermission
from steelquote.common.viewsets import AuditModelViewSet

from .models import Document
from .serializers import DocumentSearchSerializer, DocumentSerializer


def _embed(text: str, dimensions: int = 768) -> np.ndarray:
    """Deterministic embedding stub using hashing."""
    seed = int(hashlib.sha256(text.encode("utf-8")).hexdigest(), 16) % (2**32)
    rng = np.random.default_rng(seed)
    vector = rng.random(dimensions)
    norm = np.linalg.norm(vector) or 1
    return vector / norm


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / ((np.linalg.norm(a) or 1) * (np.linalg.norm(b) or 1)))


class DocumentViewSet(AuditModelViewSet):
    queryset = Document.objects.all()
    serializer_class = DocumentSerializer
    permission_classes = [RolePermission]
    required_roles = {ROLE_ADMIN, ROLE_ESTIMATOR, ROLE_FINANCE}
    search_fields = ("title", "content")

    @action(detail=False, methods=["post"], url_path="search")
    def search(self, request):
        serializer = DocumentSearchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        query_vec = _embed(serializer.validated_data["query"])
        top_k = serializer.validated_data["top_k"]
        results = []
        for doc in self.get_queryset():
            if doc.embedding:
                doc_vec = np.array(doc.embedding)
            else:
                doc_vec = _embed(doc.content)
            score = cosine_similarity(query_vec, doc_vec)
            results.append((score, doc))
        results.sort(key=lambda x: x[0], reverse=True)
        payload = [
            {
                "id": doc.id,
                "title": doc.title,
                "content": doc.content[:500],
                "score": round(score, 4),
                "metadata": doc.metadata,
            }
            for score, doc in results[:top_k]
        ]
        return Response(payload, status=status.HTTP_200_OK)
