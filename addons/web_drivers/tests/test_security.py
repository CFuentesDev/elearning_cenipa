from types import SimpleNamespace
from unittest.mock import patch
from odoo.tests import common, tagged
from odoo.exceptions import AccessDenied
from ..models import security
from ..validation import validate_model_values


@tagged('post_install', '-at_install')
class SecurityTest(common.TransactionCase):
    def test_internal_credentials_require_local_edge(self):
        user = self.env['res.users'].create({
            'name': 'Local administration test', 'login': 'security-test-internal',
            'password': 'test-only-strong-password',
            'groups_id': [(6, 0, [self.env.ref('base.group_user').id])],
        })
        for header in (None, '0', 'true'):
            fake = SimpleNamespace(httprequest=SimpleNamespace(remote_addr='203.0.113.10', headers={'X-Cenipa-Admin-Network': header}))
            with patch.object(security, 'request', fake), self.assertRaises(AccessDenied):
                user.with_user(user)._check_credentials('test-only-strong-password', {'interactive': True})
        fake = SimpleNamespace(httprequest=SimpleNamespace(remote_addr='203.0.113.10', headers={'X-Cenipa-Admin-Network': '1'}))
        with patch.object(security, 'request', fake):
            user.with_user(user)._check_credentials('test-only-strong-password', {'interactive': True})

    def test_portal_credentials_remain_public(self):
        user = self.env['res.users'].create({
            'name': 'Portal security test', 'login': 'security-test-portal',
            'password': 'test-only-strong-password',
            'groups_id': [(6, 0, [self.env.ref('base.group_portal').id])],
        })
        fake = SimpleNamespace(httprequest=SimpleNamespace(remote_addr='203.0.113.10', headers={}))
        with patch.object(security, 'request', fake):
            user.with_user(user)._check_credentials('test-only-strong-password', {'interactive': True})

    def test_selection_and_reference_validation(self):
        for values in ({'custom_sex': 'invalid'}, {'custom_country_id': 'abc'}, {'custom_country_id': -1}, {'custom_country_id': 2147483647}):
            with self.subTest(values=values), self.assertRaises(ValueError):
                validate_model_values(self.env, 'res.users', values)

    def test_geographic_relationship_validation(self):
        country = self.env.ref('base.ve')
        state = self.env['res.country.state'].search([('country_id', '!=', country.id)], limit=1)
        with self.assertRaises(ValueError):
            validate_model_values(self.env, 'res.users', {'custom_country_id': country.id, 'custom_state_id': state.id})

    def test_public_proxy_marker_overrides_loopback(self):
        fake = SimpleNamespace(httprequest=SimpleNamespace(remote_addr='127.0.0.1', headers={'X-Cenipa-Admin-Network': '0'}))
        with patch.object(security, 'request', fake):
            self.assertFalse(security.local_admin_request())
        fake.httprequest.headers = {}
        with patch.object(security, 'request', fake):
            self.assertTrue(security.local_admin_request())
