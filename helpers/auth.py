"""
JWT-based authentication and authorization for CtxAI.
Provides secure user sessions, RBAC, and API key management.
"""

import jwt
import time
import secrets
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from functools import wraps

from helpers.logging_config import logger
from helpers import settings


class AuthManager:
    """Central authentication and authorization manager."""

    def __init__(self):
        self.secret_key = settings.get_settings().get("jwt_secret_key", secrets.token_hex(32))
        self.algorithm = "HS256"
        self.token_expiry = 3600  # 1 hour

    def create_token(self, user_id: str, roles: List[str] = None, metadata: Dict[str, Any] = None) -> str:
        """Create a JWT token for the user."""
        if roles is None:
            roles = ["user"]
        if metadata is None:
            metadata = {}

        payload = {
            "sub": user_id,
            "roles": roles,
            "iat": int(time.time()),
            "exp": int(time.time()) + self.token_expiry,
            **metadata
        }

        token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
        logger.info("JWT token created", user_id=user_id, roles=roles)
        return token

    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Verify and decode a JWT token."""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])

            # Check expiry
            if payload.get("exp", 0) < time.time():
                logger.warning("JWT token expired", user_id=payload.get("sub"))
                return None

            logger.debug("JWT token verified", user_id=payload.get("sub"))
            return payload

        except jwt.ExpiredSignatureError:
            logger.warning("JWT token expired")
            return None
        except jwt.InvalidTokenError as e:
            logger.warning("Invalid JWT token", error=str(e))
            return None

    def get_user_from_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Extract user information from token."""
        payload = self.verify_token(token)
        if not payload:
            return None

        return {
            "user_id": payload["sub"],
            "roles": payload.get("roles", ["user"]),
            "metadata": {k: v for k, v in payload.items() if k not in ["sub", "roles", "iat", "exp"]}
        }

    def has_role(self, user: Dict[str, Any], required_role: str) -> bool:
        """Check if user has the required role."""
        return required_role in user.get("roles", [])

    def require_auth(self, required_roles: List[str] = None):
        """Decorator for requiring authentication and roles."""
        def decorator(func):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                # Extract token from request (this would be implemented in the web framework)
                # For now, this is a placeholder
                request = kwargs.get('request')
                if not request:
                    return {"error": "Authentication required"}, 401

                auth_header = request.headers.get('Authorization', '')
                if not auth_header.startswith('Bearer '):
                    return {"error": "Invalid authorization header"}, 401

                token = auth_header[7:]  # Remove 'Bearer '
                user = self.get_user_from_token(token)

                if not user:
                    return {"error": "Invalid or expired token"}, 401

                if required_roles:
                    if not any(self.has_role(user, role) for role in required_roles):
                        return {"error": "Insufficient permissions"}, 403

                # Add user to kwargs
                kwargs['user'] = user
                return await func(*args, **kwargs)

            return wrapper
        return decorator


# Global auth manager instance
auth_manager = AuthManager()


class APIKeyManager:
    """API key management for external integrations."""

    def __init__(self):
        self.keys = {}  # In production, store in database

    def create_api_key(self, user_id: str, name: str, permissions: List[str] = None) -> str:
        """Create a new API key for a user."""
        if permissions is None:
            permissions = ["read"]

        key = secrets.token_hex(32)
        self.keys[key] = {
            "user_id": user_id,
            "name": name,
            "permissions": permissions,
            "created_at": datetime.utcnow(),
            "last_used": None
        }

        logger.info("API key created", user_id=user_id, name=name, permissions=permissions)
        return key

    def verify_api_key(self, key: str) -> Optional[Dict[str, Any]]:
        """Verify an API key and return associated user info."""
        if key not in self.keys:
            return None

        key_info = self.keys[key]
        key_info["last_used"] = datetime.utcnow()

        return {
            "user_id": key_info["user_id"],
            "permissions": key_info["permissions"],
            "name": key_info["name"]
        }

    def revoke_api_key(self, key: str) -> bool:
        """Revoke an API key."""
        if key in self.keys:
            del self.keys[key]
            logger.info("API key revoked", key=key[:8] + "...")
            return True
        return False

    def list_user_keys(self, user_id: str) -> List[Dict[str, Any]]:
        """List all API keys for a user."""
        return [
            {
                "name": info["name"],
                "permissions": info["permissions"],
                "created_at": info["created_at"],
                "last_used": info["last_used"]
            }
            for info in self.keys.values()
            if info["user_id"] == user_id
        ]


# Global API key manager
api_key_manager = APIKeyManager()


def require_auth(roles: List[str] = None):
    """Convenience decorator for authentication."""
    return auth_manager.require_auth(roles)


def get_current_user() -> Optional[Dict[str, Any]]:
    """Get current user from context (placeholder for framework integration)."""
    # This would be implemented based on the web framework
    return None