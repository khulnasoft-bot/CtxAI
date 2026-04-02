"""
Structured logging utilities for CtxAI.
Provides context-aware logging with trace IDs and structured data.
"""

import logging
import uuid
from contextvars import ContextVar
from typing import Optional, Any

# Context variables for request tracing
trace_id_var: ContextVar[Optional[str]] = ContextVar('trace_id', default=None)
context_id_var: ContextVar[Optional[str]] = ContextVar('context_id', default=None)
agent_id_var: ContextVar[Optional[str]] = ContextVar('agent_id', default=None)

class CtxAILogger:
    """CtxAI logger with context support."""

    def __init__(self, name: str):
        self.logger = logging.getLogger(name)

    def _get_extra(self, **kwargs) -> dict:
        """Get extra fields for logging."""
        extra = {}
        if trace_id := trace_id_var.get():
            extra['trace_id'] = trace_id
        if context_id := context_id_var.get():
            extra['context_id'] = context_id
        if agent_id := agent_id_var.get():
            extra['agent_id'] = agent_id
        extra.update(kwargs)
        return extra

    def debug(self, message: str, **kwargs):
        self.logger.debug(message, extra=self._get_extra(**kwargs))

    def info(self, message: str, **kwargs):
        self.logger.info(message, extra=self._get_extra(**kwargs))

    def warning(self, message: str, **kwargs):
        self.logger.warning(message, extra=self._get_extra(**kwargs))

    def error(self, message: str, exc_info=None, **kwargs):
        self.logger.error(message, exc_info=exc_info, extra=self._get_extra(**kwargs))

    def critical(self, message: str, exc_info=None, **kwargs):
        self.logger.critical(message, exc_info=exc_info, extra=self._get_extra(**kwargs))

# Global logger instance
logger = CtxAILogger('ctxai')

def set_trace_id(trace_id: Optional[str] = None) -> str:
    """Set or generate a trace ID for the current context."""
    if trace_id is None:
        trace_id = str(uuid.uuid4())
    trace_id_var.set(trace_id)
    return trace_id

def set_context_id(context_id: str):
    """Set context ID for logging."""
    context_id_var.set(context_id)

def set_agent_id(agent_id: str):
    """Set agent ID for logging."""
    agent_id_var.set(agent_id)

def log_request_start(method: str, path: str, **kwargs):
    """Log the start of an API request."""
    trace_id = set_trace_id()
    logger.info(f"Request started: {method} {path}", trace_id=trace_id, **kwargs)

def log_request_end(method: str, path: str, status_code: int, duration_ms: float, **kwargs):
    """Log the end of an API request."""
    level = logging.INFO if status_code < 400 else logging.WARNING
    logger.log(level, f"Request completed: {method} {path} -> {status_code}",
               duration_ms=duration_ms, **kwargs)

def log_llm_call(model: str, tokens_in: int, tokens_out: int, duration_ms: float, **kwargs):
    """Log LLM API call."""
    logger.info(f"LLM call: {model}", tokens_in=tokens_in, tokens_out=tokens_out,
                duration_ms=duration_ms, **kwargs)

def log_tool_execution(tool_name: str, duration_ms: float, success: bool, **kwargs):
    """Log tool execution."""
    level = logging.INFO if success else logging.WARNING
    logger.log(level, f"Tool executed: {tool_name}", tool_name=tool_name,
               duration_ms=duration_ms, success=success, **kwargs)

def log_error_with_context(error: Exception, **kwargs):
    """Log an error with full context."""
    logger.error(f"Error: {str(error)}", exc_info=error, **kwargs)