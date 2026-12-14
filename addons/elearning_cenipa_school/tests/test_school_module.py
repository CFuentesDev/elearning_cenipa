# -*- coding: utf-8 -*-
import base64
from datetime import date, timedelta
from odoo.tests.common import TransactionCase, tagged
from odoo.exceptions import AccessError, ValidationError

SAMPLE_PNG_B64 = base64.b64encode(
    b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
    b'\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0'
    b'\x00\x00\x03\x01\x01\x00\xc9\xfe\x92\xef\x00\x00\x00\x00IEND\xaeB`\x82'
)


@tagged('post_install', '-at_install', 'elearning_cenipa_school')
class TestCenipaSchoolModule(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.ve = cls.env.ref('base.ve')
        cls.state_a = cls.env['res.country.state'].sudo().create({
            'name': 'Estado Prueba A', 'code': 'EPA', 'country_id': cls.ve.id,
        })
        cls.mun_a = cls.env['res.country.municipality'].sudo().create({
            'name': 'Municipio Prueba A', 'state_id': cls.state_a.id,
        })
        cls.par_a = cls.env['res.country.parish'].sudo().create({
            'name': 'Parroquia Prueba A', 'municipality_id': cls.mun_a.id,
        })

        cls.state_b = cls.env['res.country.state'].sudo().create({
            'name': 'Estado Prueba B', 'code': 'EPB', 'country_id': cls.ve.id,
        })
        cls.mun_b = cls.env['res.country.municipality'].sudo().create({
            'name': 'Municipio Prueba B', 'state_id': cls.state_b.id,
        })
        cls.par_b = cls.env['res.country.parish'].sudo().create({
            'name': 'Parroquia Prueba B', 'municipality_id': cls.mun_b.id,
        })

        grp_fac = cls.env.ref('elearning_cenipa_school.group_school_facilitator')
        grp_mgr = cls.env.ref('elearning_cenipa_school.group_school_manager')

        cls.manager = cls.env['res.users'].sudo().create({
            'name': 'Admin Escuelas',
            'login': 'admin_school_test@cenipa.local',
            'email': 'admin_school_test@cenipa.local',
            'groups_id': [(6, 0, [grp_mgr.id])],
        })
        cls.fac_a = cls.env['res.users'].sudo().create({
            'name': 'Facilitador A',
            'login': 'fac_a_test@cenipa.local',
            'email': 'fac_a_test@cenipa.local',
            'custom_state_id': cls.state_a.id,
            'groups_id': [(6, 0, [grp_fac.id])],
        })
        cls.fac_other = cls.env['res.users'].sudo().create({
            'name': 'Facilitador Otro',
            'login': 'fac_other_test@cenipa.local',
            'email': 'fac_other_test@cenipa.local',
            'custom_state_id': cls.state_a.id,
            'groups_id': [(6, 0, [grp_fac.id])],
        })

        cls.thematic_line = cls.env['cenipa.school.thematic.line'].sudo().create({
            'name': 'Acuicultura Escolar',
            'code': 'ACU-01',
            'topic_ids': [
                (0, 0, {'sequence': 10, 'name': 'Tema 1: Ecosistemas Acuáticos'}),
                (0, 0, {'sequence': 20, 'name': 'Tema 2: Calidad del Agua'}),
                (0, 0, {'sequence': 30, 'name': 'Tema 3: Alimentación de Peces'}),
                (0, 0, {'sequence': 40, 'name': 'Tema 4: Cosecha Escolar'}),
            ],
        })

    def test_01_register_school_wizard_and_dea_validation(self):
        """El asistente valida DEA de 10 caracteres y crea res.partner con type='school'."""
        Wizard = self.env['cenipa.school.register.wizard'].with_user(self.manager)
        bad_wiz = Wizard.create({
            'name': 'U.E. Inválida',
            'rif': 'J-12345678-9',
            'country_id': self.ve.id,
            'state_id': self.state_a.id,
            'municipality_id': self.mun_a.id,
            'parish_id': self.par_a.id,
            'school_circuit': 'Circuito 01',
            'dea_code': 'SHORT',
            'school_level_type': 'primary',
        })
        with self.assertRaises(ValidationError):
            bad_wiz.action_register_school()

        wiz = Wizard.create({
            'name': 'U.E.N. Bolívar Test',
            'rif': 'J-98765432-1',
            'country_id': self.ve.id,
            'state_id': self.state_a.id,
            'municipality_id': self.mun_a.id,
            'parish_id': self.par_a.id,
            'school_circuit': 'Circuito 01',
            'dea_code': 'OD12345678',
            'school_level_type': 'primary',
        })
        res = wiz.action_register_school()
        school = self.env['cenipa.school'].browse(res['res_id'])
        self.assertTrue(school.exists())
        self.assertEqual(school.partner_id.type, 'school')
        self.assertTrue(school.partner_id.is_company)
        self.assertTrue(school.is_unassigned)

    def test_02_facilitator_visibility_and_self_assign(self):
        """Facilitador ve escuelas sin asignar de su estado, puede autoasignarse y no ve otros estados."""
        SchoolAdmin = self.env['cenipa.school'].with_user(self.manager)
        school_unassigned_a = SchoolAdmin.create({
            'name': 'Escuela Libre A',
            'rif': 'J-11111111-1',
            'dea_code': 'DEA0000001',
            'school_circuit': 'C-1',
            'school_level_type': 'primary',
            'country_id': self.ve.id,
            'state_id': self.state_a.id,
            'municipality_id': self.mun_a.id,
            'parish_id': self.par_a.id,
        })
        school_assigned_other = SchoolAdmin.create({
            'name': 'Escuela Asignada Otro',
            'rif': 'J-22222222-2',
            'dea_code': 'DEA0000002',
            'school_circuit': 'C-2',
            'school_level_type': 'primary',
            'country_id': self.ve.id,
            'state_id': self.state_a.id,
            'municipality_id': self.mun_a.id,
            'parish_id': self.par_a.id,
            'facilitator_ids': [(6, 0, [self.fac_other.id])],
        })
        school_other_state = SchoolAdmin.create({
            'name': 'Escuela Estado B',
            'rif': 'J-33333333-3',
            'dea_code': 'DEA0000003',
            'school_circuit': 'C-3',
            'school_level_type': 'secondary',
            'country_id': self.ve.id,
            'state_id': self.state_b.id,
            'municipality_id': self.mun_b.id,
            'parish_id': self.par_b.id,
        })

        visible = self.env['cenipa.school'].with_user(self.fac_a).search([])
        self.assertIn(school_unassigned_a, visible)
        self.assertNotIn(school_assigned_other, visible)
        self.assertNotIn(school_other_state, visible)

        school_for_fac = school_unassigned_a.with_user(self.fac_a)
        self.assertTrue(school_for_fac.can_self_assign)
        school_for_fac.action_self_assign()
        self.assertIn(self.fac_a, school_unassigned_a.sudo().facilitator_ids)
        self.assertFalse(school_unassigned_a.sudo().is_unassigned)

        with self.assertRaises(AccessError):
            school_for_fac.write({'facilitator_ids': [(4, self.fac_other.id)]})

    def test_03_grades_sections_students_and_sequential_visits(self):
        """Grados filtrados por plantel, secciones, conteo por género y 4 visitas secuenciales."""
        school = self.env['cenipa.school'].with_user(self.manager).create({
            'name': 'Escuela Primaria Demo',
            'rif': 'J-44444444-4',
            'dea_code': 'DEA0000004',
            'school_circuit': 'C-4',
            'school_level_type': 'primary',
            'country_id': self.ve.id,
            'state_id': self.state_a.id,
            'municipality_id': self.mun_a.id,
            'parish_id': self.par_a.id,
            'facilitator_ids': [(6, 0, [self.fac_a.id])],
        })

        grade_2do = self.env.ref('elearning_cenipa_school.grade_catalog_primary_2')
        year_1ro = self.env.ref('elearning_cenipa_school.grade_catalog_secondary_1')
        GradeFac = self.env['cenipa.school.grade'].with_user(self.fac_a)

        # No permitir año de bachillerato en plantel solo primaria
        with self.assertRaises(ValidationError):
            GradeFac.create({
                'school_id': school.id,
                'grade_catalog_id': year_1ro.id,
                'section': 'A',
                'teacher_name': 'Prof. Prueba',
            })

        today = date.today()
        grade_a = GradeFac.create({
            'school_id': school.id,
            'grade_catalog_id': grade_2do.id,
            'section': 'A',
            'teacher_name': 'Prof. María Rojas',
            'thematic_line_id': self.thematic_line.id,
            'first_visit_date': today,
            'student_ids': [
                (0, 0, {'name': 'Juan Pérez', 'gender': 'male'}),
                (0, 0, {'name': 'Pedro Díaz', 'gender': 'male'}),
                (0, 0, {'name': 'Ana Gómez', 'gender': 'female'}),
            ],
        })
        grade_b = GradeFac.create({
            'school_id': school.id,
            'grade_catalog_id': grade_2do.id,
            'section': 'B',
            'teacher_name': 'Prof. Luis Silva',
        })
        self.assertEqual(grade_a.name, '2do Grado - Sección A')
        self.assertEqual(grade_b.name, '2do Grado - Sección B')
        self.assertEqual(grade_a.boys_count, 2)
        self.assertEqual(grade_a.girls_count, 1)
        self.assertEqual(grade_a.students_count, 3)

        # Debe crear 4 visitas pendientes y marcar grado/escuela en rojo
        self.assertEqual(len(grade_a.visit_ids), 4)
        self.assertEqual(grade_a.pending_visits_count, 4)
        self.assertTrue(grade_a.has_pending_visits)
        self.assertEqual(grade_a.next_visit_date, today)
        self.assertTrue(school.has_pending_visits)

        # Confirmar secuencialmente las 4 visitas con evidencia y próxima fecha
        ConfirmWiz = self.env['cenipa.school.visit.confirm.wizard'].with_user(self.fac_a)
        for idx in range(4):
            pending_visit = grade_a.visit_ids.filtered(lambda v: v.state == 'pending').sorted('sequence')[:1]
            ctx = pending_visit.action_open_confirm_wizard()['context']
            wiz_vals = {
                'visit_id': ctx['default_visit_id'],
                'next_visit_id': ctx['default_next_visit_id'],
                'execution_date': today + timedelta(days=idx * 7),
                'observations': f'Ejecutada visita {idx + 1}',
                'evidence_image': SAMPLE_PNG_B64,
            }
            if ctx['default_next_visit_id']:
                wiz_vals['next_visit_date'] = today + timedelta(days=(idx + 1) * 7)
            wiz = ConfirmWiz.create(wiz_vals)
            wiz.action_confirm_visit()

        self.assertEqual(grade_a.pending_visits_count, 0)
        self.assertFalse(grade_a.has_pending_visits)
        self.assertFalse(school.has_pending_visits)
        self.assertEqual(len(grade_a.visit_ids.mapped('evidence_ids')), 4)

    def test_04_facilitator_can_change_thematic_line_with_pending_visits(self):
        """Un facilitador puede cambiar la línea temática si aún no hay visitas confirmadas."""
        school = self.env['cenipa.school'].with_user(self.manager).create({
            'name': 'Escuela Cambio Línea',
            'rif': 'J-55555555-5',
            'dea_code': 'DEA0000005',
            'school_circuit': 'C-5',
            'school_level_type': 'primary',
            'country_id': self.ve.id,
            'state_id': self.state_a.id,
            'municipality_id': self.mun_a.id,
            'parish_id': self.par_a.id,
            'facilitator_ids': [(6, 0, [self.fac_a.id])],
        })
        other_line = self.env['cenipa.school.thematic.line'].sudo().create({
            'name': 'Pesca Responsable',
            'code': 'PES-02',
            'topic_ids': [
                (0, 0, {'sequence': 10, 'name': 'Tema A: Artes de Pesca'}),
                (0, 0, {'sequence': 20, 'name': 'Tema B: Veda y Conservación'}),
            ],
        })
        grade_1ro = self.env.ref('elearning_cenipa_school.grade_catalog_primary_1')
        grade = self.env['cenipa.school.grade'].with_user(self.fac_a).create({
            'school_id': school.id,
            'grade_catalog_id': grade_1ro.id,
            'section': 'A',
            'teacher_name': 'Prof. Carlos',
            'thematic_line_id': self.thematic_line.id,
        })
        self.assertEqual(len(grade.visit_ids), 4)

        grade.write({'thematic_line_id': other_line.id})
        self.assertEqual(len(grade.visit_ids), 2)
        self.assertEqual(grade.visit_ids.mapped('name'), ['Tema A: Artes de Pesca', 'Tema B: Veda y Conservación'])
