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

    def authenticate(self, local):
        body = json.dumps({'jsonrpc': '2.0', 'id': 1, 'params': {'db': 'cenipa_test', 'login': 'admin', 'password': 'admin'}}).encode()
        req = urllib.request.Request(BACKEND + '/web/session/authenticate', data=body, headers={'Content-Type': 'application/json', 'X-Cenipa-Admin-Network': str(local)})
        with self.client.open(req, timeout=20) as response:
            return json.load(response)

    def test_public_internal_login_denied_without_traceback(self):
        payload = self.authenticate(0)
        self.assertIn('error', payload)
        self.assertNotIn('debug', payload['error'].get('data', {}))
        self.assertNotIn('Traceback', json.dumps(payload))

    def test_local_session_cannot_be_reused_publicly(self):
        payload = self.authenticate(1)
        self.assertTrue(payload.get('result', {}).get('uid'), payload)
        req = urllib.request.Request(BACKEND + '/my', headers={'X-Cenipa-Admin-Network': '0'})
        with self.assertRaises(urllib.error.HTTPError) as caught:
            self.client.open(req, timeout=20)
        self.assertEqual(caught.exception.code, 403)
        caught.exception.close()
