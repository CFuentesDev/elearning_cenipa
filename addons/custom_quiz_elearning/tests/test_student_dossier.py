# -*- coding: utf-8 -*-
import io
import zipfile
import base64
from types import SimpleNamespace
from unittest.mock import patch
from odoo.tests import common, tagged
from odoo import fields, exceptions
from ..controllers import student_dossier_controller as dossier_ctrl


@tagged('post_install', '-at_install')
class StudentDossierTest(common.TransactionCase):
    def setUp(self):
        super().setUp()
        self.state = self.env['res.country.state'].create({
            'name': 'Miranda Test',
            'code': 'MIR_T',
            'country_id': self.env.ref('base.ve').id if self.env.ref('base.ve', raise_if_not_found=False) else self.env['res.country'].search([], limit=1).id
        })
        self.partner = self.env['res.partner'].create({
            'name': 'Carlos Perez',
            'cenipa_id_card': '12345678',
            'state_id': self.state.id,
        })
        self.course = self.env['slide.channel'].create({'name': 'Curso Piscicultura Test'})
        self.channel_partner = self.env['slide.channel.partner'].create({
            'channel_id': self.course.id,
            'partner_id': self.partner.id,
        })
        self.doc_type = self.env['cenipa.student.document.type'].create({
            'name': 'Cedula de Identidad',
            'code': 'CI_DOSSIER_TEST'
        })
        self.attachment = self.env['ir.attachment'].create({
            'name': 'cedula.pdf',
            'datas': base64.b64encode(b'%PDF-1.4 simulated pdf data').decode('ascii'),
            'res_model': 'cenipa.student.document',
            'res_id': 0,
        })
        self.doc = self.env['cenipa.student.document'].create({
            'partner_id': self.partner.id,
            'document_type_id': self.doc_type.id,
            'attachment_id': self.attachment.id,
        })
        self.controller = dossier_ctrl.StudentDossierController()

    def test_document_relational_fields_and_course_counts(self):
        # 1. Partner State and VAT
        self.assertEqual(self.doc.partner_state_id, self.state)
        self.assertEqual(self.doc.partner_vat, '12345678')
        self.assertIn(self.course, self.doc.channel_ids)

        # 2. Slide Channel Document Count
        self.course._compute_student_document_count()
        self.assertEqual(self.course.student_document_count, 1)

        # 3. Action view student dossiers
        action = self.course.action_view_student_dossiers()
        self.assertEqual(action['res_model'], 'cenipa.student.document')
        self.assertEqual(action['domain'][0][0], 'partner_id')
        self.assertIn(self.partner.id, action['domain'][0][2])

    def test_dossier_download_action_urls(self):
        # Action in student document
        doc_act = self.doc.action_download_student_dossier()
        self.assertIn('/web/student_documents/download_dossier', doc_act['url'])
        self.assertIn(f'partner_ids={self.partner.id}', doc_act['url'])

        # Action in channel partner
        cp_act = self.channel_partner.action_download_partner_dossier()
        self.assertIn('/web/student_documents/download_dossier', cp_act['url'])
        self.assertIn(f'channel_id={self.course.id}', cp_act['url'])

    def test_controller_generates_valid_zip_dossier(self):
        admin_user = self.env.ref('base.user_admin')
        fake_request = SimpleNamespace(
            env=self.env,
            make_response=lambda data, headers: (data, headers)
        )
        fake_request.env.user = admin_user

        with patch.object(dossier_ctrl, 'request', fake_request):
            download_func = getattr(self.controller.download_student_dossier, 'original_func', self.controller.download_student_dossier)
            data, headers = download_func(
                self.controller,
                partner_ids=str(self.partner.id),
                channel_id=str(self.course.id)
            )
            # Verify ZIP structure
            zip_file = zipfile.ZipFile(io.BytesIO(data), 'r')
            names = zip_file.namelist()
            self.assertEqual(len(names), 1)
            # Check filename inside ZIP
            self.assertTrue(names[0].endswith('.pdf'))
            self.assertIn('Carlos Perez', names[0])
            self.assertIn('12345678', names[0])

    def test_reject_button_opens_modal_and_catalog_reason_applies(self):
        # 1. Calling action_reject() from UI button (without reason) opens modal wizard
        act = self.doc.action_reject()
        self.assertEqual(act.get('type'), 'ir.actions.act_window')
        self.assertEqual(act.get('res_model'), 'cenipa.student.document.reject.wizard')
        self.assertEqual(act.get('target'), 'new')

        # 2. Create a catalog rejection reason and use the wizard
        reason_rec = self.env['cenipa.student.document.rejection.reason'].create({
            'name': 'Documento Ilegible Test',
            'code': 'ilegible_test',
            'description': 'La imagen de la cédula está borrosa, por favor suba una copia nítida.',
        })
        wiz = self.env['cenipa.student.document.reject.wizard'].with_context(act.get('context', {})).create({
            'rejection_reason_id': reason_rec.id,
        })
        wiz._onchange_rejection_reason_id()
        self.assertEqual(wiz.rejection_reason, reason_rec.description)

        wiz.action_confirm_reject()
        self.assertEqual(self.doc.state, 'rejected')
        self.assertEqual(self.doc.rejection_reason_id, reason_rec)
        self.assertEqual(self.doc.rejection_reason, reason_rec.description)
        self.assertTrue(self.doc.reviewed_by)
        self.assertTrue(self.doc.review_date)

        # 3. Approving resets rejection fields
        self.doc.action_approve()
        self.assertEqual(self.doc.state, 'approved')
        self.assertFalse(self.doc.rejection_reason)
        self.assertFalse(self.doc.rejection_reason_id)

    def test_reject_wizard_requires_non_empty_reason(self):
        wiz = self.env['cenipa.student.document.reject.wizard'].create({
            'document_ids': [(6, 0, [self.doc.id])],
            'rejection_reason': '   ',
        })
        with self.assertRaises(exceptions.UserError):
            wiz.action_confirm_reject()

