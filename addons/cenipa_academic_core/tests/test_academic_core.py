# -*- coding: utf-8 -*-
from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import common, tagged


@tagged('post_install', '-at_install')
class AcademicCoreTest(common.TransactionCase):
    def setUp(self):
        super().setUp()
        self.campus = self.env['academic.campus'].create({'name': 'Sede Caracas', 'code': 'CCS'})
        self.faculty = self.env['academic.faculty'].create({
            'name': 'Escuela de Acuicultura',
            'code': 'ACUI',
            'campus_ids': [Command.set([self.campus.id])],
        })
        self.level = self.env.ref('cenipa_academic_core.level_diplomado')
        self.scale = self.env.ref('cenipa_academic_core.scale_ve_0_20_min10')
        self.program = self.env['academic.program'].create({
            'code': 'DIP-ACU-01',
            'name': 'Diplomado en Acuicultura Sostenible',
            'faculty_id': self.faculty.id,
            'level_id': self.level.id,
            'grading_scale_id': self.scale.id,
            'min_passing_grade': 10.0,
            'total_required_credits': 6,
        })
        self.subj_1 = self.env['academic.subject'].create({
            'code': 'ACU-101',
            'name': 'Biología Pesquera',
            'credits': 3,
            'theory_hours': 24.0,
            'practice_hours': 16.0,
        })
        self.subj_2 = self.env['academic.subject'].create({
            'code': 'ACU-201',
            'name': 'Cultivo de Especies Marinas',
            'credits': 3,
            'theory_hours': 16.0,
            'practice_hours': 32.0,
        })

    def test_subject_hours_and_curriculum_activation(self):
        self.assertEqual(self.subj_1.total_hours, 40.0)
        curriculum = self.env['academic.curriculum'].create({
            'name': 'Pensum 2026',
            'code': 'DIP-ACU-01-V1',
            'program_id': self.program.id,
            'version': '1.0',
        })
        line_1 = self.env['academic.curriculum.line'].create({
            'curriculum_id': curriculum.id,
            'subject_id': self.subj_1.id,
            'term_number': 1,
        })
        self.env['academic.curriculum.line'].create({
            'curriculum_id': curriculum.id,
            'subject_id': self.subj_2.id,
            'term_number': 2,
            'prerequisite_ids': [Command.set([line_1.id])],
        })
        curriculum.action_activate()
        self.assertEqual(curriculum.state, 'active')
        self.assertEqual(curriculum.total_credits, 6)
        self.assertEqual(curriculum.total_subjects, 2)
        self.assertEqual(self.program.active_curriculum_id, curriculum)

    def test_prerequisite_cannot_be_in_same_or_later_term(self):
        curriculum = self.env['academic.curriculum'].create({
            'name': 'Pensum Inválido',
            'code': 'DIP-ACU-INV',
            'program_id': self.program.id,
        })
        line_1 = self.env['academic.curriculum.line'].create({
            'curriculum_id': curriculum.id,
            'subject_id': self.subj_1.id,
            'term_number': 2,
        })
        with self.assertRaises(ValidationError):
            self.env['academic.curriculum.line'].create({
                'curriculum_id': curriculum.id,
                'subject_id': self.subj_2.id,
                'term_number': 1,
                'prerequisite_ids': [Command.set([line_1.id])],
            })

    def test_equivalence_rejects_self_reference(self):
        with self.assertRaises(ValidationError):
            self.env['academic.subject.equivalence'].create({
                'subject_id': self.subj_1.id,
                'equivalent_subject_id': self.subj_1.id,
            })

