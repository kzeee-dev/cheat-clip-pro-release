# Regression coverage for loopback-only fallback and configured admin keys.
import os
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from starlette.requests import Request

from backend.routers.system import verify_admin_access


def make_request(host: str) -> Request:
    return Request({
        "type": "http",
        "method": "POST",
        "path": "/api/system/restart",
        "headers": [],
        "client": (host, 54321),
        "server": ("127.0.0.1", 8000),
        "scheme": "http",
    })


class VerifyAdminAccessTests(unittest.TestCase):
    def test_unconfigured_key_allows_loopback_ipv4(self):
        with patch.dict(os.environ, {"ADMIN_API_KEY": "", "CHEAT_CLIP_API_KEY": ""}):
            self.assertTrue(verify_admin_access(make_request("127.0.0.1")))

    def test_unconfigured_key_allows_loopback_ipv6(self):
        with patch.dict(os.environ, {"ADMIN_API_KEY": "", "CHEAT_CLIP_API_KEY": ""}):
            self.assertTrue(verify_admin_access(make_request("::1")))

    def test_unconfigured_key_rejects_remote_client(self):
        with patch.dict(os.environ, {"ADMIN_API_KEY": "", "CHEAT_CLIP_API_KEY": ""}):
            with self.assertRaises(HTTPException) as raised:
                verify_admin_access(make_request("192.168.1.25"))
        self.assertEqual(raised.exception.status_code, 403)

    def test_configured_key_rejects_missing_or_wrong_key_even_on_loopback(self):
        with patch.dict(os.environ, {"ADMIN_API_KEY": "expected-secret", "CHEAT_CLIP_API_KEY": ""}):
            for supplied in (None, "wrong-secret"):
                with self.subTest(supplied=supplied):
                    with self.assertRaises(HTTPException) as raised:
                        verify_admin_access(make_request("127.0.0.1"), x_api_key=supplied)
                    self.assertEqual(raised.exception.status_code, 401)

    def test_configured_key_accepts_matching_header(self):
        with patch.dict(os.environ, {"ADMIN_API_KEY": "expected-secret", "CHEAT_CLIP_API_KEY": ""}):
            self.assertTrue(
                verify_admin_access(make_request("192.168.1.25"), x_api_key="expected-secret")
            )

    def test_configured_key_accepts_bearer_header(self):
        with patch.dict(os.environ, {"ADMIN_API_KEY": "expected-secret", "CHEAT_CLIP_API_KEY": ""}):
            self.assertTrue(
                verify_admin_access(
                    make_request("192.168.1.25"),
                    authorization="Bearer expected-secret",
                )
            )


if __name__ == "__main__":
    unittest.main()
