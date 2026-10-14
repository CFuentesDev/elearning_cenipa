# -*- coding: utf-8 -*-
import io
import zipfile
import base64
from types import SimpleNamespace
from unittest.mock import patch
from odoo.tests import common, tagged
from odoo import fields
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
