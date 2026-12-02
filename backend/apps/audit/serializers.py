from rest_framework import serializers

from .models import AuditEvent


class AuditEventOutput(serializers.ModelSerializer[AuditEvent]):
    class Meta:
        model = AuditEvent
        fields = ("id", "actor", "action", "target_id", "request_id", "occurred_at", "metadata")
