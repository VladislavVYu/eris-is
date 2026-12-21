from src.db.models import AuditLog


def write_audit(session, user_role, action_type, object_type, object_id=None, details=""):
    log = AuditLog(
        user_role=user_role, action_type=action_type,
        object_type=object_type, object_id=object_id, details=details,
    )
    session.add(log)
    session.commit()
