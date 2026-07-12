"""Security helpers shared by the dashboard and tests."""
from __future__ import annotations

from hmac import compare_digest


def access_allowed(configured_token: str | None, supplied_token: str | None) -> bool:
    """Allow local/open mode only when no deployment token is configured."""
    if not configured_token:
        return True
    if not supplied_token:
        return False
    return compare_digest(configured_token, supplied_token)
