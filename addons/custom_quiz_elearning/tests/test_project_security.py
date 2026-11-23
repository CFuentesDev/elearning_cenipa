import io
import zipfile
from types import SimpleNamespace
from unittest.mock import patch
from odoo.tests import common, tagged
from odoo.exceptions import AccessError, ValidationError
from ..controllers import project_form_controller as controllers
from ..controllers import project_report_controller as report_controllers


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

    def test_project_viewer_is_read_only_and_can_access_read_endpoints(self):
        viewer_group = self.env.ref('custom_quiz_elearning.group_project_viewer')
        viewer = self.env['res.users'].create({
            'name': 'Project Viewer',
            'login': 'security-project-viewer',
            'groups_id': [(6, 0, [viewer_group.id])],
        })
        self.assertEqual(self.project.with_user(viewer).read(['name'])[0]['name'], 'Security test project')
        with self.assertRaises(AccessError):
            self.project.with_user(viewer).write({'commune_name': 'Blocked'})
        with self.assertRaises(AccessError):
            self.env['slide.project'].with_user(viewer).create({'name': 'Blocked', 'channel_id': self.course.id})
        with self.assertRaises(AccessError):
            self.project.with_user(viewer).unlink()

        fake = SimpleNamespace(env=self.env(user=viewer.id))
        with patch.object(controllers, 'request', fake):
            self.assertIn('participants', self.controller.get_native_data(self.project.id))
            self.assertFalse(self.controller.submit_native_data(self.project.id, {'commune_name': 'Blocked'})['success'])
            self.assertFalse(self.controller.submit_form_data(self.project.id, {})['success'])
            self.assertFalse(self.controller.submit_deliverable(self.project.id)['success'])

    def test_download_projects_zip_by_state_and_permissions(self):
        state = self.env['res.country.state'].search([('country_id.code', '=', 'VE')], limit=1)
        self.project.write({'state_id': state.id if state else False})
        viewer_group = self.env.ref('custom_quiz_elearning.group_project_viewer')
        viewer = self.env['res.users'].create({
            'name': 'ZIP Viewer',
            'login': 'security-zip-viewer',
            'groups_id': [(6, 0, [viewer_group.id])],
        })
        action = self.project.with_user(viewer).action_download_projects_zip_by_state()
        self.assertEqual(action['type'], 'ir.actions.act_url')
        self.assertIn(f'project_ids={self.project.id}', action['url'])

        captured = {}
        fake_request = SimpleNamespace(
            env=self.env(user=viewer.id),
            make_response=lambda data, headers=None: captured.update({'data': data, 'headers': headers}) or data,
        )
        report_ctrl = report_controllers.ProjectReportController()
        report_model = type(self.env['ir.actions.report'])
        with patch.object(report_controllers, 'request', fake_request), \
                patch.object(report_model, '_render_qweb_pdf', return_value=(b'%PDF-1.4\n', 'pdf')):
            report_ctrl.download_projects_zip_by_state(project_ids=str(self.project.id))

        with zipfile.ZipFile(io.BytesIO(captured['data']), 'r') as zf:
            names = zf.namelist()
            self.assertEqual(len(names), 1)
            expected_folder = state.name if state else 'Sin Estado'
            self.assertTrue(names[0].startswith(f'{expected_folder}/'))
            self.assertTrue(names[0].endswith(f'_{self.project.id}.pdf'))

        outsider = self.env['res.users'].create({
            'name': 'ZIP Outsider',
            'login': 'security-zip-outsider',
            'groups_id': [(6, 0, [self.env.ref('base.group_portal').id])],
        })
        fake_outsider = SimpleNamespace(env=self.env(user=outsider.id))
        with patch.object(report_controllers, 'request', fake_outsider), self.assertRaises(AccessError):
            report_ctrl.download_projects_zip_by_state(project_ids=str(self.project.id))
