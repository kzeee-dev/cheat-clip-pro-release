"""Standard-library-only helpers for administrative access checks."""

import ipaddress
import secrets


def is_admin_access_allowed(\n    client_host: str,\n    admin_key: str,\n    provided_key: str = "",\n    allow_loopback_without_key: bool = True,\n) -> bool:
    """Require a matching key when configured; otherwise allow loopback only."""
    if admin_key:
        return secrets.compare_digest((provided_key or "").strip(), admin_key)

    if not allow_loopback_without_key:
        return False

    try:
        return ipaddress.ip_address(client_host).is_loopback
    except (TypeError, ValueError):
        return False
