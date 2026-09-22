from types import SimpleNamespace
from unittest.mock import patch
from odoo.tests import common, tagged
from odoo.exceptions import ValidationError
from ..controllers import project_form_controller as controllers


@tagged('post_install', '-at_install')
class ProjectSecurityTest(common.TransactionCase):
    def setUp(self):
        super().setUp()
        self.course = self.env['slide.channel'].create({'name': 'Security test course'})
        self.project = self.env['slide.project'].create({'name': 'Security test project', 'channel_id': self.course.id})
        self.controller = controllers.ProjectFormController()

    def test_non_member_cannot_read_or_modify_project(self):
        outsider = self.env['res.users'].create({'name': 'Other student', 'login': 'security-outsider', 'groups_id': [(6, 0, [self.env.ref('base.group_portal').id])]})
        fake = SimpleNamespace(env=self.env(user=outsider.id))
        with patch.object(controllers, 'request', fake):
            self.assertFalse(self.controller.get_native_data(self.project.id)['success'])
            self.assertFalse(self.controller.submit_native_data(self.project.id, {'commune_name': 'Changed'})['success'])
        self.assertFalse(self.project.commune_name)

    def test_native_fields_cannot_reassign_project(self):
        with patch.object(controllers, 'request', SimpleNamespace(env=self.env)), self.assertRaises(ValidationError):
            self.controller.submit_native_data(self.project.id, {'channel_id': self.course.id})

    def test_invalid_dates_and_nonfinite_amounts_are_rejected(self):
        for data in ({'start_date': '2026-02-30'}, {'total_amount_current_year': 'NaN'}, {'total_amount_current_year': 'Infinity'}, {'funding_source': 'unknown'}):
            with self.subTest(data=data), patch.object(controllers, 'request', SimpleNamespace(env=self.env)), self.assertRaises(ValidationError):
                self.controller.submit_native_data(self.project.id, data)

    def test_fields_must_belong_to_project_template(self):
        foreign_template = self.env['slide.project.form.template'].create({'name': 'Other template'})
        field = self.env['slide.project.form.field'].create({'name': 'Other field', 'template_id': foreign_template.id, 'field_type': 'char'})
        with patch.object(controllers, 'request', SimpleNamespace(env=self.env)), self.assertRaises(ValidationError):
            self.controller.submit_form_data(self.project.id, {str(field.id): 'Injected'})
        self.assertFalse(self.env['slide.project.form.value'].search([('project_id', '=', self.project.id)]))
