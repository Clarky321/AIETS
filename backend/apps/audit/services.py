from uuid import UUID, uuid4

from apps.accounts.models import User
from apps.organizations.models import Organization

from .models import Action, AuditEvent


def record(
    action: Action,
    *,
    actor: User | None,
    organization: Organization | None = None,
    target_id: UUID | None = None,
    metadata: dict[str, str | bool] | None = None,
    request_id: UUID | None = None,
) -> None:
    AuditEvent.objects.create(
        action=action,
        actor=actor,
        organization=organization,
        target_id=target_id,
        metadata=metadata or {},
        request_id=request_id or uuid4(),
    )
