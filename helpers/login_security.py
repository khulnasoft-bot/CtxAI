"""
Login security - brute force protection and rate limiting.
"""

import time
import hashlib
from typing import Tuple, Optional, Dict

from helpers.logging_config import logger
from helpers import redis_client


class LoginSecurityManager:
    """Manages login rate limiting and brute force protection."""
