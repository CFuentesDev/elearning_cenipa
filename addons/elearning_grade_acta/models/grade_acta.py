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
        default=16.0,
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
        default=0.0,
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
    def _format_ci_dots(self, ci):
        """Formatea la cédula sin prefijo (ej. V-) y con separador de miles por punto (ej. 31.191.353)."""
        if not ci:
            return ''
        text = str(ci).strip()
        # Quitar prefijos comunes de nacionalidad/documento (V-, E-, J-, P-, etc.)
        no_prefix = re.sub(r'^[VEJPvejp][-\s]*', '', text)
        clean_digits = re.sub(r'[\s.]', '', no_prefix)
        if clean_digits.isdigit():
            return f"{int(clean_digits):,}".replace(',', '.')
        return no_prefix or text

    @api.model
    def _get_partner_state(self, partner):
        """Obtiene el estado (res.country.state) del participante desde web_drivers o campos estándar."""
        if not partner:
            return self.env['res.country.state']
        if hasattr(partner, 'user_state_id') and partner.user_state_id:
            return partner.user_state_id
        if partner.state_id:
            return partner.state_id
        for u in partner.user_ids:
            if hasattr(u, 'custom_state_id') and u.custom_state_id:
                return u.custom_state_id
        return self.env['res.country.state']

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
            state_rec = self._get_partner_state(p)

            lines_data.append((0, 0, {
                'sequence': seq,
                'partner_id': p.id,
                'state_id': state_rec.id if state_rec else False,
                'ci': self._format_ci_dots(item['ci']),
                'last_name': (item['last_name'] or '-').strip().upper(),
                'first_name': (item['first_name'] or '-').strip().upper(),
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

    @api.model
    def _sanitize_sheet_name(self, name, used_names):
        """Sanitiza y recorta el nombre de la pestaña Excel (máx. 31 caracteres, sin caracteres prohibidos)."""
        clean = re.sub(r'[:\\/?*\[\]]', ' ', (name or 'Hoja')).strip()
        clean = re.sub(r'\s+', ' ', clean) or 'Hoja'
        candidate = clean[:31]
        idx = 2
        while candidate.lower() in used_names:
            suffix = f" ({idx})"
            candidate = f"{clean[:31 - len(suffix)]}{suffix}"
            idx += 1
        used_names.add(candidate.lower())
        return candidate

    def _write_acta_worksheet(self, ws, lines, formats, logo_png_data, cintillo_png_data, clean_text):
        """Escribe una hoja completa del acta UBV con los estudiantes indicados."""
        # Configuración de impresión fiel al formato UBV (Carta, vertical, ajustar al ancho)
        ws.set_paper(1)  # US Letter (Carta)
        ws.set_portrait()
        ws.fit_to_pages(1, 0)

        # Anchos de columna exactos del formato UBV
        col_widths = [6.28, 21.99, 39.28, 43.85, 35.85, 42.85]
        for idx, width in enumerate(col_widths):
            ws.set_column(idx, idx, width)

        # Alturas de filas del encabezado (en puntos)
        header_row_heights = {
            0: 18.0, 1: 18.6, 2: 18.6, 3: 19.15, 4: 20.45, 5: 24.0,
            6: 18.0, 7: 18.0, 8: 19.0, 9: 44.25, 10: 12.0,
        }
        for r_idx, h_val in header_row_heights.items():
            ws.set_row(r_idx, h_val)

        # Área combinada para logo institucional (A1:B10) y separador (A11:F11)
        ws.merge_range(0, 0, 9, 1, '', formats['logo_box'])
        ws.merge_range(10, 0, 10, 5, '', formats['blank'])

        if logo_png_data:
            logo_bytes, logo_w, logo_h = logo_png_data
            x_off = max(8, (208 - logo_w) // 2)
            y_off = max(8, (282 - logo_h) // 2)
            ws.insert_image(0, 0, 'logo_institucional.png', {
                'image_data': io.BytesIO(logo_bytes),
                'x_offset': x_off,
                'y_offset': y_off,
                'object_position': 1,
            })

        # 1. ENCABEZADO INSTITUCIONAL (Filas 0 a 5)
        ws.merge_range(0, 2, 0, 5, clean_text(self.institution), formats['univ'])
        ws.merge_range(1, 2, 1, 5, clean_text(self.general_direction), formats['dir'])
        ws.merge_range(2, 2, 2, 5, clean_text(self.national_coordination), formats['dir'])
        ws.merge_range(3, 2, 3, 5, clean_text(self.regional_coordination), formats['dir'])
        ws.merge_range(4, 2, 4, 5, clean_text(self.program_name), formats['dir'])
        ws.merge_range(5, 2, 5, 5, 'ACTA DE CALIFICACIONES', formats['title'])

        # 2. METADATOS DEL CURSO Y PROFESOR (Filas 6 a 9)
        prof_text = f"PROFESOR (A): {clean_text(self.teacher_name or self.teacher_id.name)}"
        prof_ci_text = f"C.I.: {clean_text(self.teacher_vat)}"
        ws.merge_range(6, 2, 6, 3, prof_text, formats['meta'])
        ws.merge_range(6, 4, 6, 5, prof_ci_text, formats['meta'])

        uc_text = f"UNIDAD CURRICULAR: {clean_text(self.slide_id.name)}"
        ws.merge_range(7, 2, 7, 5, uc_text, formats['meta'])

        tramo_text = f"TRAMO: {clean_text(self.term)}"
        horas_text = f"No. de Horas: {int(self.hours) if self.hours.is_integer() else self.hours}"
        cohorte_text = f"COHORTE: {clean_text(self.cohort)}"
        sede_text = f"Sede:  {clean_text(self.venue)}"
        ws.write(8, 2, tramo_text, formats['meta'])
        ws.write(8, 3, horas_text, formats['meta'])
        ws.write(8, 4, cohorte_text, formats['meta'])
        ws.write(8, 5, sede_text, formats['meta'])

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
        ws.merge_range(9, 2, 9, 4, tipo_uc_text, formats['meta'])
        ws.write(9, 5, uc_creditos_text, formats['meta'])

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
            ws.write(11, col_idx, h_text, formats['th'])

        # 4. CUERPO DE LA TABLA (A partir de la Fila 12)
        current_row = 12
        total_slots = max(len(lines), 19)

        for i in range(total_slots):
            r = current_row + i
            ws.set_row(r, 24.0)

            if i < len(lines):
                line = lines[i]
                ws.write(r, 0, int(i + 1), formats['td_int'])
                ws.write(r, 1, self._format_ci_dots(line.ci), formats['td_center'])
                ws.write(r, 2, clean_text(line.last_name).upper(), formats['td_left'])
                ws.write(r, 3, clean_text(line.first_name).upper(), formats['td_left'])

                rounded_grade = self._round_grade(line.grade_num)
                if line.status in ('attendance_loss', 'withdrawn') and rounded_grade == 0:
                    ws.write(r, 4, '', formats['td_center'])
                    ws.write(r, 5, '', formats['td_center'])
                else:
                    ws.write(r, 4, int(rounded_grade), formats['td_int'])
                    words_display = self._convert_grade_to_words(rounded_grade)
                    ws.write(r, 5, words_display, formats['td_center'])
            else:
                ws.write(r, 0, int(i + 1), formats['td_int'])
                ws.write(r, 1, '', formats['td_center'])
                ws.write(r, 2, '', formats['td_left'])
                ws.write(r, 3, '', formats['td_left'])
                ws.write(r, 4, '', formats['td_center'])
                ws.write(r, 5, '', formats['td_center'])

        current_row += total_slots

        # 5. RESUMEN OFICIAL (calculado para los estudiantes de esta pestaña)
        sheet_approved = sum(1 for l in lines if l.status == 'approved')
        sheet_failed = sum(1 for l in lines if l.status == 'failed')
        sheet_attendance_loss = sum(1 for l in lines if l.status == 'attendance_loss')
        sheet_withdrawn = sum(1 for l in lines if l.status == 'withdrawn')

        current_row += 1
        summary_items = [
            ('Nº DE ESTUDIANTES APROBADOS', int(sheet_approved)),
            ('Nº DE ESTUDIANTES REPROBADOS', int(sheet_failed)),
            ('Nº DE ESTUDIANTES CON U.C. PERDIDAS POR INASISTENCIAS', int(sheet_attendance_loss)),
            ('Nº de Estudiantes Retirados', int(sheet_withdrawn) if sheet_withdrawn else ' '),
        ]
        for label, val in summary_items:
            ws.set_row(current_row, 20.0)
            ws.merge_range(current_row, 1, current_row, 4, label, formats['summary_label'])
            ws.write(current_row, 5, val, formats['summary_val'] if isinstance(val, int) else formats['td_center'])
            current_row += 1

        # 6. FIRMAS
        current_row += 5
        ws.merge_range(current_row, 2, current_row, 3, 'Profesor (a) de la U.C.', formats['sign_bold'])
        ws.merge_range(current_row, 4, current_row, 5, clean_text(self.coordinator_name) or 'Coordinador (a) Producción y Recreación de Saberes', formats['sign_bold'])
        current_row += 1

        prof_name_line = clean_text(self.teacher_name or self.teacher_id.name)
        coord_person_line = clean_text(self.coordinator_person)
        if prof_name_line or coord_person_line:
            ws.merge_range(current_row, 2, current_row, 3, prof_name_line, formats['sign_norm'])
            ws.merge_range(current_row, 4, current_row, 5, coord_person_line, formats['sign_norm'])
            current_row += 1

        prof_ci_line = f"C.I.  {clean_text(self.teacher_vat)}"
        ws.merge_range(current_row, 2, current_row, 3, prof_ci_line, formats['sign_norm'])
        ws.merge_range(current_row, 4, current_row, 5, clean_text(self.coordinator_eje) or 'Eje Geopolítico Regional Cacique Guaicaipuro', formats['sign_norm'])
        current_row += 1

        coord_ci_line = f"C.I.: {clean_text(self.coordinator_vat)}"
        ws.merge_range(current_row, 4, current_row, 5, coord_ci_line, formats['sign_norm'])
        current_row += 2

        fecha_str = self.date.strftime('%d/%m/%Y') if self.date else ''
        fecha_line = f"Fecha  : {fecha_str}"
        ws.merge_range(current_row, 4, current_row, 5, fecha_line, formats['sign_norm'])
        current_row += 2

        # 7. NOTA LEGAL Y CINTILLO INFERIOR
        ws.set_row(current_row, 42.75)
        ws.merge_range(current_row, 0, current_row, 5, clean_text(self.legal_note), formats['legal'])

        if cintillo_png_data:
            footer_row = current_row + 1
            for r_off in range(4):
                ws.set_row(footer_row + r_off, 16.0)
            ws.merge_range(footer_row, 0, footer_row + 3, 5, '', formats['blank'])
            ws.insert_image(footer_row, 0, 'cintillo_pie.png', {
                'image_data': io.BytesIO(cintillo_png_data),
                'x_offset': 15,
                'y_offset': 6,
                'object_position': 1,
            })

    # --- Generación y Exportación de Excel (.xlsx) ---
    def action_export_xls(self):
        """Genera el archivo Excel (.xlsx) fiel a la plantilla institucional UBV con una pestaña por estado."""
        self.ensure_one()
        if not xlsxwriter:
            raise exceptions.UserError(_("La librería 'xlsxwriter' no está instalada en el servidor."))

        def _clean_text(val):
            return (val or '').replace('\xa0', ' ').strip()

        fp = io.BytesIO()
        wb = xlsxwriter.Workbook(fp, {'in_memory': True})

        # Estilos compartidos del libro
        font_cg = 'Century Gothic'
        font_th = 'Tahoma'
        font_cal = 'Calibri'

        formats = {
            'univ': wb.add_format({
                'font_name': font_cg, 'font_size': 14, 'bold': True,
                'align': 'center', 'valign': 'vcenter',
                'top': 1, 'left': 1, 'right': 1,
            }),
            'dir': wb.add_format({
                'font_name': font_cg, 'font_size': 11, 'bold': False,
                'align': 'center', 'valign': 'vcenter',
                'left': 1, 'right': 1,
            }),
            'title': wb.add_format({
                'font_name': font_cg, 'font_size': 16, 'bold': True,
                'align': 'center', 'valign': 'vcenter',
                'left': 1, 'right': 1, 'bottom': 1,
            }),
            'meta': wb.add_format({
                'font_name': font_cg, 'font_size': 12, 'bold': True,
                'align': 'left', 'valign': 'vcenter', 'text_wrap': True,
                'border': 1,
            }),
            'logo_box': wb.add_format({
                'border': 1, 'align': 'center', 'valign': 'vcenter',
            }),
            'blank': wb.add_format({}),
            'th': wb.add_format({
                'font_name': font_th, 'font_size': 11, 'bold': True,
                'align': 'center', 'valign': 'vcenter', 'text_wrap': True,
                'bg_color': '#DCE6F1',
                'left': 1, 'right': 1, 'top': 2, 'bottom': 1,
            }),
            'td_center': wb.add_format({
                'font_name': font_th, 'font_size': 11, 'bold': False,
                'align': 'center', 'valign': 'vcenter',
                'border': 1,
            }),
            'td_int': wb.add_format({
                'font_name': font_th, 'font_size': 11, 'bold': False,
                'align': 'center', 'valign': 'vcenter',
                'num_format': '0',
                'border': 1,
            }),
            'td_left': wb.add_format({
                'font_name': font_th, 'font_size': 11, 'bold': False,
                'align': 'left', 'valign': 'vcenter',
                'border': 1,
            }),
            'summary_label': wb.add_format({
                'font_name': font_cg, 'font_size': 11, 'bold': True,
                'align': 'left', 'valign': 'vcenter',
                'border': 1,
            }),
            'summary_val': wb.add_format({
                'font_name': font_cal, 'font_size': 12, 'bold': False,
                'align': 'center', 'valign': 'vcenter',
                'num_format': '0',
                'border': 1,
            }),
            'sign_bold': wb.add_format({
                'font_name': font_cg, 'font_size': 11, 'bold': True,
                'align': 'center', 'valign': 'vcenter',
            }),
            'sign_norm': wb.add_format({
                'font_name': font_cg, 'font_size': 10, 'bold': False,
                'align': 'center', 'valign': 'vcenter',
            }),
            'legal': wb.add_format({
                'font_name': font_cg, 'font_size': 9, 'bold': True,
                'align': 'center', 'valign': 'vcenter', 'text_wrap': True,
            }),
        }

        # Preparar imágenes una sola vez en memoria para reutilizarlas en cada pestaña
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

        logo_png_data = None
        if raw_logo:
            logo_buf, logo_w, logo_h = self._prepare_excel_png_bytes(raw_logo, 175, 175)
            if logo_buf:
                logo_png_data = (logo_buf.getvalue(), logo_w, logo_h)

        cintillo_png_data = None
        for fname in ('cintillo_pie.png', 'cintillo_pie.bmp'):
            fpath = os.path.join(img_dir, fname)
            if os.path.exists(fpath):
                with open(fpath, 'rb') as f:
                    cintillo_buf, _, _ = self._prepare_excel_png_bytes(f.read(), 1240, 65)
                if cintillo_buf:
                    cintillo_png_data = cintillo_buf.getvalue()
                break

        # Agrupar líneas por estado de Venezuela (respetando el orden secuencial dentro de cada estado)
        all_lines = self.line_ids.sorted(key=lambda l: (l.sequence, l.id))
        grouped = {}
        display_names = {}
        for line in all_lines:
            state_rec = line.state_id or self._get_partner_state(line.partner_id)
            state_name = _clean_text(state_rec.name) if state_rec else ''
            key = state_name.upper() if state_name else '__NO_STATE__'
            if key not in grouped:
                grouped[key] = []
                display_names[key] = state_name or 'Sin Estado'
            grouped[key].append(line)

        used_sheet_names = set()
        if not grouped:
            ws = wb.add_worksheet(self._sanitize_sheet_name('Hoja2', used_sheet_names))
            self._write_acta_worksheet(ws, [], formats, logo_png_data, cintillo_png_data, _clean_text)
        else:
            sorted_keys = sorted(
                [k for k in grouped if k != '__NO_STATE__'],
                key=lambda k: display_names[k].lower(),
            )
            if '__NO_STATE__' in grouped:
                sorted_keys.append('__NO_STATE__')

            for key in sorted_keys:
                sheet_name = self._sanitize_sheet_name(display_names[key], used_sheet_names)
                ws = wb.add_worksheet(sheet_name)
                self._write_acta_worksheet(ws, grouped[key], formats, logo_png_data, cintillo_png_data, _clean_text)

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
