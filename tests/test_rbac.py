"""
Tests for role-based access control.
"""

import pytest
from helpers.rbac import RBACManager, Role, require_role, require_permission, ROLES


class TestRBACManager:
    def setup_method(self):
        """Setup for each test."""
        self.rbac = RBACManager()

    def test_register_role(self):
        custom_role = Role("moderator", "Moderator role", ["read", "write", "delete"])
        self.rbac.register_role(custom_role)
        assert "moderator" in self.rbac.roles
        assert self.rbac.roles["moderator"].has_permission("delete")

    def test_assign_role(self):
        assert self.rbac.assign_role("user123", "admin")
        assert "admin" in self.rbac.get_user_roles("user123")

    def test_remove_role(self):
        self.rbac.assign_role("user123", "admin")
        assert self.rbac.remove_role("user123", "admin")
        assert "admin" not in self.rbac.get_user_roles("user123")

    def test_has_permission(self):
        self.rbac.assign_role("user123", "admin")
        assert self.rbac.has_permission("user123", "read")
        assert self.rbac.has_permission("user123", "delete")
        assert not self.rbac.has_permission("user456", "delete")

    def test_has_any_permission(self):
        self.rbac.assign_role("user123", "viewer")
        assert self.rbac.has_any_permission("user123", ["read", "write"])
        assert not self.rbac.has_any_permission("user123", ["write", "delete"])

    def test_has_all_permissions(self):
        self.rbac.assign_role("user123", "admin")
        assert self.rbac.has_all_permissions("user123", ["read", "write", "delete"])
        assert not self.rbac.has_all_permissions("user123", ["read", "invalid"])

    def test_get_user_permissions(self):
        self.rbac.assign_role("user123", "user")
        self.rbac.assign_role("user123", "viewer")
        permissions = self.rbac.get_user_permissions("user123")
        assert "read" in permissions
        assert "write" in permissions

    def test_multiple_roles(self):
        self.rbac.assign_role("user123", "viewer")
        self.rbac.assign_role("user123", "api")
        roles = self.rbac.get_user_roles("user123")
        assert len(roles) == 2
        assert "viewer" in roles
        assert "api" in roles


class TestBuiltInRoles:
    def test_admin_role(self):
        assert "admin" in ROLES
        admin_role = ROLES["admin"]
        assert admin_role.has_permission("manage_users")
        assert admin_role.has_permission("delete")

    def test_user_role(self):
        assert "user" in ROLES
        user_role = ROLES["user"]
        assert user_role.has_permission("read")
        assert user_role.has_permission("write")
        assert not user_role.has_permission("delete")

    def test_viewer_role(self):
        assert "viewer" in ROLES
        viewer_role = ROLES["viewer"]
        assert viewer_role.has_permission("read")
        assert not viewer_role.has_permission("write")

    def test_api_role(self):
        assert "api" in ROLES
        api_role = ROLES["api"]
        assert api_role.has_permission("automated_tasks")
        assert api_role.has_permission("write")
