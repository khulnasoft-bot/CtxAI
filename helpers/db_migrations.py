"""
Database migration and initialization scripts.
Handles schema creation, seed data, and migrations.
"""

import uuid
from datetime import datetime, timedelta
from helpers.db_client import get_db_context, init_db
from helpers.db_models import User, Role, AuditLog
from helpers.logging_config import logger


def create_system_roles():
    """Create system roles that cannot be deleted."""
    roles = [
        Role(
            id="role_admin",
            name="admin",
            description="Administrator with full system access",
            permissions=["read", "write", "delete", "manage_users", "manage_api_keys", "manage_roles", "audit_logs"],
            is_system=True
        ),
        Role(
            id="role_user",
            name="user",
            description="Regular user with standard access",
            permissions=["read", "write"],
            is_system=True
        ),
        Role(
            id="role_viewer",
            name="viewer",
            description="Read-only access",
            permissions=["read"],
            is_system=True
        ),
        Role(
            id="role_api",
            name="api",
            description="Programmatic API access",
            permissions=["read", "write", "automated_tasks"],
            is_system=True
        ),
        Role(
            id="role_developer",
            name="developer",
            description="Developer with extended access",
            permissions=["read", "write", "delete", "manage_api_keys"],
            is_system=False
        )
    ]
    return roles


def create_default_admin_user(username: str = "admin", password: str = "admin"):
    """Create default admin user."""
    user = User(
        id="user_admin",
        username=username,
        email="admin@ctxai.local"
    )
    user.set_password(password)
    return user


def migrate_to_v1():
    """Initial database migration - creates schema and seed data."""
    with get_db_context() as session:
        # Create system roles
        logger.info("Creating system roles...")
        roles = create_system_roles()
        for role in roles:
            existing = session.query(Role).filter(Role.name == role.name).first()
            if not existing:
                session.add(role)
                logger.info("Created role", role=role.name)
            else:
                logger.debug("Role already exists", role=role.name)

        session.commit()

        # Create default admin user
        logger.info("Creating default admin user...")
        existing_admin = session.query(User).filter(User.username == "admin").first()
        if not existing_admin:
            admin_user = create_default_admin_user()
            admin_role = session.query(Role).filter(Role.name == "admin").first()
            if admin_role:
                admin_user.roles.append(admin_role)
            session.add(admin_user)
            session.commit()
            logger.info("Created default admin user")
            return True
        else:
            logger.debug("Admin user already exists")
            return False


def log_audit_event(
    action: str,
    status: str,
    user_id: str = None,
    resource: str = None,
    resource_id: str = None,
    details: dict = None,
    ip_address: str = None
):
    """Log an audit event."""
    with get_db_context() as session:
        log = AuditLog(
            id=str(uuid.uuid4()),
            user_id=user_id,
            action=action,
            resource=resource,
            resource_id=resource_id,
            status=status,
            details=details,
            ip_address=ip_address
        )
        session.add(log)
        logger.debug("Audit event logged", action=action, status=status, user_id=user_id)


def initialize_database():
    """Full database initialization."""
    try:
        logger.info("Initializing database...")
        init_db()
        migrate_to_v1()
        logger.info("Database initialization complete")
        return True
    except Exception as e:
        logger.error("Database initialization failed", error=str(e))
        raise


def reset_database():
    """Reset database to initial state (WARNING: Data loss!)."""
    try:
        from helpers.db_client import drop_db
        logger.warning("Resetting database...")
        drop_db()
        initialize_database()
        logger.warning("Database reset complete")
        return True
    except Exception as e:
        logger.error("Database reset failed", error=str(e))
        raise
