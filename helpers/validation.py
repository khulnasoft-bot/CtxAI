"""
Input validation module using Pydantic for API security and data integrity.
"""

import re
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator, HttpUrl
from urllib.parse import urlparse
import ipaddress


class MessageInput(BaseModel):
    """Validation model for message API inputs."""
    context_id: str = Field(..., min_length=1, max_length=100, description="Agent context identifier")
    message: str = Field(..., min_length=1, max_length=10000, description="User message text")
    attachments: Optional[List[Dict[str, Any]]] = Field(default_factory=list, description="File attachments")
    lifetime_hours: Optional[int] = Field(default=24, ge=1, le=168, description="Chat lifetime in hours")
    project_name: Optional[str] = Field(None, min_length=1, max_length=50, description="Project name")
    agent_profile: Optional[str] = Field(None, min_length=1, max_length=50, description="Agent profile name")

    @validator('message')
    def sanitize_message_field(cls, v):
        """Sanitize user message to prevent injection attacks."""
        return sanitize_message(v)

    @validator('context_id')
    def validate_context_id(cls, v):
        """Ensure context_id is safe (alphanumeric + hyphens)."""
        if not re.match(r'^[a-zA-Z0-9_-]+$', v):
            raise ValueError('context_id must contain only alphanumeric characters, hyphens, and underscores')
        return v

    @validator('project_name', 'agent_profile')
    def validate_names(cls, v):
        """Validate project and agent names."""
        if v is not None and not re.match(r'^[a-zA-Z0-9_-]+$', v):
            raise ValueError('Names must contain only alphanumeric characters, hyphens, and underscores')
        return v


class FilePathInput(BaseModel):
    """Validation model for file path inputs."""
    path: str = Field(..., min_length=1, max_length=500, description="File path")

    @validator('path')
    def validate_safe_path(cls, v):
        """Prevent path traversal attacks."""
        # Remove any .. or absolute paths that could escape
        if '..' in v or v.startswith('/') or v.startswith('\\'):
            raise ValueError('Invalid path: path traversal not allowed')
        # Allow only safe characters
        if not re.match(r'^[a-zA-Z0-9._/-]+$', v):
            raise ValueError('Path contains invalid characters')
        return v


class UrlInput(BaseModel):
    """Validation model for URL inputs with SSRF protection."""
    url: HttpUrl = Field(..., description="URL to validate")

    @validator('url')
    def prevent_ssrf(cls, v):
        """Prevent Server-Side Request Forgery by blocking internal/private IPs."""
        parsed = urlparse(str(v))
        hostname = parsed.hostname

        if not hostname:
            raise ValueError('Invalid URL: no hostname')

        try:
            # Resolve to IP to check if it's internal
            import socket
            ip = socket.gethostbyname(hostname)

            # Block private IPs, localhost, etc.
            ip_obj = ipaddress.ip_address(ip)
            if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local:
                raise ValueError('URL points to internal/private network (SSRF protection)')

            # Block common internal hostnames
            if hostname.lower() in ['localhost', '127.0.0.1', '0.0.0.0', '::1']:
                raise ValueError('URL points to localhost (SSRF protection)')

        except (socket.gaierror, ValueError) as e:
            if 'SSRF protection' in str(e):
                raise
            # Allow if DNS resolution fails (might be valid external)
            pass

        return v


class PluginInput(BaseModel):
    """Validation model for plugin-related inputs."""
    plugin_name: str = Field(..., min_length=1, max_length=100, description="Plugin name")

    @validator('plugin_name')
    def validate_plugin_name(cls, v):
        """Ensure plugin name is safe."""
        if not re.match(r'^[a-zA-Z0-9_-]+$', v):
            raise ValueError('Plugin name must contain only alphanumeric characters, hyphens, and underscores')
        return v


def validate_api_input(input_data: dict, model_cls) -> BaseModel:
    """Generic function to validate API input against a Pydantic model."""
    try:
        return model_cls(**input_data)
    except Exception as e:
        # Log validation error (without exposing input details)
        from helpers import log
        log.log_error(f"Input validation failed for {model_cls.__name__}: {str(e)}")
        raise ValueError(f"Invalid input: {str(e)}")


# Convenience functions for common validations
def validate_message_input(input_data: dict) -> MessageInput:
    """Validate message API input."""
    return validate_api_input(input_data, MessageInput)

def validate_file_path(path: str) -> str:
    """Validate and return safe file path."""
    model = FilePathInput(path=path)
    return model.path

def validate_url(url: str) -> str:
    """Validate URL for SSRF protection."""
    model = UrlInput(url=url)
    return str(model.url)

def validate_plugin_name(name: str) -> str:
    """Validate plugin name."""
    model = PluginInput(plugin_name=name)
    return model.plugin_name