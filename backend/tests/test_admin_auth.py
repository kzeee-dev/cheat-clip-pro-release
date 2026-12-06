import unittest

from backend.admin_auth import is_admin_access_allowed


class AdminAccessPolicyTests(unittest.TestCase):
    def test_unconfigured_key_allows_loopback_ipv4(self):
        self.assertTrue(is_admin_access_allowed("127.0.0.1", ""))

    def test_unconfigured_key_allows_loopback_ipv6(self):
        self.assertTrue(is_admin_access_allowed("::1", ""))

    def test_unconfigured_key_rejects_remote_and_unknown_clients(self):
        self.assertFalse(is_admin_access_allowed("192.168.1.25", ""))
        self.assertFalse(is_admin_access_allowed("", ""))
        self.assertFalse(is_admin_access_allowed(None, ""))

    def test_server_environment_disables_loopback_fallback(self):\n        self.assertFalse(\n            is_admin_access_allowed("127.0.0.1", "", allow_loopback_without_key=False)\n        )\n\n    def test_configured_key_is_required_even_on_loopback(self):
        self.assertFalse(is_admin_access_allowed("127.0.0.1", "expected-secret"))
        self.assertFalse(is_admin_access_allowed("127.0.0.1", "expected-secret", "wrong-secret"))

    def test_configured_key_accepts_matching_header_from_remote_client(self):
        self.assertTrue(
            is_admin_access_allowed("192.168.1.25", "expected-secret", "expected-secret")
        )

    def test_configured_key_accepts_trimmed_header(self):
        self.assertTrue(
            is_admin_access_allowed("192.168.1.25", "expected-secret", " expected-secret ")
        )


if __name__ == "__main__":
    unittest.main()
