# -*- coding: utf-8 -*-
import io
import re
import base64
import logging
from odoo import models, fields, api, exceptions, _

_logger = logging.getLogger(__name__)

try:
    import xlwt
except ImportError:
    xlwt = None

NUMEROS_LETRAS = {
    0: 'CERO',
    1: 'UNO',
    2: 'DOS',
    3: 'TRES',
    4: 'CUATRO',
    5: 'CINCO',
    6: 'SEIS',
    7: 'SIETE',
    8: 'OCHO',
    9: 'NUEVE',
    10: 'DIEZ',
    11: 'ONCE',
    12: 'DOCE',
    13: 'TRECE',
    14: 'CATORCE',
    15: 'QUINCE',
    16: 'DIECISÉIS',
    17: 'DIECISIETE',
    18: 'DIECIOCHO',
    19: 'DIECINUEVE',
    20: 'VEINTE',
}


class SlideGradeActa(models.Model):
    _name = 'slide.grade.acta'
    _description = 'Acta Oficial de Calificaciones eLearning'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(
        string="Número de Acta",
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _('Nuevo'),
    )
    state = fields.Selection([
        ('draft', 'Borrador'),
        ('confirmed', 'Confirmada'),
        ('done', 'Emitida / Bloqueada'),
        ('cancel', 'Cancelada'),
    ], string="Estado", default='draft', readonly=True, tracking=True)

    # Selección de Curso y Clase (Requisito fundamental)
    channel_id = fields.Many2one(
        'slide.channel',
        string="Curso / Diplomado",
        required=True,
        tracking=True,
    )
    slide_id = fields.Many2one(
        'slide.slide',
        string="Clase / Unidad Curricular",
        required=True,
        domain="[('channel_id', '=', channel_id)]",
        tracking=True,
    )
    date = fields.Date(
        string="Fecha del Acta",
        default=fields.Date.context_today,
        required=True,
    )

    # Datos Institucionales (Valores predeterminados según formato oficial)
    institution = fields.Char(
        string="Institución",
        default="UNIVERSIDAD BOLIVARIANA DE VENEZUELA",
        required=True,
    )
    general_direction = fields.Char(
        string="Dirección General",
        default="Dirección General de Producción y Recreación de Saberes",
        required=True,
    )
    national_coordination = fields.Char(
        string="Coordinación Nacional",
        default="Coordinación Nacional de Estudios No Conducentes a Grado",
        required=True,
    )
    regional_coordination = fields.Char(
        string="Coordinación Regional",
        default="Coordinación de PyRS - Eje Geopolítico Regional Cacique Guaicaipuro",
        required=True,
    )
    program_name = fields.Char(
        string="Programa / Diplomado",
        default="Diplomado en Producción, Administración y Aprovechamiento de Productos y Subproductos Pesqueros y Acuícolas",
        required=True,
    )

    # Metadatos del Curso / Unidad Curricular
    teacher_id = fields.Many2one(
        'res.partner',
        string="Profesor (a) de la U.C.",
    )
    teacher_name = fields.Char(
        string="Nombre del Profesor (a)",
    )
    teacher_vat = fields.Char(
        string="C.I. del Profesor",
    )
    term = fields.Char(
        string="Tramo",
        default="Único",
    )
    hours = fields.Float(
        string="Nº de Horas",
        default=32.0,
    )
    cohort = fields.Char(
        string="Cohorte",
        default="I-2026",
    )
    venue = fields.Char(
        string="Sede",
        default="Caracas",
    )
    uc_type = fields.Selection([
        ('mandatory', 'Obligatoria'),
        ('specific', 'Espec.'),
        ('open', 'Abierta F.'),
    ], string="Tipo de Unidad Curricular", default='mandatory')
    credits = fields.Float(
        string="Unidades Crédito",
        default=2.0,
    )
    min_passing_grade = fields.Float(
        string="Nota Mínima Aprobatoria",
        default=10.0,
        help="Escala del 01 al 20: 10 puntos mínima para Diplomados; 14 puntos para Especialización, Maestría y Doctorado.",
    )

    # Datos de Autoridades y Firmas
    coordinator_name = fields.Char(
        string="Cargo Coordinación",
        default="Coordinador (a) Producción y Recreación de Saberes",
    )
    coordinator_eje = fields.Char(
        string="Eje Geopolítico",
        default="Eje Geopolítico Regional Cacique Guaicaipuro",
    )
    coordinator_person = fields.Char(
        string="Nombre del Coordinador (a)",
    )
    coordinator_vat = fields.Char(
        string="C.I. Coordinador (a)",
    )

    # Nota Legal
    legal_note = fields.Text(
        string="Nota Legal",
        default="NOTA: Según el Reglamento de Investigación y Estudios Avanzados, Art. 66, la escala de calificación por estudiante es del 01 al 20 puntos (ambos inclusive), siendo 10 puntos la mínima nota aprobatoria para Diplomados y 14 para Especialización, Maestría y Doctorado.",
    )

    # Líneas de Estudiantes
    line_ids = fields.One2many(
        'slide.grade.acta.line',
        'acta_id',
        string="Estudiantes y Calificaciones",
    )

    # Estadísticas Calculadas para el Resumen Oficial
    count_total = fields.Integer(
        string="Total Estudiantes",
        compute='_compute_statistics',
        store=True,
    )
    count_approved = fields.Integer(
        string="Nº Estudiantes Aprobados",
        compute='_compute_statistics',
        store=True,
    )
    count_failed = fields.Integer(
        string="Nº Estudiantes Reprobados",
        compute='_compute_statistics',
        store=True,
    )
    count_attendance_loss = fields.Integer(
        string="Nº U.C. Perdidas por Inasistencias",
        compute='_compute_statistics',
        store=True,
    )
    count_withdrawn = fields.Integer(
        string="Nº Estudiantes Retirados",
        compute='_compute_statistics',
        store=True,
    )

    # Exportación a Excel
    export_file = fields.Binary(
        string="Archivo Excel Generado",
        readonly=True,
        attachment=True,
    )
    export_filename = fields.Char(
        string="Nombre del Archivo",
        readonly=True,
    )

    @api.model
    def create(self, vals):
        if vals.get('name', _('Nuevo')) == _('Nuevo'):
            seq = self.env['ir.sequence'].next_by_code('slide.grade.acta') or _('Nuevo')
            vals['name'] = seq
        return super(SlideGradeActa, self).create(vals)

    @api.depends('line_ids.status')
    def _compute_statistics(self):
        for rec in self:
            rec.count_total = len(rec.line_ids)
            rec.count_approved = len(rec.line_ids.filtered(lambda l: l.status == 'approved'))
            rec.count_failed = len(rec.line_ids.filtered(lambda l: l.status == 'failed'))
            rec.count_attendance_loss = len(rec.line_ids.filtered(lambda l: l.status == 'attendance_loss'))
            rec.count_withdrawn = len(rec.line_ids.filtered(lambda l: l.status == 'withdrawn'))

    @api.onchange('channel_id')
    def _onchange_channel_id(self):
        if self.channel_id:
            self.program_name = self.channel_id.name
            if self.slide_id and self.slide_id.channel_id != self.channel_id:
                self.slide_id = False
            # Asignar profesor sugerido si el canal tiene responsable
            if self.channel_id.user_id:
                self.teacher_id = self.channel_id.user_id.partner_id
                self.teacher_name = self.channel_id.user_id.partner_id.name
                ci, _, _ = self._extract_partner_name_ci(self.channel_id.user_id.partner_id)
                self.teacher_vat = ci
            # Si el canal tiene horas académicas
            if hasattr(self.channel_id, 'academic_hours') and self.channel_id.academic_hours:
                self.hours = self.channel_id.academic_hours

    @api.onchange('slide_id')
    def _onchange_slide_id(self):
        if self.slide_id and self.slide_id.completion_time:
            self.hours = self.slide_id.completion_time

    @api.onchange('teacher_id')
    def _onchange_teacher_id(self):
        if self.teacher_id:
            self.teacher_name = self.teacher_id.name
            ci, _, _ = self._extract_partner_name_ci(self.teacher_id)
            self.teacher_vat = ci

    # --- Acciones de Estado ---
    def action_confirm(self):
        self.write({'state': 'confirmed'})

    def action_done(self):
        self.write({'state': 'done'})

    def action_draft(self):
        self.write({'state': 'draft'})

    def action_cancel(self):
        self.write({'state': 'cancel'})

    def action_view_students(self):
        self.ensure_one()
        return {
            'name': _('Estudiantes Inscritos (%s)') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'slide.grade.acta.line',
            'view_mode': 'tree',
            'domain': [('acta_id', '=', self.id)],
            'context': {'default_acta_id': self.id},
        }

    def action_view_approved(self):
        self.ensure_one()
        return {
            'name': _('Estudiantes Aprobados (%s)') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'slide.grade.acta.line',
            'view_mode': 'tree',
            'domain': [('acta_id', '=', self.id), ('status', '=', 'approved')],
            'context': {'default_acta_id': self.id, 'default_status': 'approved'},
        }

    def action_view_failed(self):
        self.ensure_one()
        return {
            'name': _('Estudiantes Reprobados (%s)') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'slide.grade.acta.line',
            'view_mode': 'tree',
            'domain': [('acta_id', '=', self.id), ('status', '=', 'failed')],
            'context': {'default_acta_id': self.id, 'default_status': 'failed'},
        }

    # --- Métodos de Utilidad ---
    @api.model
    def _convert_grade_to_words(self, grade_num):
        """Convierte una nota numérica (0-20) a palabras en español."""
        if grade_num is None:
            return ''
        try:
            val = round(float(grade_num), 2)
        except (ValueError, TypeError):
            return ''
        entero = int(val)
        decimal = int(round((val - entero) * 100))
        texto_entero = NUMEROS_LETRAS.get(entero, str(entero))
        if decimal > 0:
            return f"{texto_entero} CON {decimal:02d}/100"
        return texto_entero

    @api.model
    def _extract_partner_name_ci(self, partner):
        """Extrae Cédula, Apellidos y Nombres respetando modelos SAIME de CENIPA o estándar de Odoo."""
        ci = ''
        last_name = ''
        first_name = ''

        # 1. Cédula
        if hasattr(partner, 'cenipa_id_card') and partner.cenipa_id_card:
            prefix = getattr(partner, 'cenipa_id_card_prefix', '') or ''
            ci = f"{prefix}-{partner.cenipa_id_card}" if prefix else str(partner.cenipa_id_card)
        elif partner.vat:
            ci = partner.vat
        elif hasattr(partner, 'ref') and partner.ref:
            ci = partner.ref

        # 2. Apellidos y Nombres
        has_cenipa_names = (
            hasattr(partner, 'cenipa_last_name') and partner.cenipa_last_name
            or hasattr(partner, 'cenipa_first_name') and partner.cenipa_first_name
        )
        if has_cenipa_names:
            last_parts = [getattr(partner, 'cenipa_last_name', '') or '', getattr(partner, 'cenipa_second_last_name', '') or '']
            first_parts = [getattr(partner, 'cenipa_first_name', '') or '', getattr(partner, 'cenipa_middle_name', '') or '']
            last_name = " ".join([p.strip() for p in last_parts if p.strip()])
            first_name = " ".join([p.strip() for p in first_parts if p.strip()])

        if not last_name and not first_name:
            full_name = partner.name or ''
            parts = full_name.strip().split()
            if len(parts) >= 4:
                first_name = f"{parts[0]} {parts[1]}"
                last_name = " ".join(parts[2:])
            elif len(parts) == 3:
                first_name = parts[0]
                last_name = f"{parts[1]} {parts[2]}"
            elif len(parts) == 2:
                first_name = parts[0]
                last_name = parts[1]
            else:
                first_name = full_name
                last_name = ''

        return ci, last_name, first_name

    # --- Carga Automática de Estudiantes y Notas ---
    def action_load_students(self):
        """Busca a los estudiantes del curso/clase seleccionados, consulta sus calificaciones y puebla las líneas."""
        self.ensure_one()
        if not self.channel_id or not self.slide_id:
            raise exceptions.UserError(_("Debe seleccionar primero un Curso y una Clase / Unidad Curricular."))

        # 1. Obtener participantes inscritos en el canal
        channel_partners = self.env['slide.channel.partner'].sudo().search([
            ('channel_id', '=', self.channel_id.id)
        ])
        partners = channel_partners.mapped('partner_id')

        # Si no hay participantes por channel_partner, buscar por slide_partner
        if not partners:
            slide_partners = self.env['slide.slide.partner'].sudo().search([
                ('slide_id', '=', self.slide_id.id)
            ])
            partners = slide_partners.mapped('partner_id')

        if not partners:
            raise exceptions.UserError(_("No se encontraron estudiantes inscritos para este curso."))

        # 2. Consultar notas existentes
        grades_map = {}
        # Caso A: Modelo slide.quiz.grade de custom_quiz_elearning
        if 'slide.quiz.grade' in self.env:
            quiz_grades = self.env['slide.quiz.grade'].sudo().search([
                ('slide_id', '=', self.slide_id.id),
                ('partner_id', 'in', partners.ids),
            ])
            for qg in quiz_grades:
                grades_map[qg.partner_id.id] = qg.grade

        # Caso B: slide.slide.partner user_grade o survey
        slide_partner_records = self.env['slide.slide.partner'].sudo().search([
            ('slide_id', '=', self.slide_id.id),
            ('partner_id', 'in', partners.ids),
        ])
        for sp in slide_partner_records:
            if sp.partner_id.id not in grades_map:
                if hasattr(sp, 'user_grade') and sp.user_grade:
                    grades_map[sp.partner_id.id] = sp.user_grade

        # Caso C: Encuesta / Certificación de Survey si aplica
        if self.slide_id.survey_id and 'survey.user_input' in self.env:
            user_inputs = self.env['survey.user_input'].sudo().search([
                ('survey_id', '=', self.slide_id.survey_id.id),
                ('partner_id', 'in', partners.ids),
                ('state', '=', 'done'),
            ])
            for ui in user_inputs:
                if ui.partner_id.id not in grades_map:
                    # En survey el scoring suele ser 0-100%, convertir a base 20
                    grades_map[ui.partner_id.id] = round((ui.scoring_percentage or 0.0) * 0.20, 2)

        # 3. Construir líneas de calificaciones
        min_grade = self.min_passing_grade or 10.0
        lines_data = [(5, 0, 0)]  # Limpiar líneas existentes
        seq = 1

        # Ordenar estudiantes por apellidos y nombres alfabéticamente
        student_records = []
        for p in partners:
            ci, last_name, first_name = self._extract_partner_name_ci(p)
            student_records.append({
                'partner': p,
                'ci': ci,
                'last_name': last_name,
                'first_name': first_name,
            })
        student_records.sort(key=lambda s: (s['last_name'].lower(), s['first_name'].lower()))

        for item in student_records:
            p = item['partner']
            grade = grades_map.get(p.id, 0.0)
            words = self._convert_grade_to_words(grade)
            status = 'approved' if grade >= min_grade else 'failed'

            lines_data.append((0, 0, {
                'sequence': seq,
                'partner_id': p.id,
                'ci': item['ci'],
                'last_name': item['last_name'],
                'first_name': item['first_name'],
                'grade_num': grade,
                'grade_words': words,
                'status': status,
            }))
            seq += 1

        self.write({'line_ids': lines_data})
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Estudiantes Cargados'),
                'message': _('Se han cargado %s estudiantes con sus notas correspondientes.') % len(student_records),
                'sticky': False,
                'type': 'success',
            }
        }

    # --- Generación y Exportación de XLS ---
    def action_export_xls(self):
        """Genera el archivo .xls fiel a la plantilla institucional notasubvformato.xls y retorna la descarga."""
        self.ensure_one()
        if not xlwt:
            raise exceptions.UserError(_("La librería 'xlwt' no está instalada en el servidor. Requerida para exportar en formato .xls."))

        wb = xlwt.Workbook(encoding='utf-8')
        ws = wb.add_sheet('Hoja2')

        # Configurar anchos de columna exactos del formato original
        # Col 0 (Nº): 1609
        # Col 1 (C.I): 5632
        # Col 2 (Apellidos): 10057
        # Col 3 (Nombres): 11227
        # Col 4 (Nota Núm): 9179
        # Col 5 (Nota Letras): 10971
        col_widths = [1609, 5632, 10057, 11227, 9179, 10971]
        for idx, width in enumerate(col_widths):
            ws.col(idx).width = width

        # Definición de Estilos (Fuentes y Bordes exactos)
        font_c_gothic = 'Century Gothic'
        font_tahoma = 'Tahoma'
        font_calibri = 'Calibri'

        style_univ = xlwt.easyxf(
            f'font: name {font_c_gothic}, height 280, bold 1; align: horiz center, vert center;'
        )
        style_dir = xlwt.easyxf(
            f'font: name {font_c_gothic}, height 220, bold 0; align: horiz center, vert center;'
        )
        style_title = xlwt.easyxf(
            f'font: name {font_c_gothic}, height 320, bold 1; align: horiz center, vert center;'
        )
        style_meta_label = xlwt.easyxf(
            f'font: name {font_c_gothic}, height 240, bold 1; align: horiz left, vert center;'
        )
        style_meta_val = xlwt.easyxf(
            f'font: name {font_c_gothic}, height 240, bold 0; align: horiz left, vert center;'
        )

        # Encabezados de tabla
        style_th = xlwt.easyxf(
            f'font: name {font_tahoma}, height 220, bold 1; '
            'align: horiz center, vert center, wrap 1; '
            'borders: left thin, right thin, top medium, bottom thin;'
        )

        # Celdas de estudiantes
        style_td_center = xlwt.easyxf(
            f'font: name {font_tahoma}, height 220, bold 0; '
            'align: horiz center, vert center; '
            'borders: left thin, right thin, top thin, bottom thin;'
        )
        style_td_left = xlwt.easyxf(
            f'font: name {font_tahoma}, height 220, bold 0; '
            'align: horiz left, vert center; '
            'borders: left thin, right thin, top thin, bottom thin;'
        )

        # Resumen Oficial
        style_summary_label = xlwt.easyxf(
            f'font: name {font_c_gothic}, height 220, bold 1; '
            'align: horiz left, vert center; '
            'borders: left thin, right thin, top thin, bottom thin;'
        )
        style_summary_val = xlwt.easyxf(
            f'font: name {font_calibri}, height 240, bold 0; '
            'align: horiz center, vert center; '
            'borders: left thin, right thin, top thin, bottom thin;'
        )

        # Firmas
        style_sign_bold = xlwt.easyxf(
            f'font: name {font_c_gothic}, height 220, bold 1; align: horiz center, vert center;'
        )
        style_sign_norm = xlwt.easyxf(
            f'font: name {font_c_gothic}, height 200, bold 0; align: horiz center, vert center;'
        )

        # Nota Legal
        style_legal = xlwt.easyxf(
            f'font: name {font_c_gothic}, height 180, bold 1; '
            'align: horiz center, vert center, wrap 1;'
        )

        # 1. ENCABEZADO INSTITUCIONAL (Filas 0 a 5)
        ws.write_merge(0, 0, 2, 5, self.institution or '', style_univ)
        ws.write_merge(1, 1, 2, 5, self.general_direction or '', style_dir)
        ws.write_merge(2, 2, 2, 5, self.national_coordination or '', style_dir)
        ws.write_merge(3, 3, 2, 5, self.regional_coordination or '', style_dir)
        ws.write_merge(4, 4, 2, 5, self.program_name or '', style_dir)
        ws.write_merge(5, 5, 2, 5, 'ACTA DE CALIFICACIONES', style_title)

        # 2. METADATOS DEL CURSO Y PROFESOR (Filas 6 a 9)
        prof_text = f"PROFESOR (A): {self.teacher_name or self.teacher_id.name or ''}"
        prof_ci_text = f"C.I.: {self.teacher_vat or ''}"
        ws.write_merge(6, 6, 2, 3, prof_text, style_meta_label)
        ws.write_merge(6, 6, 4, 5, prof_ci_text, style_meta_label)

        uc_text = f"UNIDAD CURRICULAR: {self.slide_id.name or ''}"
        ws.write_merge(7, 7, 2, 5, uc_text, style_meta_label)

        tramo_text = f"TRAMO: {self.term or ''}"
        horas_text = f"No. de Horas: {int(self.hours) if self.hours.is_integer() else self.hours}"
        cohorte_text = f"COHORTE: {self.cohort or ''}"
        sede_text = f"Sede:  {self.venue or ''}"
        ws.write(8, 2, tramo_text, style_meta_label)
        ws.write(8, 3, horas_text, style_meta_label)
        ws.write(8, 4, cohorte_text, style_meta_label)
        ws.write(8, 5, sede_text, style_meta_label)

        # Tipo de Unidad Curricular
        tipo_label = "Obligatoria____ Espec. ___ Abierta F.____"
        if self.uc_type == 'mandatory':
            tipo_label = "Obligatoria_X__ Espec. ___ Abierta F.____"
        elif self.uc_type == 'specific':
            tipo_label = "Obligatoria____ Espec. _X_ Abierta F.____"
        elif self.uc_type == 'open':
            tipo_label = "Obligatoria____ Espec. ___ Abierta F._X__"
        tipo_uc_text = f"TIPO DE UNIDAD CURRICULAR:  {tipo_label}"
        uc_creditos_text = f"Unidades Crédito: {int(self.credits) if self.credits.is_integer() else self.credits}"
        ws.write_merge(9, 9, 2, 4, tipo_uc_text, style_meta_label)
        ws.write(9, 5, uc_creditos_text, style_meta_label)

        # 3. CABECERA DE TABLA DE ESTUDIANTES (Fila 11)
        headers = [
            'Nº',
            'C.I',
            'Apellidos',
            'Nombres',
            'Nota Definitiva (en números)',
            'Nota Definitiva (en letras)',
        ]
        ws.row(11).height_mismatch = True
        ws.row(11).height = 550
        for col_idx, h_text in enumerate(headers):
            ws.write(11, col_idx, h_text, style_th)

        # 4. CUERPO DE LA TABLA (A partir de la Fila 12)
        current_row = 12
        lines = self.line_ids.sorted(key=lambda l: (l.sequence, l.id))
        total_slots = max(len(lines), 19)  # Mantener al menos 19 filas como en el formato original

        for i in range(total_slots):
            r = current_row + i
            ws.row(r).height_mismatch = True
            ws.row(r).height = 360

            if i < len(lines):
                line = lines[i]
                ws.write(r, 0, float(line.sequence or (i + 1)), style_td_center)
                ws.write(r, 1, line.ci or '', style_td_center)
                ws.write(r, 2, line.last_name or '', style_td_left)
                ws.write(r, 3, line.first_name or '', style_td_left)
                grade_display = float(line.grade_num) if line.grade_num else (0.0 if line.status == 'failed' else '')
                ws.write(r, 4, grade_display, style_td_center)
                ws.write(r, 5, line.grade_words or '', style_td_center)
            else:
                # Fila en blanco numerada (estilo formato base)
                ws.write(r, 0, float(i + 1), style_td_center)
                ws.write(r, 1, '', style_td_center)
                ws.write(r, 2, '', style_td_left)
                ws.write(r, 3, '', style_td_left)
                ws.write(r, 4, '', style_td_center)
                ws.write(r, 5, '', style_td_center)

        current_row += total_slots

        # 5. RESUMEN OFICIAL (Aprobados, Reprobados, Inasistencias, Retirados)
        current_row += 1  # 1 fila vacía
        summary_items = [
            ('Nº DE ESTUDIANTES APROBADOS', float(self.count_approved)),
            ('Nº DE ESTUDIANTES REPROBADOS', float(self.count_failed)),
            ('Nº DE ESTUDIANTES CON U.C. PERDIDAS POR INASISTENCIAS', float(self.count_attendance_loss)),
            ('Nº de Estudiantes Retirados', float(self.count_withdrawn) if self.count_withdrawn else ' '),
        ]
        for label, val in summary_items:
            ws.row(current_row).height_mismatch = True
            ws.row(current_row).height = 400
            ws.write_merge(current_row, current_row, 1, 4, label, style_summary_label)
            ws.write(current_row, 5, val, style_summary_val)
            current_row += 1

        # 6. FIRMAS
        current_row += 5  # Espacio para firmas
        ws.write_merge(current_row, current_row, 2, 3, 'Profesor (a) de la U.C.', style_sign_bold)
        ws.write_merge(current_row, current_row, 4, 5, self.coordinator_name or 'Coordinador (a) Producción y Recreación de Saberes', style_sign_bold)
        current_row += 1

        prof_ci_line = f"C.I.  {self.teacher_vat or ''}"
        ws.write_merge(current_row, current_row, 2, 3, prof_ci_line, style_sign_norm)
        ws.write_merge(current_row, current_row, 4, 5, self.coordinator_eje or 'Eje Geopolítico Regional Cacique Guaicaipuro', style_sign_norm)
        current_row += 1

        coord_ci_line = f"C.I.: {self.coordinator_vat or ''}"
        ws.write_merge(current_row, current_row, 4, 5, coord_ci_line, style_sign_norm)
        current_row += 2

        fecha_str = self.date.strftime('%d/%m/%Y') if self.date else ''
        fecha_line = f"Fecha  : {fecha_str}"
        ws.write_merge(current_row, current_row, 4, 5, fecha_line, style_sign_norm)
        current_row += 2

        # 7. NOTA LEGAL
        ws.row(current_row).height_mismatch = True
        ws.row(current_row).height = 650
        ws.write_merge(current_row, current_row + 4, 0, 5, self.legal_note or '', style_legal)

        # Generar contenido binario
        fp = io.BytesIO()
        wb.save(fp)
        fp.seek(0)
        file_content = fp.getvalue()
        fp.close()

        # Limpiar nombre para el archivo
        clean_name = re.sub(r'[^a-zA-Z0-9_\-]', '_', self.name or 'Acta')
        clean_slide = re.sub(r'[^a-zA-Z0-9_\-]', '_', self.slide_id.name or 'Clase')[:25]
        filename = f"Acta_{clean_name}_{clean_slide}.xls"

        self.write({
            'export_file': base64.b64encode(file_content),
            'export_filename': filename,
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/?model=slide.grade.acta&id={self.id}&field=export_file&download=true&filename={filename}',
            'target': 'self',
        }
