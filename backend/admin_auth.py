"""Standard-library-only helpers for administrative access checks."""

import ipaddress
import secrets


def is_admin_access_allowed(
    client_host: str,
    admin_key: str,
    provided_key: str = "",
    allow_loopback_without_key: bool = True,
) -> bool:
    """Require a matching key when configured; otherwise allow loopback only."""
    if admin_key:
        return secrets.compare_digest((provided_key or "").strip(), admin_key)

    if not allow_loopback_without_key:
        return False

    try:
        return ipaddress.ip_address(client_host).is_loopback
    except (TypeError, ValueError):
        return False
