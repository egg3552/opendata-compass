import uuid

from django.db import models


class ResearchSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.TextField(max_length=2000)
    requirements = models.JSONField(default=dict)
    recommendations = models.JSONField(default=list)
    transparency = models.JSONField(default=dict)
    status = models.CharField(max_length=24, default="complete")
    error_message = models.TextField(blank=True)
    datahub_document_urn = models.CharField(max_length=512, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.question[:80]
