# -*- coding: utf-8 -*-
import io
import os
import re
import base64
import logging
from decimal import Decimal, ROUND_HALF_UP
from odoo import models, fields, api, exceptions, _

_logger = logging.getLogger(__name__)

try:
    import xlsxwriter
except ImportError:
    xlsxwriter = None

try:
    from PIL import Image
except ImportError:
    Image = None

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

    @api.model
    def _default_header_logo(self):
        img_dir = os.path.join(os.path.dirname(__file__), '..', 'static', 'src', 'img')
        for fname in ('logo_ubv.jpg', 'logo_ubv.png', 'logo_ubv.bmp'):
            fpath = os.path.join(img_dir, fname)
            if os.path.exists(fpath):
                with open(fpath, 'rb') as f:
                    return base64.b64encode(f.read())
        return False

    header_logo = fields.Image(
        string="Logo Institucional",
        max_width=512,
        max_height=512,
        default=_default_header_logo,
        help="Imagen que se mostrará en la esquina superior izquierda del acta exportada.",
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
            self.program_name = (self.channel_id.name or '').replace('\xa0', ' ').strip()
            if self.slide_id and self.slide_id.channel_id != self.channel_id:
                self.slide_id = False
            # Asignar profesor sugerido si el canal tiene responsable
            if self.channel_id.user_id:
                self.teacher_id = self.channel_id.user_id.partner_id
                self.teacher_name = self.channel_id.user_id.partner_id.name
                ci, _, _ = self._extract_partner_name_ci(self.channel_id.user_id.partner_id)
                self.teacher_vat = ci
            # Priorizar las horas académicas del curso sobre la duración individual de la diapositiva
            if hasattr(self.channel_id, 'academic_hours') and self.channel_id.academic_hours:
                self.hours = self.channel_id.academic_hours

    @api.onchange('slide_id')
    def _onchange_slide_id(self):
        if self.slide_id:
            channel_hours = getattr(self.channel_id, 'academic_hours', 0) if self.channel_id else 0
            if not channel_hours and not self.hours and self.slide_id.completion_time >= 1.0:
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
    def _round_grade(self, grade_num):
        """Redondea la calificación a entero: <= .49 hacia abajo y >= .50 hacia arriba (0-20)."""
        if grade_num in (None, False, ''):
            return 0
        try:
            rounded = int(Decimal(str(float(grade_num))).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
        except Exception:
            return 0
        return max(0, min(20, rounded))

    @api.model
    def _convert_grade_to_words(self, grade_num):
        """Convierte una nota numérica entera (0-20) a palabras en español."""
        if grade_num is None:
            return ''
        try:
            entero = self._round_grade(grade_num)
        except (ValueError, TypeError):
            return ''
        return NUMEROS_LETRAS.get(entero, str(entero))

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

    @api.model
    def _normalize_ci_key(self, ci):
        """Normaliza la cédula para deduplicar registros equivalentes (ej. 'V-30203222' y '30203222')."""
        if not ci:
            return ''
        clean = re.sub(r'[^0-9A-Za-z]', '', str(ci)).upper()
        core = re.sub(r'^[VEJ]', '', clean)
        return core if len(core) >= 5 and core.isdigit() else clean

    def _is_student_partner(self, partner):
        """Excluye al docente, responsable del curso y usuarios internos administrativos."""
        if not partner:
            return False
        if self.teacher_id and partner.id == self.teacher_id.id:
            return False
        if self.channel_id.user_id and partner.id == self.channel_id.user_id.partner_id.id:
            return False
        if partner.user_ids and any(not u.share for u in partner.user_ids):
            return False
        return True

    # --- Carga Automática de Estudiantes y Notas ---
    def action_load_students(self):
        """Busca a los estudiantes del curso/clase seleccionados, consulta sus calificaciones y puebla las líneas."""
        self.ensure_one()
        if not self.channel_id or not self.slide_id:
            raise exceptions.UserError(_("Debe seleccionar primero un Curso y una Clase / Unidad Curricular."))

        # 1. Obtener participantes inscritos en el canal (excluyendo docentes/internos)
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

        partners = partners.filtered(lambda p: self._is_student_partner(p))

        if not partners:
            raise exceptions.UserError(_("No se encontraron estudiantes inscritos para este curso."))

        # 2. Consultar notas existentes y registrar quién presentó evaluación
        grades_map = {}
        evaluated_partner_ids = set()

        # Caso A: Modelo slide.quiz.grade de custom_quiz_elearning
        if 'slide.quiz.grade' in self.env:
            quiz_grades = self.env['slide.quiz.grade'].sudo().search([
                ('slide_id', '=', self.slide_id.id),
                ('partner_id', 'in', partners.ids),
            ])
            for qg in quiz_grades:
                grades_map[qg.partner_id.id] = qg.grade
                evaluated_partner_ids.add(qg.partner_id.id)

        # Caso A2: Intentos de quiz (permite distinguir 0 evaluado vs sin presentar)
        if 'slide.quiz.attempt' in self.env:
            attempts = self.env['slide.quiz.attempt'].sudo().search([
                ('slide_id', '=', self.slide_id.id),
                ('partner_id', 'in', partners.ids),
            ])
            evaluated_partner_ids.update(attempts.mapped('partner_id').ids)

        # Caso B: slide.slide.partner user_grade o completado
        slide_partner_records = self.env['slide.slide.partner'].sudo().search([
            ('slide_id', '=', self.slide_id.id),
            ('partner_id', 'in', partners.ids),
        ])
        for sp in slide_partner_records:
            if sp.partner_id.id not in grades_map:
                if hasattr(sp, 'user_grade') and sp.user_grade:
                    grades_map[sp.partner_id.id] = sp.user_grade
                    evaluated_partner_ids.add(sp.partner_id.id)

        # Caso C: Encuesta / Certificación de Survey si aplica
        if self.slide_id.survey_id and 'survey.user_input' in self.env:
            user_inputs = self.env['survey.user_input'].sudo().search([
                ('survey_id', '=', self.slide_id.survey_id.id),
                ('partner_id', 'in', partners.ids),
                ('state', '=', 'done'),
            ])
            for ui in user_inputs:
                evaluated_partner_ids.add(ui.partner_id.id)
                if ui.partner_id.id not in grades_map:
                    # En survey el scoring suele ser 0-100%, convertir a base 20
                    grades_map[ui.partner_id.id] = round((ui.scoring_percentage or 0.0) * 0.20, 2)

        # 3. Construir y deduplicar líneas de calificaciones por C.I. normalizada
        min_grade = self.min_passing_grade or 10.0
        lines_data = [(5, 0, 0)]  # Limpiar líneas existentes
        dedup_by_ci = {}
        no_ci_records = []

        for p in partners:
            grade = grades_map.get(p.id, 0.0)
            is_evaluated = p.id in evaluated_partner_ids
            # Omitir participantes que no presentaron ninguna evaluación (cero por inasistencias)
            if not is_evaluated and grade == 0.0:
                continue

            ci, last_name, first_name = self._extract_partner_name_ci(p)
            item = {
                'partner': p,
                'ci': ci,
                'last_name': last_name,
                'first_name': first_name,
                'grade': grade,
                'is_evaluated': is_evaluated,
            }
            ci_key = self._normalize_ci_key(ci)
            if not ci_key:
                no_ci_records.append(item)
            else:
                prev = dedup_by_ci.get(ci_key)
                if not prev:
                    dedup_by_ci[ci_key] = item
                else:
                    # Conservar el registro evaluado o con mejor calificación / datos más completos
                    prev_score = (1 if prev['is_evaluated'] else 0, prev['grade'], len(prev['last_name']), len(prev['ci']))
                    curr_score = (1 if is_evaluated else 0, grade, len(last_name), len(ci))
                    if curr_score > prev_score:
                        dedup_by_ci[ci_key] = item

        student_records = list(dedup_by_ci.values()) + no_ci_records
        if not student_records:
            raise exceptions.UserError(_("No se encontraron participantes con evaluaciones presentadas para esta clase."))
        student_records.sort(key=lambda s: (s['last_name'].lower(), s['first_name'].lower()))

        seq = 1
        for item in student_records:
            p = item['partner']
            grade = self._round_grade(item['grade'])
            words = self._convert_grade_to_words(grade)
            status = 'approved' if grade >= min_grade else 'failed'

            lines_data.append((0, 0, {
                'sequence': seq,
                'partner_id': p.id,
                'ci': item['ci'],
                'last_name': item['last_name'] or '-',
                'first_name': item['first_name'] or '-',
                'grade_num': float(grade),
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

    # --- Helper de Imagen para Excel ---
    @api.model
    def _prepare_excel_png_bytes(self, raw_bytes, max_width, max_height):
        """Normaliza una imagen a PNG con DPI=96 respetando su relación de aspecto."""
        if not raw_bytes:
            return None, 0, 0
        if not Image:
            return io.BytesIO(raw_bytes), max_width, max_height
        try:
            im = Image.open(io.BytesIO(raw_bytes))
            if im.mode in ('RGBA', 'LA') or (im.mode == 'P' and 'transparency' in im.info):
                bg = Image.new('RGB', im.size, (255, 255, 255))
                im_rgba = im.convert('RGBA')
                bg.paste(im_rgba, mask=im_rgba.split()[3])
                im = bg
            elif im.mode != 'RGB':
                im = im.convert('RGB')
            resample = getattr(Image, 'Resampling', Image).LANCZOS
            im.thumbnail((max_width, max_height), resample)
            out = io.BytesIO()
            im.save(out, format='PNG', dpi=(96, 96))
            out.seek(0)
            return out, im.width, im.height
        except Exception as exc:
            _logger.warning("No se pudo procesar imagen para el acta Excel: %s", exc)
            return None, 0, 0

    # --- Generación y Exportación de Excel (.xlsx) ---
    def action_export_xls(self):
        """Genera el archivo Excel (.xlsx) fiel a la plantilla institucional UBV con logos e imágenes compatibles."""
        self.ensure_one()
        if not xlsxwriter:
            raise exceptions.UserError(_("La librería 'xlsxwriter' no está instalada en el servidor."))

        def _clean_text(val):
            return (val or '').replace('\xa0', ' ').strip()

        fp = io.BytesIO()
        wb = xlsxwriter.Workbook(fp, {'in_memory': True})
        ws = wb.add_worksheet('Hoja2')

        # Configuración de impresión fiel al formato UBV (Carta, vertical, ajustar al ancho)
        ws.set_paper(1)  # US Letter (Carta)
        ws.set_portrait()
        ws.fit_to_pages(1, 0)

        # Anchos de columna exactos del formato UBV
        col_widths = [6.28, 21.99, 39.28, 43.85, 35.85, 42.85]
        for idx, width in enumerate(col_widths):
            ws.set_column(idx, idx, width)

        # Estilos (Fuentes, bordes y alineaciones)
        font_cg = 'Century Gothic'
        font_th = 'Tahoma'
        font_cal = 'Calibri'

        fmt_univ = wb.add_format({
            'font_name': font_cg, 'font_size': 14, 'bold': True,
            'align': 'center', 'valign': 'vcenter',
            'top': 1, 'left': 1, 'right': 1,
        })
        fmt_dir = wb.add_format({
            'font_name': font_cg, 'font_size': 11, 'bold': False,
            'align': 'center', 'valign': 'vcenter',
            'left': 1, 'right': 1,
        })
        fmt_title = wb.add_format({
            'font_name': font_cg, 'font_size': 16, 'bold': True,
            'align': 'center', 'valign': 'vcenter',
            'left': 1, 'right': 1, 'bottom': 1,
        })
        fmt_meta = wb.add_format({
            'font_name': font_cg, 'font_size': 12, 'bold': True,
            'align': 'left', 'valign': 'vcenter', 'text_wrap': True,
            'border': 1,
        })
        fmt_logo_box = wb.add_format({
            'border': 1, 'align': 'center', 'valign': 'vcenter',
        })
        fmt_blank = wb.add_format({})

        fmt_th = wb.add_format({
            'font_name': font_th, 'font_size': 11, 'bold': True,
            'align': 'center', 'valign': 'vcenter', 'text_wrap': True,
            'bg_color': '#DCE6F1',
            'left': 1, 'right': 1, 'top': 2, 'bottom': 1,
        })
        fmt_td_center = wb.add_format({
            'font_name': font_th, 'font_size': 11, 'bold': False,
            'align': 'center', 'valign': 'vcenter',
            'border': 1,
        })
        fmt_td_int = wb.add_format({
            'font_name': font_th, 'font_size': 11, 'bold': False,
            'align': 'center', 'valign': 'vcenter',
            'num_format': '0',
            'border': 1,
        })
        fmt_td_left = wb.add_format({
            'font_name': font_th, 'font_size': 11, 'bold': False,
            'align': 'left', 'valign': 'vcenter',
            'border': 1,
        })
        fmt_summary_label = wb.add_format({
            'font_name': font_cg, 'font_size': 11, 'bold': True,
            'align': 'left', 'valign': 'vcenter',
            'border': 1,
        })
        fmt_summary_val = wb.add_format({
            'font_name': font_cal, 'font_size': 12, 'bold': False,
            'align': 'center', 'valign': 'vcenter',
            'num_format': '0',
            'border': 1,
        })
        fmt_sign_bold = wb.add_format({
            'font_name': font_cg, 'font_size': 11, 'bold': True,
            'align': 'center', 'valign': 'vcenter',
        })
        fmt_sign_norm = wb.add_format({
            'font_name': font_cg, 'font_size': 10, 'bold': False,
            'align': 'center', 'valign': 'vcenter',
        })
        fmt_legal = wb.add_format({
            'font_name': font_cg, 'font_size': 9, 'bold': True,
            'align': 'center', 'valign': 'vcenter', 'text_wrap': True,
        })

        # Alturas de filas del encabezado (en puntos)
        header_row_heights = {
            0: 18.0, 1: 18.6, 2: 18.6, 3: 19.15, 4: 20.45, 5: 24.0,
            6: 18.0, 7: 18.0, 8: 19.0, 9: 44.25, 10: 12.0,
        }
        for r_idx, h_val in header_row_heights.items():
            ws.set_row(r_idx, h_val)

        # Área combinada para logo institucional (A1:B10) y separador (A11:F11)
        ws.merge_range(0, 0, 9, 1, '', fmt_logo_box)
        ws.merge_range(10, 0, 10, 5, '', fmt_blank)

        # Logo superior izquierdo dinámico (desde header_logo o fallback estático)
        img_dir = os.path.join(os.path.dirname(__file__), '..', 'static', 'src', 'img')
        raw_logo = None
        if self.header_logo:
            raw_logo = base64.b64decode(self.header_logo)
        else:
            for fname in ('logo_ubv.jpg', 'logo_ubv.png', 'logo_ubv.bmp'):
                fpath = os.path.join(img_dir, fname)
                if os.path.exists(fpath):
                    with open(fpath, 'rb') as f:
                        raw_logo = f.read()
                    break

        if raw_logo:
            logo_buf, logo_w, logo_h = self._prepare_excel_png_bytes(raw_logo, 175, 175)
            if logo_buf:
                # Centrar dentro de A1:B10 (~208 px ancho x ~282 px alto)
                x_off = max(8, (208 - logo_w) // 2)
                y_off = max(8, (282 - logo_h) // 2)
                ws.insert_image(0, 0, 'logo_institucional.png', {
                    'image_data': logo_buf,
                    'x_offset': x_off,
                    'y_offset': y_off,
                    'object_position': 1,
                })

        # 1. ENCABEZADO INSTITUCIONAL (Filas 0 a 5)
        ws.merge_range(0, 2, 0, 5, _clean_text(self.institution), fmt_univ)
        ws.merge_range(1, 2, 1, 5, _clean_text(self.general_direction), fmt_dir)
        ws.merge_range(2, 2, 2, 5, _clean_text(self.national_coordination), fmt_dir)
        ws.merge_range(3, 2, 3, 5, _clean_text(self.regional_coordination), fmt_dir)
        ws.merge_range(4, 2, 4, 5, _clean_text(self.program_name), fmt_dir)
        ws.merge_range(5, 2, 5, 5, 'ACTA DE CALIFICACIONES', fmt_title)

        # 2. METADATOS DEL CURSO Y PROFESOR (Filas 6 a 9)
        prof_text = f"PROFESOR (A): {_clean_text(self.teacher_name or self.teacher_id.name)}"
        prof_ci_text = f"C.I.: {_clean_text(self.teacher_vat)}"
        ws.merge_range(6, 2, 6, 3, prof_text, fmt_meta)
        ws.merge_range(6, 4, 6, 5, prof_ci_text, fmt_meta)

        uc_text = f"UNIDAD CURRICULAR: {_clean_text(self.slide_id.name)}"
        ws.merge_range(7, 2, 7, 5, uc_text, fmt_meta)

        tramo_text = f"TRAMO: {_clean_text(self.term)}"
        horas_text = f"No. de Horas: {int(self.hours) if self.hours.is_integer() else self.hours}"
        cohorte_text = f"COHORTE: {_clean_text(self.cohort)}"
        sede_text = f"Sede:  {_clean_text(self.venue)}"
        ws.write(8, 2, tramo_text, fmt_meta)
        ws.write(8, 3, horas_text, fmt_meta)
        ws.write(8, 4, cohorte_text, fmt_meta)
        ws.write(8, 5, sede_text, fmt_meta)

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
        ws.merge_range(9, 2, 9, 4, tipo_uc_text, fmt_meta)
        ws.write(9, 5, uc_creditos_text, fmt_meta)

        # 3. CABECERA DE TABLA DE ESTUDIANTES (Fila 11)
        headers = [
            'Nº',
            'C.I',
            'Apellidos',
            'Nombres',
            'Nota Definitiva (en números)',
            'Nota Definitiva (en letras)',
        ]
        ws.set_row(11, 28.0)
        for col_idx, h_text in enumerate(headers):
            ws.write(11, col_idx, h_text, fmt_th)

        # 4. CUERPO DE LA TABLA (A partir de la Fila 12)
        current_row = 12
        lines = self.line_ids.sorted(key=lambda l: (l.sequence, l.id))
        total_slots = max(len(lines), 19)

        for i in range(total_slots):
            r = current_row + i
            ws.set_row(r, 24.0)

            if i < len(lines):
                line = lines[i]
                ws.write(r, 0, int(line.sequence or (i + 1)), fmt_td_int)
                ws.write(r, 1, line.ci or '', fmt_td_center)
                ws.write(r, 2, line.last_name or '', fmt_td_left)
                ws.write(r, 3, line.first_name or '', fmt_td_left)

                rounded_grade = self._round_grade(line.grade_num)
                if line.status in ('attendance_loss', 'withdrawn') and rounded_grade == 0:
                    ws.write(r, 4, '', fmt_td_center)
                    ws.write(r, 5, '', fmt_td_center)
                else:
                    ws.write(r, 4, int(rounded_grade), fmt_td_int)
                    words_display = self._convert_grade_to_words(rounded_grade)
                    ws.write(r, 5, words_display, fmt_td_center)
            else:
                ws.write(r, 0, int(i + 1), fmt_td_int)
                ws.write(r, 1, '', fmt_td_center)
                ws.write(r, 2, '', fmt_td_left)
                ws.write(r, 3, '', fmt_td_left)
                ws.write(r, 4, '', fmt_td_center)
                ws.write(r, 5, '', fmt_td_center)

        current_row += total_slots

        # 5. RESUMEN OFICIAL
        current_row += 1
        summary_items = [
            ('Nº DE ESTUDIANTES APROBADOS', int(self.count_approved)),
            ('Nº DE ESTUDIANTES REPROBADOS', int(self.count_failed)),
            ('Nº DE ESTUDIANTES CON U.C. PERDIDAS POR INASISTENCIAS', int(self.count_attendance_loss)),
            ('Nº de Estudiantes Retirados', int(self.count_withdrawn) if self.count_withdrawn else ' '),
        ]
        for label, val in summary_items:
            ws.set_row(current_row, 20.0)
            ws.merge_range(current_row, 1, current_row, 4, label, fmt_summary_label)
            ws.write(current_row, 5, val, fmt_summary_val if isinstance(val, int) else fmt_td_center)
            current_row += 1

        # 6. FIRMAS
        current_row += 5
        ws.merge_range(current_row, 2, current_row, 3, 'Profesor (a) de la U.C.', fmt_sign_bold)
        ws.merge_range(current_row, 4, current_row, 5, _clean_text(self.coordinator_name) or 'Coordinador (a) Producción y Recreación de Saberes', fmt_sign_bold)
        current_row += 1

        prof_name_line = _clean_text(self.teacher_name or self.teacher_id.name)
        coord_person_line = _clean_text(self.coordinator_person)
        if prof_name_line or coord_person_line:
            ws.merge_range(current_row, 2, current_row, 3, prof_name_line, fmt_sign_norm)
            ws.merge_range(current_row, 4, current_row, 5, coord_person_line, fmt_sign_norm)
            current_row += 1

        prof_ci_line = f"C.I.  {_clean_text(self.teacher_vat)}"
        ws.merge_range(current_row, 2, current_row, 3, prof_ci_line, fmt_sign_norm)
        ws.merge_range(current_row, 4, current_row, 5, _clean_text(self.coordinator_eje) or 'Eje Geopolítico Regional Cacique Guaicaipuro', fmt_sign_norm)
        current_row += 1

        coord_ci_line = f"C.I.: {_clean_text(self.coordinator_vat)}"
        ws.merge_range(current_row, 4, current_row, 5, coord_ci_line, fmt_sign_norm)
        current_row += 2

        fecha_str = self.date.strftime('%d/%m/%Y') if self.date else ''
        fecha_line = f"Fecha  : {fecha_str}"
        ws.merge_range(current_row, 4, current_row, 5, fecha_line, fmt_sign_norm)
        current_row += 2

        # 7. NOTA LEGAL Y CINTILLO INFERIOR
        ws.set_row(current_row, 42.75)
        ws.merge_range(current_row, 0, current_row, 5, _clean_text(self.legal_note), fmt_legal)

        cintillo_path = None
        for fname in ('cintillo_pie.png', 'cintillo_pie.bmp'):
            fpath = os.path.join(img_dir, fname)
            if os.path.exists(fpath):
                cintillo_path = fpath
                break

        if cintillo_path:
            footer_row = current_row + 1
            for r_off in range(4):
                ws.set_row(footer_row + r_off, 16.0)
            ws.merge_range(footer_row, 0, footer_row + 3, 5, '', fmt_blank)
            with open(cintillo_path, 'rb') as f:
                cintillo_buf, _, _ = self._prepare_excel_png_bytes(f.read(), 1240, 65)
            if cintillo_buf:
                ws.insert_image(footer_row, 0, 'cintillo_pie.png', {
                    'image_data': cintillo_buf,
                    'x_offset': 15,
                    'y_offset': 6,
                    'object_position': 1,
                })

        wb.close()
        fp.seek(0)
        file_content = fp.getvalue()
        fp.close()

        # Limpiar nombre para el archivo
        clean_name = re.sub(r'[^a-zA-Z0-9_\-]', '_', self.name or 'Acta')
        clean_slide = re.sub(r'[^a-zA-Z0-9_\-]', '_', self.slide_id.name or 'Clase')[:25]
        filename = f"Acta_{clean_name}_{clean_slide}.xlsx"

        self.write({
            'export_file': base64.b64encode(file_content),
            'export_filename': filename,
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/?model=slide.grade.acta&id={self.id}&field=export_file&download=true&filename={filename}',
            'target': 'self',
        }
