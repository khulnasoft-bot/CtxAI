"""
Database-backed authentication manager.
Replaces in-memory auth with persistent storage.
"""

import secrets
import hashlib
import uuid
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import jwt
import time

from helpers.logging_config import logger
from helpers import settings
from helpers.db_client import get_db_context
from helpers.db_models import User, APIKey, RefreshToken
from helpers.db_migrations import log_audit_event


class DatabaseAuthManager:
    """Database-backed authentication and authorization manager."""

    def __init__(self):
        self.secret_key = settings.get_settings().get("jwt_secret_key", secrets.token_hex(32))
        self.algorithm = "HS256"
        self.token_expiry = 3600  # 1 hour
        self.refresh_token_expiry = 604800  # 7 days

    def authenticate_user(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        """Authenticate user with username and password."""
        with get_db_context() as session:
            user = session.query(User).filter(User.username == username).first()

            if not user or not user.is_active:
                logger.warning("Authentication failed", username=username, reason="user_not_found")
                log_audit_event("login", "failure", resource="user", resource_id=username)
                return None

            if not user.verify_password(password):
                logger.warning("Authentication failed", username=username, reason="invalid_password")
                log_audit_event("login", "failure", resource="user", resource_id=username, user_id=user.id)
                return None

            # Update last login
            user.last_login = datetime.utcnow()
            session.commit()

            logger.info("User authenticated", user_id=user.id, username=username)
            log_audit_event("login", "success", user_id=user.id, resource="user", resource_id=user.id)

            return {
                "user_id": user.id,
                "username": user.username,
                "roles": [role.name for role in user.roles]
            }

    def create_token(self, user_id: str, roles: List[str] = None, metadata: Dict[str, Any] = None) -> str:
        """Create a JWT token for the user."""