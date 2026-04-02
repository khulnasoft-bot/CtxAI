"""
Role-Based Access Control (RBAC) middleware and decorators.
Provides role checking and permission management for API endpoints.
"""

from functools import wraps
from typing import List, Dict, Any, Optional, Callable
from helpers.logging_config import logger
from helpers.auth import auth_manager


class Permission:
    """Base class for defining permissions."""

    def __init__(self, name: str, description: str = ""):
        self.name = name
        self.description = description


class Role:
    """Role definition with associated permissions."""

    def __init__(self, name: str, description: str = "", permissions: List[str] = None):
        self.name = name
        self.description = description
        self.permissions = permissions or []

    def has_permission(self, permission: str) -> bool:
        """Check if role has permission."""
        return permission in self.permissions


# Define standard roles
ROLES = {
    "admin": Role("admin", "Administrator with full access", [
        "read", "write", "delete", "manage_users", "manage_api_keys", "manage_roles"
    ]),
    "user": Role("user", "Regular user with basic access", [
        "read", "write"
    ]),
    "viewer": Role("viewer", "Read-only access", [
        "read"
    ]),
    "api": Role("api", "API-only access", [
        "read", "write", "automated_tasks"
    ])
}


class RBACManager:
    """Manages role-based access control."""

    def __init__(self):
        self.roles = ROLES.copy()
        self.user_roles = {}  # Map user_id -> [roles]

    def register_role(self, role: Role):
        """Register a new role."""
        self.roles[role.name] = role
        logger.info("Role registered", role=role.name, permissions=role.permissions)

    def assign_role(self, user_id: str, role_name: str):
        """Assign a role to a user."""
        if role_name not in self.roles:
            logger.warning("Invalid role", role=role_name)
            return False

        if user_id not in self.user_roles:
            self.user_roles[user_id] = []

        if role_name not in self.user_roles[user_id]:
            self.user_roles[user_id].append(role_name)
            logger.info("Role assigned", user_id=user_id, role=role_name)
            return True

        return False

    def remove_role(self, user_id: str, role_name: str):
        """Remove a role from a user."""
        if user_id in self.user_roles and role_name in self.user_roles[user_id]:
            self.user_roles[user_id].remove(role_name)
            logger.info("Role removed", user_id=user_id, role=role_name)
            return True
        return False

    def has_permission(self, user_id: str, permission: str) -> bool:
        """Check if user has permission."""
        user_roles = self.user_roles.get(user_id, [])
        for role_name in user_roles:
            role = self.roles.get(role_name)
            if role and role.has_permission(permission):
                return True
        return False

    def has_any_permission(self, user_id: str, permissions: List[str]) -> bool:
        """Check if user has any of the permissions."""
        for permission in permissions:
            if self.has_permission(user_id, permission):
                return True
        return False

    def has_all_permissions(self, user_id: str, permissions: List[str]) -> bool:
        """Check if user has all permissions."""
        for permission in permissions:
            if not self.has_permission(user_id, permission):
                return False
        return True

    def get_user_roles(self, user_id: str) -> List[str]:
        """Get all roles for a user."""
        return self.user_roles.get(user_id, [])

    def get_user_permissions(self, user_id: str) -> List[str]:
        """Get all permissions for a user."""
        permissions = set()
        user_roles = self.user_roles.get(user_id, [])
        for role_name in user_roles:
            role = self.roles.get(role_name)
            if role:
                permissions.update(role.permissions)
        return list(permissions)


# Global RBAC manager instance
rbac_manager = RBACManager()


def require_permission(permissions: List[str] | str, require_all: bool = False):
    """Decorator to require specific permissions."""
    if isinstance(permissions, str):
        permissions = [permissions]

    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Get user from kwargs (set by auth middleware)
            user = kwargs.get('user')
            if not user:
                return {"error": "Authentication required"}, 401

            user_id = user.get("user_id")
            if not user_id:
                return {"error": "Invalid user context"}, 401

            # Check permissions
            if require_all:
                has_access = rbac_manager.has_all_permissions(user_id, permissions)
            else:
                has_access = rbac_manager.has_any_permission(user_id, permissions)

            if not has_access:
                logger.warning(
                    "Permission denied",
                    user_id=user_id,
                    required_permissions=permissions
                )
                return {"error": "Insufficient permissions"}, 403

            logger.debug("Permission granted", user_id=user_id, permissions=permissions)
            return await func(*args, **kwargs)

        return wrapper

    return decorator


def require_role(roles: List[str] | str):
    """Decorator to require specific roles."""
    if isinstance(roles, str):
        roles = [roles]

    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Get user from kwargs (set by auth middleware)
            user = kwargs.get('user')
            if not user:
                return {"error": "Authentication required"}, 401

            user_id = user.get("user_id")
            if not user_id:
                return {"error": "Invalid user context"}, 401

            # Check if user has any of the required roles
            user_roles = rbac_manager.get_user_roles(user_id)
            has_role = any(role in user_roles for role in roles)

            if not has_role:
                logger.warning(
                    "Role check failed",
                    user_id=user_id,
                    required_roles=roles,
                    user_roles=user_roles
                )
                return {"error": "Insufficient role"}, 403

            logger.debug("Role check passed", user_id=user_id, roles=roles)
            return await func(*args, **kwargs)

        return wrapper

    return decorator
