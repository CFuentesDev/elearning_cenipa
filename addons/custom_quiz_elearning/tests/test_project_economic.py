# -*- coding: utf-8 -*-
from types import SimpleNamespace
from unittest.mock import patch
from odoo.tests import common, tagged
from odoo import fields
from ..controllers import project_form_controller as controllers


@tagged('post_install', '-at_install')
class ProjectEconomicTest(common.TransactionCase):
    def setUp(self):
        super().setUp()
        self.course = self.env['slide.channel'].create({'name': 'Economic test course'})
        self.project = self.env['slide.project'].create({
            'name': 'Economic test project',
            'channel_id': self.course.id,
            'start_date': fields.Date.today(),
            'total_amount_current_year': 100.0
        })
        self.controller = controllers.ProjectFormController()

    def test_exchange_rate_lookup_and_ves_computation(self):
        # Create an official exchange rate of 55.0 Bs/$
        rate_record = self.env['cenipa.exchange.rate'].create({
            'name': 'Tasa Test BCV',
            'date': fields.Date.today(),
            'rate': 55.0,
            'source': 'manual'
        })
        
        # Verify get_rate_for_date finds the rate
        found_rate = self.env['cenipa.exchange.rate'].get_rate_for_date(fields.Date.today())
        self.assertEqual(found_rate, 55.0)

        # Trigger computation on project
        self.project._compute_exchange_rate()
        self.project._compute_total_amount_ves()

        self.assertEqual(self.project.exchange_rate, 55.0)
        self.assertEqual(self.project.total_amount_ves, 5500.0)

    def test_native_data_returns_exchange_rate(self):
        self.env['cenipa.exchange.rate'].create({
            'name': 'Tasa Test BCV',
            'date': fields.Date.today(),
            'rate': 60.0,
            'source': 'manual'
        })
        fake = SimpleNamespace(env=self.env)
        with patch.object(controllers, 'request', fake):
            data = self.controller.get_native_data(self.project.id)
            self.assertIn('exchange_rate', data)
            self.assertIn('total_amount_ves', data)
            self.assertIn('current_bcv_rate', data)
            self.assertEqual(data['total_amount_current_year'], 100.0)

    def test_action_fetch_bcv_rate_success(self):
        # Test synchronization action with mocked external API response
        with patch.object(type(self.env['cenipa.exchange.rate']), 'fetch_current_bcv_rate', return_value=(899.2705, fields.Date.today(), "Mock API")):
            action = self.env['cenipa.exchange.rate'].action_fetch_bcv_rate()
            self.assertEqual(action.get('type'), 'ir.actions.client')
            self.assertEqual(action.get('tag'), 'display_notification')
            
            latest_rate = self.env['cenipa.exchange.rate'].get_rate_for_date()
            self.assertEqual(latest_rate, 899.2705)
            
            # Project with dummy rate should be updated automatically
            self.project.write({'exchange_rate': 1.0})
            self.env['cenipa.exchange.rate']._sync_projects_exchange_rate()
            self.assertEqual(self.project.exchange_rate, 899.2705)
