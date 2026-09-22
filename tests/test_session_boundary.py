"""Optional direct-backend tests for the disposable cenipa_test database only."""
import http.cookiejar
import json
import os
import unittest
import urllib.request
import urllib.error

BACKEND = os.environ.get('CENIPA_TEST_BACKEND')


@unittest.skipUnless(BACKEND, 'Set CENIPA_TEST_BACKEND for disposable cenipa_test only')
class SessionBoundaryTest(unittest.TestCase):
    def setUp(self):
        self.client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def authenticate(self, login, password):
        body = json.dumps({'jsonrpc': '2.0', 'id': 1, 'params': {'db': 'cenipa_test', 'login': login, 'password': password}}).encode()
        req = urllib.request.Request(BACKEND + '/web/session/authenticate', data=body, headers={'Content-Type': 'application/json'})
        with self.client.open(req, timeout=20) as response:
            return json.load(response)

    def test_failed_login_sanitized_without_traceback(self):
        payload = self.authenticate('wrong_user', 'wrong_password')
        self.assertIn('error', payload)
        self.assertNotIn('debug', payload['error'].get('data', {}))
        self.assertNotIn('Traceback', json.dumps(payload))
