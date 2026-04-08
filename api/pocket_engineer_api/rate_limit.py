"""Rate limiting configuration for PocketEngineer API.

Uses slowapi if installed; otherwise provides no-op fallbacks.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

try:
    from slowapi import Limiter
    from slowapi.util import get_remote_address

    limiter = Limiter(key_func=get_remote_address)
    has_slowapi = True
except ImportError:
    limiter = None  # type: ignore[assignment]
    has_slowapi = False
    logger.warning("slowapi not installed — rate limiting disabled")
