import logging

from sqlalchemy.orm import Session

from app.core.observability import BUSINESS_EVENTS

from app.models import AuditLog, User

logger = logging.getLogger("epharma.audit")


def log_action(
    db: Session, actor: User | None, action: str, entity: str, entity_id: int | None, detail: str | None = None
) -> None:
    """Add an audit entry. It is saved together with the caller's commit (same transaction)."""
    db.add(AuditLog(actor_id=actor.id if actor else None, action=action, entity=entity,
                    entity_id=entity_id, detail=detail))
    # Also a log line and a metric, so the event can be searched in Loki and counted in Grafana.
    BUSINESS_EVENTS.labels(action).inc()
    logger.info("%s %s #%s", action, entity, entity_id,
                extra={"action": action, "entity": entity, "entity_id": entity_id,
                       "actor_id": actor.id if actor else None, "actor_role": actor.role.value if actor else None})
