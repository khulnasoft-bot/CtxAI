"""
Token refresh endpoints for JWT rotation and extension.
"""

from flask import request
from helpers.api import ApiHandler, Request, Response
from helpers.db_auth import db_auth_manager
from helpers.logging_config import logger


class TokenRefresh(ApiHandler):
    """Refresh access token using refresh token."""

    @classmethod
    def requires_auth(cls) -> bool:
        return False  # Don't need valid access token

    @classmethod
    def requires_csrf(cls) -> bool:
        return False

    @classmethod
    def requires_api_key(cls) -> bool:
        return False

    async def process(self, input: dict, request: Request) -> dict | Response:
        refresh_token = input.get("refresh_token", "")

        if not refresh_token:
            return Response('{"error": "refresh_token is required"}', status=400, mimetype="application/json")

        new_token = db_auth_manager.verify_refresh_token(refresh_token)

        if not new_token:
            return Response('{"error": "Invalid or expired refresh token"}', status=401, mimetype="application/json")

        logger.info("Access token refreshed")
        return {
            "access_token": new_token,
            "token_type": "Bearer"
        }


class TokenValidate(ApiHandler):
    """Validate current access token."""