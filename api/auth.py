"""
Authentication API endpoints for JWT tokens.
"""

from flask import request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from helpers.api import ApiHandler, Request, Response
from helpers.auth import auth_manager, api_key_manager
from helpers.logging_config import logger


class AuthLogin(ApiHandler):
    """Login endpoint to get JWT token."""

    @classmethod
    def requires_auth(cls) -> bool:
        return False

    @classmethod
    def requires_csrf(cls) -> bool:
        return False

    @classmethod
    def requires_api_key(cls) -> bool:
        return False

    async def process(self, input: dict, request: Request) -> dict | Response:
        username = input.get("username", "")
        password = input.get("password", "")

        # Simple authentication (replace with real user system)
        if username == "admin" and password == "admin":  # TODO: Replace with real auth
            token = auth_manager.create_token(username, roles=["admin", "user"])
            logger.info("User logged in", user_id=username)
            return {"access_token": token, "token_type": "Bearer"}
        else:
            logger.warning("Login failed", username=username)
            return Response('{"error": "Invalid credentials"}', status=401, mimetype="application/json")


class AuthMe(ApiHandler):
    """Get current user info."""

    @classmethod
    def requires_auth(cls) -> bool:
        return True  # Requires JWT

    @classmethod
    def requires_csrf(cls) -> bool:
        return False

    @classmethod
    def requires_api_key(cls) -> bool:
        return False

    async def process(self, input: dict, request: Request) -> dict | Response:
        # Get user from JWT (would be set by middleware)
        user = getattr(request, 'user', None)
        if not user:
            return Response('{"error": "Not authenticated"}', status=401, mimetype="application/json")

        return {
            "user_id": user["user_id"],
            "roles": user["roles"]
        }


class APIKeyCreate(ApiHandler):
    """Create API key for current user."""

    @classmethod
    def requires_auth(cls) -> bool:
        return True

    @classmethod
    def requires_csrf(cls) -> bool:
        return False

    @classmethod
    def requires_api_key(cls) -> bool:
        return False

    async def process(self, input: dict, request: Request) -> dict | Response:
        user = getattr(request, 'user', None)
        if not user:
            return Response('{"error": "Not authenticated"}', status=401, mimetype="application/json")

        name = input.get("name", "")
        permissions = input.get("permissions", ["read"])

        if not name:
            return Response('{"error": "Name is required"}', status=400, mimetype="application/json")

        api_key = api_key_manager.create_api_key(user["user_id"], name, permissions)
        return {"api_key": api_key, "name": name, "permissions": permissions}


class APIKeyList(ApiHandler):
    """List API keys for current user."""

    @classmethod
    def requires_auth(cls) -> bool:
        return True

    @classmethod
    def requires_csrf(cls) -> bool:
        return False

    @classmethod
    def requires_api_key(cls) -> bool:
        return False

    async def process(self, input: dict, request: Request) -> dict | Response:
        user = getattr(request, 'user', None)
        if not user:
            return Response('{"error": "Not authenticated"}', status=401, mimetype="application/json")

        keys = api_key_manager.list_user_keys(user["user_id"])
        return {"api_keys": keys}