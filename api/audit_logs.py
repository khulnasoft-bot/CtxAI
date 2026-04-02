"""
Audit logging and audit log retrieval endpoints.
"""

import uuid
from datetime import datetime, timedelta
from typing import Optional

from flask import request
from helpers.api import ApiHandler, Request, Response
from helpers.logging_config import logger
from helpers.db_client import get_db_context
from helpers.db_models import AuditLog
from helpers.rbac import require_permission


class AuditLogCreate(ApiHandler):
    """Internal endpoint for creating audit logs."""

    @classmethod
    def requires_auth(cls) -> bool:
        return False  # Internal use only

    @classmethod
    def requires_csrf(cls) -> bool:
        return False

    @classmethod
    def requires_api_key(cls) -> bool:
        return False

    async def process(self, input: dict, request: Request) -> dict | Response:
        # This is called internally from logging utilities
        action = input.get("action", "")
        status = input.get("status", "")
        user_id = input.get("user_id")
        resource = input.get("resource")
        resource_id = input.get("resource_id")
        details = input.get("details")

        with get_db_context() as session:
            log = AuditLog(
                id=str(uuid.uuid4()),