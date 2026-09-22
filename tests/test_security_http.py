"""Run against an isolated test deployment, never against production accounts.
CENIPA_TEST_URL=http://localhost:9069 python -m unittest discover -s tests -v
The proxy must classify this test client as public (empty admin-networks.conf).
"""
import os
import unittest
import urllib.error
import urllib.request

BASE = os.environ.get('CENIPA_TEST_URL')


@unittest.skipUnless(BASE, 'Set CENIPA_TEST_URL for an isolated HTTP deployment')
class SecurityHTTPTest(unittest.TestCase):
    def fetch(self, path, method='GET', headers=None):
        req = urllib.request.Request(BASE + path, method=method, headers=headers or {})
        try:
            response = urllib.request.urlopen(req, timeout=20)
        except urllib.error.HTTPError as error:
            response = error
        self.addCleanup(response.close)
        return response

    def test_methods(self):
        for method in ('OPTIONS', 'TRACE', 'TRACK'):
            with self.subTest(method=method):
                self.assertEqual(self.fetch('/web/login', method).status, 405)

    def test_health_probe(self):
        self.assertEqual(self.fetch('/healthz').status, 200)
        for method in ('POST', 'OPTIONS', 'TRACE'):
            with self.subTest(method=method):
                self.assertEqual(self.fetch('/healthz', method).status, 405)

    def test_sensitive_routes(self):
        for path in ('/web/database/manager', '/xmlrpc/2/common', '/jsonrpc', '/web_drivers/static/test.xml', '/.env'):
            with self.subTest(path=path):
                self.assertEqual(self.fetch(path).status, 404)

    def test_admin_and_spoofed_headers(self):
        for path in ('/web', '/web/', '/web/session/authenticate'):
            with self.subTest(path=path):
                response = self.fetch(path, headers={'X-Cenipa-Admin-Network': '1', 'X-Forwarded-For': '127.0.0.1'})
                self.assertEqual(response.status, 403)

    def test_error_headers_and_body(self):
        response = self.fetch('/web/database/manager')
        for header in ('Content-Security-Policy', 'X-Content-Type-Options', 'X-Frame-Options', 'Referrer-Policy', 'Permissions-Policy'):
            self.assertTrue(response.headers.get(header), header)
        self.assertIsNone(response.headers.get('Strict-Transport-Security'))
        self.assertNotIn('upgrade-insecure-requests', response.headers.get('Content-Security-Policy', ''))
        self.assertEqual(response.headers.get('Server'), 'nginx')
        body = response.read().decode()
        self.assertIn('No se pudo completar', body)
        self.assertNotIn('Traceback', body)

    def test_login_and_session_cookie(self):
        response = self.fetch('/web/login')
        self.assertEqual(response.status, 200)
        self.assertNotIn('cenipa_captcha', response.read().decode())
        cookie = '; '.join(response.headers.get_all('Set-Cookie', [])).lower()
        self.assertIn('session_id=', cookie)
        self.assertNotIn('secure', cookie)
        for flag in ('httponly', 'samesite=lax'):
            self.assertIn(flag, cookie)

    def test_z_authentication_rate_limit(self):
        statuses = [self.fetch('/web/login', 'POST').status for _ in range(9)]
        self.assertIn(429, statuses)

    def test_qweb_still_accessible(self):
        response = self.fetch('/web/webclient/qweb/test')
        self.assertEqual(response.status, 200)


if __name__ == '__main__':
    unittest.main()
