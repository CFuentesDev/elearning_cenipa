# -*- coding: utf-8 -*-
from odoo import http, fields
from odoo.http import request
import json
import math
import logging
import time
import psycopg2
from datetime import date
from odoo.exceptions import ValidationError
from odoo.addons.web_drivers.validation import validate_model_values, validate_values

_logger = logging.getLogger(__name__)

NATIVE_FIELDS = {
    'start_date', 'funding_source', 'currency_id', 'total_amount_current_year', 'exchange_rate',
    'transformation_id', 'historic_alignment_axis_id', 'strategic_impulse_line_id',
    'action_focus_id', 'state_id', 'municipality_id', 'parish_id',
    'commune_code', 'commune_name', 'commune_location',
}

class ProjectFormController(http.Controller):

    def _validate_form_data(self, project, data, composite_data):
        """Reject invalid submissions before any sudo writes or row deletions."""
        if not isinstance(data, dict) or not isinstance(composite_data, dict) or len(data) > 500 or len(composite_data) > 100:
            raise ValidationError('Formulario inválido o demasiado grande.')
        
        valid_templates = (project.form_template_id.exists() | project.channel_id.project_template_id.exists())

        def check_value(definition, kind, value):
            if value in (None, False, '') or str(value).strip().lower() in ('false', 'null', 'undefined', 'none'):
                return
            if isinstance(value, (dict, list)):
                raise ValueError(f"Estructura inválida en el campo '{definition.name}'.")
            
            max_len = 20000 if kind == 'text' else 2000
            if len(str(value)) > max_len:
                raise ValueError(f"El campo '{definition.name}' supera el límite de longitud ({max_len} caracteres).")
                
            if kind in ('float', 'computed_sum_table', 'integer'):
                clean_num = str(value).replace(',', '.').strip()
                if not clean_num:
                    return
                try:
                    number = float(clean_num)
                except (ValueError, TypeError):
                    raise ValueError(f"El campo '{definition.name}' debe contener un número válido.")
                if not math.isfinite(number) or abs(number) > 1e12:
                    raise ValueError(f"El campo '{definition.name}' contiene un valor numérico fuera de rango.")
                if kind == 'integer' and not number.is_integer():
                    raise ValueError(f"El campo '{definition.name}' debe ser un número entero.")
                    
            if kind == 'email':
                validate_values({'email': str(value).strip()})
                
            if kind == 'date':
                try:
                    date.fromisoformat(str(value).strip())
                except (ValueError, TypeError):
                    raise ValueError(f"El campo '{definition.name}' no tiene un formato de fecha válido (AAAA-MM-DD).")
                    
            if kind == 'selection' and value:
                valid_ids = set(definition.option_ids.ids)
                valid_names = set(definition.option_ids.mapped('name'))
                try:
                    val_int = int(value)
                    is_valid = val_int in valid_ids or str(value) in valid_names
                except (ValueError, TypeError):
                    is_valid = str(value) in valid_names
                if not is_valid:
                    raise ValueError(f"Opción no válida seleccionada para '{definition.name}'.")
                    
            if kind == 'many2one' and value:
                try:
                    m2o_id = int(value)
                    if m2o_id <= 0:
                        return
                    if not definition.target_model_id or not request.env[definition.target_model_id.model].sudo().browse(m2o_id).exists():
                        raise ValueError(f"El registro seleccionado para '{definition.name}' no existe.")
                except (ValueError, TypeError):
                    raise ValueError(f"Identificador no válido para '{definition.name}'.")

        try:
            native_data = {k: v for k, v in data.items() if k in NATIVE_FIELDS}
            if 'total_amount_current_year' in native_data and native_data['total_amount_current_year'] not in (None, False, ''):
                clean_amount = str(native_data['total_amount_current_year']).replace(',', '.').strip()
                try:
                    native_data['total_amount_current_year'] = float(clean_amount) if clean_amount else 0.0
                except (ValueError, TypeError):
                    native_data['total_amount_current_year'] = 0.0
            if 'exchange_rate' in native_data and native_data['exchange_rate'] not in (None, False, ''):
                clean_rate = str(native_data['exchange_rate']).replace(',', '.').strip()
                try:
                    val_rate = float(clean_rate) if clean_rate else 0.0
                    native_data['exchange_rate'] = val_rate if (1.0 < val_rate < 100000.0) else request.env['cenipa.exchange.rate'].sudo().get_rate_for_date()
                except (ValueError, TypeError):
                    native_data['exchange_rate'] = request.env['cenipa.exchange.rate'].sudo().get_rate_for_date()
            if 'funding_source' in native_data and native_data['funding_source']:
                val_fs = str(native_data['funding_source']).lower().strip()
                valid_sources = {'publico', 'privado', 'comunal', 'mixto'}
                if val_fs in valid_sources:
                    native_data['funding_source'] = val_fs
                else:
                    native_data['funding_source'] = False

            validate_model_values(request.env, 'slide.project', native_data)

            for key, value in data.items():
                if key in NATIVE_FIELDS:
                    continue
                try:
                    field_id = int(key)
                except (ValueError, TypeError):
                    continue
                field = request.env['slide.project.form.field'].sudo().browse(field_id).exists()
                if not field or not valid_templates or field.template_id not in valid_templates:
                    raise ValueError(f"Campo no válido o no correspondiente a la plantilla: {key}")
                check_value(field, field.field_type, value)

            for key, rows in composite_data.items():
                try:
                    field_id = int(key)
                except (ValueError, TypeError):
                    continue
                field = request.env['slide.project.form.field'].sudo().browse(field_id).exists()
                if not field or not valid_templates or field.template_id not in valid_templates or field.field_type != 'composite' or not isinstance(rows, list) or len(rows) > 500:
                    raise ValueError(f"Tabla no válida o excede el límite permitido: {key}")
                for row in rows:
                    if not isinstance(row, dict) or not isinstance(row.get('cells', {}), dict):
                        raise ValueError(f"Fila con estructura inválida en '{field.name}'.")
                    if row.get('row_id'):
                        try:
                            row_id = int(row['row_id'])
                            existing = request.env['slide.project.form.composite.row'].sudo().browse(row_id).exists()
                            if not existing or existing.project_id != project or existing.field_id != field:
                                raise ValueError(f"Fila no perteneciente al proyecto en '{field.name}'.")
                        except (ValueError, TypeError):
                            pass
                    for col_id, value in row.get('cells', {}).items():
                        try:
                            cid = int(col_id)
                        except (ValueError, TypeError):
                            continue
                        column = request.env['slide.project.form.composite.column'].sudo().browse(cid).exists()
                        if not column or column.field_id != field:
                            raise ValueError(f"Columna inválida en la tabla '{field.name}'.")
                        check_value(column, column.column_type, value)
        except (ValueError, TypeError, OverflowError) as e:
            _logger.warning("Error de validación en formulario de proyecto %s: %s", project.id, str(e), exc_info=True)
            err_msg = str(e).strip() if str(e).strip() else 'Revise el formato, la longitud y las opciones de los campos del formulario.'
            raise ValidationError(err_msg) from None

    def _check_project_access(self, project, require_write=False):
        user = request.env.user
        if not user or user._is_public():
            return False, 'Debes iniciar sesión para realizar esta acción'
        
        if user.has_group('base.group_system') or user.has_group('custom_quiz_elearning.group_gestion_participantes_admin'):
            return True, None

        if not require_write and user.has_group('custom_quiz_elearning.group_project_viewer'):
            return True, None

        if project.leader_id and project.leader_id.partner_id and user.partner_id == project.leader_id.partner_id:
            return True, None

        if user in project.tutor_ids:
            return True, None

        # Verificar si el usuario es miembro participante del proyecto
        user_partner_id = user.partner_id.id
        if any(p.partner_id.id == user_partner_id for p in project.participant_ids):
            return True, None

        return False, 'No tienes permiso para acceder a este proyecto'

    @http.route('/project/form/schema', type='json', auth='user', website=True)
    def get_form_schema(self, project_id, phase_id=None):
        project = request.env['slide.project'].sudo().browse(int(project_id))
        if not project.exists():
            return {'error': 'Proyecto no encontrado'}

        has_access, err_msg = self._check_project_access(project)
        if not has_access:
            return {'error': err_msg}

        template = (
            project.form_template_id.exists() or 
            project.channel_id.project_template_id.exists() or 
            request.env['slide.project.form.template'].sudo().search([], limit=1)
        )
        if not template:
            return {'error': 'No hay plantilla configurada para este curso'}

        # Auto-sanar referencias huérfanas en el proyecto o canal
        if project.form_template_id != template:
            project.sudo().write({'form_template_id': template.id})
        if project.channel_id and project.channel_id.project_template_id != template:
            project.channel_id.sudo().write({'project_template_id': template.id})

        if phase_id:
            phase = request.env['slide.project.phase'].sudo().browse(int(phase_id))
        else:
            phase = project.phase_id

        # Robustez: Si la fase es nula o no pertenece a las fases de la plantilla actual
        if not phase or not phase.exists() or (template.phase_ids and phase not in template.phase_ids):
            if template.phase_ids:
                phase = template.phase_ids.sorted(key=lambda p: p.sequence)[0]
                project.sudo().write({'phase_id': phase.id})
            else:
                return {'error': 'No hay fase activa para este proyecto'}

        phase_fields = request.env['slide.project.form.field'].sudo().search([
            ('template_id', '=', template.id),
            ('phase_id', '=', phase.id)
        ])

        schema = []
        
        # Track which fields to fetch values for (current phase + correlative sources)
        fetch_field_ids = list(phase_fields.ids)
        for field in phase_fields:
            is_comp = bool(getattr(field, 'is_computed', False))
            comp_log = getattr(field, 'compute_logic', False)
            if 'última data' in (field.name or '').lower() or 'ultima data' in (field.name or '').lower():
                is_comp = True
                comp_log = 'last_project_update'
                if not field.is_computed or field.compute_logic != 'last_project_update':
                    try:
                        field.sudo().write({'is_computed': True, 'compute_logic': 'last_project_update'})
                    except Exception:
                        pass

            field_data = {
                'id': field.id,
                'name': field.name,
                'type': field.field_type,
                'required': field.required,
                'is_computed': is_comp,
                'compute_logic': comp_log,
                'sequence': field.sequence,
                'tab': field.tab_name or 'General',
                'single_row': field.single_row,
                'target_column_id': field.target_column_id.id if field.target_column_id else False,
            }
            if field.field_type == 'selection':
                options = request.env['slide.project.form.field.option'].sudo().search([
                    ('field_id', '=', field.id)
                ], order='sequence')
                field_data['options'] = [{'id': opt.id, 'name': opt.name} for opt in options]
            elif field.field_type == 'composite':
                columns = request.env['slide.project.form.composite.column'].sudo().search([
                    ('field_id', '=', field.id)
                ], order='sequence')
                
                cols_data = []
                for col in columns:
                    c_data = {
                        'id': col.id,
                        'name': col.name,
                        'type': col.column_type,
                        'allow_quick_create': col.allow_quick_create,
                        'is_hidden': col.is_hidden,
                        'parent_column_id': col.parent_column_id.id if col.parent_column_id else False,
                        'related_field_name': col.related_field_name or '',
                        'multiply_col1_id': col.multiply_col1_id.id if col.multiply_col1_id else False,
                        'multiply_col2_id': col.multiply_col2_id.id if col.multiply_col2_id else False,
                    }
                    if col.column_type == 'selection':
                        col_options = request.env['slide.project.form.field.option'].sudo().search([
                            ('column_id', '=', col.id)
                        ], order='sequence')
                        c_data['options'] = [{'id': opt.id, 'name': opt.name} for opt in col_options]
                    elif col.column_type == 'correlative_selection':
                        c_data['correlative_field_id'] = col.correlative_field_id.id if col.correlative_field_id else False
                        c_data['correlative_column_id'] = col.correlative_column_id.id if col.correlative_column_id else False
                        if col.correlative_field_id:
                            fetch_field_ids.append(col.correlative_field_id.id)
                    elif col.column_type == 'auto_sequence':
                        c_data['sequence_format'] = col.sequence_format or '{0}'
                    elif col.column_type == 'many2one':
                        c_data['target_model'] = col.target_model_id.model if col.target_model_id else False
                        c_data['parent_column_id'] = col.parent_column_id.id if col.parent_column_id else False
                        c_data['dynamic_domain'] = col.dynamic_domain or ''
                        
                        if c_data['target_model']:
                            try:
                                Model = request.env[c_data['target_model']].sudo()
                                records = Model.search([])
                                opts = []
                                
                                parent_field = None
                                if c_data['dynamic_domain'] and '{parent_value}' in c_data['dynamic_domain']:
                                    import re
                                    match = re.search(r"\(\s*['\"]([a-zA-Z0-9_]+)['\"]\s*,\s*['\"]=['\"]\s*,\s*\{parent_value\}\s*\)", c_data['dynamic_domain'])
                                    if match:
                                        parent_field = match.group(1)
                                        
                                related_cols = [c for c in columns if c.column_type == 'related' and c.parent_column_id.id == col.id]
                                
                                # Bulk pre-fetch to avoid N+1 queries
                                if parent_field:
                                    try:
                                        records.mapped(parent_field)
                                    except Exception:
                                        pass

                                for rcol in related_cols:
                                    if rcol.related_field_name:
                                        try:
                                            records.mapped(rcol.related_field_name)
                                        except Exception:
                                            pass

                                for rec in records:
                                    opt_data = {'id': str(rec.id), 'name': rec.display_name}
                                    if parent_field and hasattr(rec, parent_field):
                                        val = getattr(rec, parent_field)
                                        if hasattr(val, 'id'):
                                            opt_data['parent_id'] = str(val.id) if val else ''
                                        else:
                                            opt_data['parent_id'] = str(val)
                                    
                                    related_vals = {}
                                    for rcol in related_cols:
                                        if rcol.related_field_name:
                                            try:
                                                val_list = rec.mapped(rcol.related_field_name)
                                                related_vals[str(rcol.id)] = val_list[0] if val_list else ''
                                            except Exception:
                                                related_vals[str(rcol.id)] = ''
                                    opt_data['related_values'] = related_vals
                                    
                                    opts.append(opt_data)
                                c_data['m2o_options'] = opts
                            except Exception as e:
                                import logging
                                logging.getLogger(__name__).error(f"Error loading many2one options for col {col.name}: {str(e)}", exc_info=True)
                                c_data['m2o_options'] = []
                    cols_data.append(c_data)
                
                field_data['columns'] = cols_data
                
            schema.append(field_data)

        existing_values = request.env['slide.project.form.value'].sudo().search([
            ('project_id', '=', project.id),
            ('field_id', 'in', fetch_field_ids)
        ])
        
        current_bcv_rate = request.env['cenipa.exchange.rate'].sudo().get_rate_for_date(project.start_date or fields.Date.context_today(project))
        usd = request.env.ref('base.USD', raise_if_not_found=False)
        effective_rate = project.exchange_rate if (project.exchange_rate and 1.0 < project.exchange_rate < 100000.0) else current_bcv_rate
        values = {
            'start_date': str(project.start_date) if project.start_date else '',
            'funding_source': project.funding_source or '',
            'currency_id': project.currency_id.id if project.currency_id else (usd.id if usd else ''),
            'total_amount_current_year': project.total_amount_current_year or 0.0,
            'exchange_rate': effective_rate,
            'total_amount_ves': (project.total_amount_current_year or 0.0) * effective_rate,
            'transformation_id': project.transformation_id.id if project.transformation_id else '',
            'historic_alignment_axis_id': project.historic_alignment_axis_id.id if project.historic_alignment_axis_id else '',
            'strategic_impulse_line_id': project.strategic_impulse_line_id.id if project.strategic_impulse_line_id else '',
            'action_focus_id': project.action_focus_id.id if project.action_focus_id else '',
            'state_id': project.state_id.id if project.state_id else '',
            'municipality_id': project.municipality_id.id if project.municipality_id else '',
            'parish_id': project.parish_id.id if project.parish_id else '',
            'commune_code': project.commune_code or '',
            'commune_name': project.commune_name or '',
            'commune_location': project.commune_location or ''
        }
        feedback = {}
        for val in existing_values:
            if val.field_id.field_type == 'char':
                values[val.field_id.id] = val.value_char or ''
            elif val.field_id.field_type == 'text':
                values[val.field_id.id] = val.value_text or ''
            elif val.field_id.field_type == 'integer':
                values[val.field_id.id] = val.value_integer if val.value_integer is not False and val.value_integer is not None else 0
            elif val.field_id.field_type in ('float', 'computed_sum_table'):
                values[val.field_id.id] = val.value_float if val.value_float is not False and val.value_float is not None else 0.0
            elif val.field_id.field_type == 'selection':
                values[val.field_id.id] = val.value_selection_id.id if val.value_selection_id else ''
            elif val.field_id.field_type == 'date':
                values[val.field_id.id] = str(val.value_date) if val.value_date else ''
                
            feedback[val.field_id.id] = {
                'is_approved': val.is_approved,
                'tutor_comment': val.tutor_comment or ''
            }

        for f in phase_fields:
            if f.field_type != 'composite':
                is_comp_f = bool(getattr(f, 'is_computed', False)) or ('última data' in (f.name or '').lower() or 'ultima data' in (f.name or '').lower())
                if is_comp_f and f.field_type == 'date':
                    val_record = existing_values.filtered(lambda v: v.field_id.id == f.id)
                    if not val_record:
                        val_record = request.env['slide.project.form.value'].sudo().create({
                            'project_id': project.id,
                            'field_id': f.id
                        })
                    val_record._compute_value_date()
                    values[f.id] = str(val_record[:1].value_date) if val_record[:1].value_date else str(fields.Date.context_today(project))
                elif f.id not in values or not values[f.id]:
                    if is_comp_f:
                        val_record = existing_values.filtered(lambda v: v.field_id.id == f.id)
                        if not val_record:
                            val_record = request.env['slide.project.form.value'].sudo().create({
                                'project_id': project.id,
                                'field_id': f.id
                            })
                    elif f.id not in values:
                        if f.field_type in ('integer', 'float', 'computed_sum_table'):
                            values[f.id] = 0.0 if f.field_type != 'integer' else 0
                        else:
                            values[f.id] = ''

        composite_rows = request.env['slide.project.form.composite.row'].sudo().search([
            ('project_id', '=', project.id),
            ('field_id', 'in', fetch_field_ids)
        ])
        
        composite_values = {}
        composite_feedback = {}
        for row in composite_rows:
            f_id = row.field_id.id
            if f_id not in composite_values:
                composite_values[f_id] = []
                composite_feedback[f_id] = []
                
            row_data = {'row_id': row.id, 'cells': {}}
            for cell in row.cell_ids:
                cid_str = str(cell.column_id.id)
                cid_int = cell.column_id.id
                val_resolved = None
                if cell.column_id.column_type in ['char', 'auto_sequence', 'correlative_selection', 'related', 'computed_sum_horizontal', 'computed_multiply']:
                    val_resolved = cell.value_char or ""
                elif cell.column_id.column_type == 'integer':
                    val_resolved = cell.value_integer if cell.value_integer is not False and cell.value_integer is not None else 0
                elif cell.column_id.column_type == 'float':
                    val_resolved = cell.value_float if cell.value_float is not False and cell.value_float is not None else 0.0
                elif cell.column_id.column_type == 'selection':
                    val_resolved = cell.value_selection_id.id if cell.value_selection_id else ""
                elif cell.column_id.column_type == 'many2one':
                    if cell.value_reference:
                        val_resolved = cell.value_reference.id
                    else:
                        val_resolved = False
                
                row_data['cells'][cid_str] = val_resolved
                row_data['cells'][cid_int] = val_resolved
            composite_values[f_id].append(row_data)
            composite_feedback[f_id].append({
                'is_approved': row.is_approved,
                'tutor_comment': row.tutor_comment or ''
            })

        # Get deliverable state
        deliverable_state = False
        deliverable = request.env['slide.project.deliverable'].sudo().search([
            ('project_id', '=', project.id),
            ('phase_id', '=', phase.id)
        ], limit=1)
        if deliverable:
            deliverable_state = deliverable.state

        # Listado de todas las fases de la plantilla para la navegación continua
        phases_status = []
        for ph in template.phase_ids.sorted(key=lambda p: p.sequence):
            deliv = request.env['slide.project.deliverable'].sudo().search([
                ('project_id', '=', project.id),
                ('phase_id', '=', ph.id)
            ], limit=1)
            phases_status.append({
                'id': ph.id,
                'name': ph.name,
                'sequence': ph.sequence,
                'state': deliv.state if deliv else 'draft',
                'is_current': ph.id == phase.id
            })

        continuous_mode = bool(project.channel_id.continuous_delivery_mode)

        return {
            'schema': schema,
            'values': values,
            'feedback': feedback,
            'composite_values': composite_values,
            'composite_feedback': composite_feedback,
            'phase_name': phase.name,
            'phase_id': phase.id,
            'deliverable_state': deliverable_state,
            'continuous_mode': continuous_mode,
            'phases_status': phases_status,
            'current_bcv_rate': current_bcv_rate
        }

    @http.route('/project/form/submit', type='json', auth='user', website=True)
    def submit_form_data(self, project_id, data, composite_data=None, phase_id=None):
        project = request.env['slide.project'].sudo().browse(int(project_id))
        if not project.exists():
            return {'success': False, 'error': 'Proyecto no encontrado'}

        has_access, err_msg = self._check_project_access(project, require_write=True)
        if not has_access:
            return {'success': False, 'error': err_msg}

        self._validate_form_data(project, data, composite_data or {})

        max_retries = 3
        for attempt in range(max_retries):
            try:
                with request.env.cr.savepoint():
                    phase = request.env['slide.project.phase'].sudo().browse(int(phase_id)) if phase_id else None
                    native_field_names = [
                        'start_date', 'funding_source', 'currency_id', 'total_amount_current_year', 'exchange_rate',
                        'transformation_id', 'historic_alignment_axis_id', 'strategic_impulse_line_id',
                        'action_focus_id', 'state_id', 'municipality_id', 'parish_id',
                        'commune_code', 'commune_name', 'commune_location'
                    ]
                    native_vals = {}

                    for field_id_str, val in data.items():
                        if field_id_str in native_field_names:
                            if field_id_str in ['transformation_id', 'historic_alignment_axis_id', 'strategic_impulse_line_id', 'action_focus_id', 'state_id', 'municipality_id', 'parish_id', 'currency_id']:
                                try:
                                    native_vals[field_id_str] = int(val) if val else False
                                except (ValueError, TypeError):
                                    native_vals[field_id_str] = False
                            elif field_id_str == 'total_amount_current_year':
                                try:
                                    native_vals[field_id_str] = float(str(val).replace(',', '.')) if val is not None and str(val).strip() != "" else 0.0
                                except (ValueError, TypeError):
                                    native_vals[field_id_str] = 0.0
                            elif field_id_str == 'exchange_rate':
                                try:
                                    clean_rate = float(str(val).replace(',', '.')) if val is not None and str(val).strip() != "" else 0.0
                                    native_vals[field_id_str] = clean_rate if (1.0 < clean_rate < 100000.0) else request.env['cenipa.exchange.rate'].sudo().get_rate_for_date()
                                except (ValueError, TypeError):
                                    native_vals[field_id_str] = request.env['cenipa.exchange.rate'].sudo().get_rate_for_date()
                            elif field_id_str == 'start_date':
                                native_vals[field_id_str] = val if val else False
                            else:
                                native_vals[field_id_str] = str(val) if val else ""
                            continue

                        try:
                            field_id = int(field_id_str)
                        except (ValueError, TypeError):
                            continue

                        field = request.env['slide.project.form.field'].sudo().browse(field_id)
                        if not field.exists():
                            continue
                            
                        if not phase:
                            phase = field.phase_id

                        existing = request.env['slide.project.form.value'].sudo().search([
                            ('project_id', '=', project.id),
                            ('field_id', '=', field.id)
                        ], limit=1)

                        if getattr(field, 'is_computed', False):
                            if not existing:
                                request.env['slide.project.form.value'].sudo().create({
                                    'project_id': project.id,
                                    'field_id': field.id
                                })
                            elif hasattr(existing, '_compute_value_date') and field.field_type == 'date':
                                existing._compute_value_date()
                            continue

                        val_dict = {
                            'project_id': project.id,
                            'field_id': field.id,
                        }

                        if field.field_type == 'char':
                            val_dict['value_char'] = str(val) if val else ""
                        elif field.field_type == 'text':
                            val_dict['value_text'] = str(val) if val else ""
                        elif field.field_type == 'integer':
                            try:
                                val_dict['value_integer'] = int(val) if val is not None and str(val).strip() != "" else 0
                            except (ValueError, TypeError):
                                val_dict['value_integer'] = 0
                        elif field.field_type in ('float', 'computed_sum_table'):
                            try:
                                val_dict['value_float'] = float(str(val).replace(',', '.')) if val is not None and str(val).strip() != "" else 0.0
                                val_dict['value_char'] = str(val) if val is not None else ""
                            except (ValueError, TypeError):
                                val_dict['value_float'] = 0.0
                                val_dict['value_char'] = ""
                        elif field.field_type == 'selection':
                            try:
                                val_dict['value_selection_id'] = int(val) if val else False
                            except (ValueError, TypeError):
                                val_dict['value_selection_id'] = False
                        elif field.field_type == 'date':
                            val_dict['value_date'] = val if val else False

                        if existing:
                            existing.write(val_dict)
                        else:
                            request.env['slide.project.form.value'].sudo().create(val_dict)

                    if native_vals:
                        project.write(native_vals)

                    # Garantizar que todos los campos no compuestas de la fase activa tengan un registro en slide.project.form.value
                    target_phase = phase or project.phase_id
                    target_template = project.form_template_id.exists() or project.channel_id.project_template_id.exists()
                    if target_phase and target_template:
                        all_phase_fields = request.env['slide.project.form.field'].sudo().search([
                            ('template_id', '=', target_template.id),
                            ('phase_id', '=', target_phase.id),
                            ('field_type', '!=', 'composite')
                        ])
                        for f in all_phase_fields:
                            f_id_str = str(f.id)
                            if f_id_str not in data:
                                existing = request.env['slide.project.form.value'].sudo().search([
                                    ('project_id', '=', project.id),
                                    ('field_id', '=', f.id)
                                ], limit=1)
                                if not existing:
                                    request.env['slide.project.form.value'].sudo().create({
                                        'project_id': project.id,
                                        'field_id': f.id,
                                        'value_char': "",
                                        'value_text': "",
                                        'value_integer': 0,
                                        'value_float': 0.0,
                                        'value_selection_id': False
                                    })

                    if composite_data:
                        for field_id_str, rows in composite_data.items():
                            try:
                                field_id = int(field_id_str)
                            except (ValueError, TypeError):
                                continue
                            field = request.env['slide.project.form.field'].sudo().browse(field_id)
                            if not field.exists() or field.field_type != 'composite':
                                continue
                            
                            if not phase:
                                phase = field.phase_id
                            
                            existing_rows = request.env['slide.project.form.composite.row'].sudo().search([
                                ('project_id', '=', project.id),
                                ('field_id', '=', field.id)
                            ])
                            existing_row_map = {row.id: row for row in existing_rows}
                            kept_row_ids = set()

                            for row_data in rows:
                                incoming_row_id = row_data.get('row_id')
                                if incoming_row_id and int(incoming_row_id) in existing_row_map:
                                    target_row = existing_row_map[int(incoming_row_id)]
                                    kept_row_ids.add(target_row.id)
                                else:
                                    target_row = request.env['slide.project.form.composite.row'].sudo().create({
                                        'project_id': project.id,
                                        'field_id': field.id
                                    })
                                    kept_row_ids.add(target_row.id)

                                for col_id_str, val in row_data.get('cells', {}).items():
                                    col_id = int(col_id_str)
                                    col = request.env['slide.project.form.composite.column'].sudo().browse(col_id)
                                    if not col.exists():
                                        continue
                                        
                                    existing_cell = request.env['slide.project.form.composite.cell'].sudo().search([
                                        ('row_id', '=', target_row.id),
                                        ('column_id', '=', col.id)
                                    ], limit=1)

                                    cell_dict = {}
                                    if col.column_type in ['char', 'auto_sequence', 'correlative_selection', 'related', 'computed_sum_horizontal', 'computed_multiply']:
                                        cell_dict['value_char'] = str(val) if val is not None else ""
                                    elif col.column_type == 'integer':
                                        try:
                                            cell_dict['value_integer'] = int(val) if val is not None and str(val).strip() != "" else 0
                                        except (ValueError, TypeError):
                                            cell_dict['value_integer'] = 0
                                    elif col.column_type == 'float':
                                        try:
                                            cell_dict['value_float'] = float(str(val).replace(',', '.')) if val is not None and str(val).strip() != "" else 0.0
                                        except (ValueError, TypeError):
                                            cell_dict['value_float'] = 0.0
                                    elif col.column_type == 'selection':
                                        try:
                                            cell_dict['value_selection_id'] = int(val) if val else False
                                        except (ValueError, TypeError):
                                            cell_dict['value_selection_id'] = False
                                    elif col.column_type == 'many2one':
                                        if val and col.target_model_id:
                                            cell_dict['value_reference'] = '%s,%s' % (col.target_model_id.model, val)
                                        else:
                                            cell_dict['value_reference'] = False

                                    if existing_cell:
                                        existing_cell.write(cell_dict)
                                    else:
                                        cell_dict['row_id'] = target_row.id
                                        cell_dict['column_id'] = col.id
                                        request.env['slide.project.form.composite.cell'].sudo().create(cell_dict)

                            for old_row_id, old_row in existing_row_map.items():
                                if old_row_id not in kept_row_ids:
                                    old_row.unlink()

                    if phase:
                        deliverables = request.env['slide.project.deliverable'].sudo().search([
                            ('project_id', '=', project.id),
                            ('phase_id', '=', phase.id)
                        ])
                        for deliverable in deliverables:
                            if deliverable.state == 'needs_modification':
                                deliverable.write({'state': 'delivered'})
                            deliverable._compute_filtered_values()

                    computed_date_vals = request.env['slide.project.form.value'].sudo().search([
                        ('project_id', '=', project.id),
                        ('field_id.is_computed', '=', True),
                        ('field_id.field_type', '=', 'date')
                    ])
                    for cval in computed_date_vals:
                        cval._compute_value_date()

                break
            except psycopg2.errors.SerializationFailure:
                _logger.warning("Falla de serialización por concurrencia en proyecto %s (intento %s/%s). Reintentando...", project.id, attempt + 1, max_retries)
                if attempt == max_retries - 1:
                    raise
                time.sleep(0.15 * (attempt + 1))

        return {'success': True}

    @http.route('/project/form/deliver', type='json', auth='user', website=True)
    def submit_deliverable(self, project_id, phase_id=None):
        project = request.env['slide.project'].sudo().browse(int(project_id))
        if not project.exists():
            return {'success': False, 'error': 'Proyecto no encontrado'}
            
        has_access, err_msg = self._check_project_access(project, require_write=True)
        if not has_access:
            return {'success': False, 'error': err_msg}

        if phase_id:
            phase = request.env['slide.project.phase'].sudo().browse(int(phase_id))
        else:
            phase = project.phase_id

        if not phase or not phase.exists():
            return {'success': False, 'error': 'El proyecto no tiene una fase activa válida'}
            
        existing = request.env['slide.project.deliverable'].sudo().search([
            ('project_id', '=', project.id),
            ('phase_id', '=', phase.id)
        ], limit=1)
        
        if existing and existing.state in ['delivered', 'approved']:
            return {'success': False, 'error': 'Esta fase ya fue enviada a revisión'}

        # Validar campos obligatorios de la fase activa
        target_template = project.form_template_id.exists() or project.channel_id.project_template_id.exists()
        required_fields = request.env['slide.project.form.field'].sudo().search([
            ('template_id', '=', target_template.id if target_template else False),
            ('phase_id', '=', phase.id),
            ('required', '=', True)
        ])

        missing_fields = []
        for field in required_fields:
            if field.field_type == 'composite':
                rows = request.env['slide.project.form.composite.row'].sudo().search([
                    ('project_id', '=', project.id),
                    ('field_id', '=', field.id)
                ])
                if not rows:
                    missing_fields.append(f'"{field.name}" (Tabla sin registros)')
                else:
                    req_cols = field.column_ids.filtered(lambda c: c.required)
                    for r_idx, row in enumerate(rows, start=1):
                        for col in req_cols:
                            cell = request.env['slide.project.form.composite.cell'].sudo().search([
                                ('row_id', '=', row.id),
                                ('column_id', '=', col.id)
                            ], limit=1)
                            is_empty = False
                            if not cell:
                                is_empty = True
                            elif col.column_type in ['char', 'auto_sequence', 'correlative_selection', 'related'] and (not cell.value_char or not cell.value_char.strip()):
                                is_empty = True
                            elif col.column_type == 'selection' and not cell.value_selection_id:
                                is_empty = True
                            elif col.column_type == 'many2one' and not cell.value_reference:
                                is_empty = True
                            if is_empty:
                                missing_fields.append(f'Columna "{col.name}" en la fila {r_idx} de "{field.name}"')
            else:
                val = request.env['slide.project.form.value'].sudo().search([
                    ('project_id', '=', project.id),
                    ('field_id', '=', field.id)
                ], limit=1)
                is_empty = False
                if not val:
                    is_empty = True
                elif field.field_type == 'char' and (not val.value_char or not val.value_char.strip()):
                    is_empty = True
                elif field.field_type == 'text' and (not val.value_text or not val.value_text.strip()):
                    is_empty = True
                elif field.field_type == 'selection' and not val.value_selection_id:
                    is_empty = True
                elif field.field_type == 'date' and not val.value_date:
                    is_empty = True
                if is_empty:
                    missing_fields.append(f'"{field.name}"')

        if missing_fields:
            return {'success': False, 'error': 'No se puede enviar a revisión. Los siguientes campos son obligatorios: %s' % ', '.join(missing_fields)}
            
        import base64
        import datetime
        import logging

        _logger = logging.getLogger(__name__)

        b64_content = False
        file_ext = 'pdf'
        try:
            report_action = request.env.ref('custom_quiz_elearning.action_report_slide_project', raise_if_not_found=False)
            if report_action:
                pdf_content, _ = report_action.sudo()._render_qweb_pdf([project.id])
                b64_content = base64.b64encode(pdf_content)
        except Exception as e:
            _logger.warning("No se pudo generar el PDF del reporte: %s", str(e))
            b64_content = False

        if not b64_content:
            content = "Formulario Dinámico enviado a revisión el %s.\n\nFase: %s\nProyecto: %s\n\nEste archivo fue autogenerado por el sistema." % (
                datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                phase.name,
                project.name
            )
            b64_content = base64.b64encode(content.encode('utf-8'))
            file_ext = 'txt'

        file_name = 'Comprobante_%s.%s' % (phase.name.replace(' ', '_'), file_ext)

        max_retries = 3
        next_phase_id = False
        for attempt in range(max_retries):
            try:
                with request.env.cr.savepoint():
                    if existing:
                        existing.sudo().write({
                            'state': 'delivered',
                            'file_data': b64_content,
                            'file_name': file_name
                        })
                        existing.sudo()._compute_filtered_values()
                    else:
                        deliverable = request.env['slide.project.deliverable'].sudo().create({
                            'project_id': project.id,
                            'phase_id': phase.id,
                            'state': 'delivered',
                            'file_data': b64_content,
                            'file_name': file_name,
                            'author_id': request.env.user.id
                        })
                        deliverable.sudo()._compute_filtered_values()

                    # En modo continuo, avanzar el puntero del proyecto a la siguiente fase si la fase entregada era la actual
                    next_phase_id = False
                    if project.channel_id.continuous_delivery_mode:
                        template = project.form_template_id.exists() or project.channel_id.project_template_id.exists()
                        if template:
                            phases = template.phase_ids.sorted(key=lambda p: p.sequence)
                            for i, ph in enumerate(phases):
                                if ph.id == phase.id and i + 1 < len(phases):
                                    next_phase = phases[i + 1]
                                    next_phase_id = next_phase.id
                                    if project.phase_id.id == phase.id:
                                        project.sudo().write({'phase_id': next_phase.id})
                                    break
                break
            except psycopg2.errors.SerializationFailure:
                _logger.warning("Falla de serialización al registrar entregable en proyecto %s (intento %s/%s). Reintentando...", project.id, attempt + 1, max_retries)
                if attempt == max_retries - 1:
                    raise
                time.sleep(0.15 * (attempt + 1))
            
        return {
            'success': True,
            'state': 'delivered',
            'phase_id': phase.id,
            'phase_name': phase.name,
            'next_phase_id': next_phase_id,
            'message': '¡Fase enviada a revisión con éxito!'
        }

    @http.route('/project/native/options', type='json', auth='user', website=True)
    def get_native_options(self, model, domain=None):
        allowed_models = ['res.country.state', 'res.country.municipality', 'res.country.parish', 
                          'cenipa.plan.transformation', 'cenipa.plan.historic_axis', 
                          'cenipa.plan.strategic_line', 'cenipa.plan.action_focus', 'res.currency',
                          'uom.uom', 'uom.category']
        if model not in allowed_models:
            return []
            
        domain = domain or []
        # Filter only VE states if model is state
        if model == 'res.country.state':
            domain.append(('country_id.code', '=', 'VE'))
            
        records = request.env[model].sudo().search(domain)
        return [{'id': r.id, 'name': r.name} for r in records]

    @http.route('/project/native/data', type='json', auth='user', website=True)
    def get_native_data(self, project_id):
        project = request.env['slide.project'].sudo().browse(int(project_id))
        has_access, error = self._check_project_access(project)
        if not has_access:
            return {'success': False, 'error': error}
        if not project.exists():
            return {}
            
        participants = []
        if project.leader_id:
            participants.append({
                'name': project.leader_id.partner_id.name,
                'email': project.leader_id.partner_email,
                'is_leader': True
            })
        for p in project.participant_ids:
            if project.leader_id and p.id == project.leader_id.id:
                continue
            participants.append({
                'name': p.partner_id.name,
                'email': p.partner_email,
                'is_leader': False
            })

        current_bcv_rate = request.env['cenipa.exchange.rate'].sudo().get_rate_for_date(project.start_date or fields.Date.context_today(project))
        usd = request.env.ref('base.USD', raise_if_not_found=False)
        return {
            'transformation_id': project.transformation_id.id or '',
            'historic_alignment_axis_id': project.historic_alignment_axis_id.id or '',
            'strategic_impulse_line_id': project.strategic_impulse_line_id.id or '',
            'action_focus_id': project.action_focus_id.id or '',
            'state_id': project.state_id.id or '',
            'municipality_id': project.municipality_id.id or '',
            'parish_id': project.parish_id.id or '',
            'commune_code': project.commune_code or '',
            'commune_name': project.commune_name or '',
            'commune_location': project.commune_location or '',
            'start_date': str(project.start_date) if project.start_date else '',
            'funding_source': project.funding_source or '',
            'currency_id': project.currency_id.id or (usd.id if usd else ''),
            'total_amount_current_year': project.total_amount_current_year or 0.0,
            'exchange_rate': project.exchange_rate if (project.exchange_rate and 1.0 < project.exchange_rate < 100000.0) else current_bcv_rate,
            'total_amount_ves': (project.total_amount_current_year or 0.0) * (project.exchange_rate if (project.exchange_rate and 1.0 < project.exchange_rate < 100000.0) else current_bcv_rate),
            'current_bcv_rate': current_bcv_rate,
            'participants': participants
        }

    @http.route('/project/native/submit', type='json', auth='user', website=True)
    def submit_native_data(self, project_id, data):
        project = request.env['slide.project'].sudo().browse(int(project_id))
        has_access, error = self._check_project_access(project, require_write=True)
        if not has_access:
            return {'success': False, 'error': error}
        if not project.exists():
            return {'success': False}
            
        allowed_keys = NATIVE_FIELDS | {'participants', 'leader_name', 'total_amount_ves', 'current_bcv_rate'}
        if not isinstance(data, dict) or set(data) - allowed_keys:
            raise ValidationError('El formulario contiene campos no permitidos.')
        clean_data = {k: v for k, v in data.items() if k in NATIVE_FIELDS}
        if 'total_amount_current_year' in clean_data and clean_data['total_amount_current_year'] not in (None, False, ''):
            try:
                clean_data['total_amount_current_year'] = float(str(clean_data['total_amount_current_year']).replace(',', '.').strip())
            except (ValueError, TypeError):
                clean_data['total_amount_current_year'] = 0.0
        if 'exchange_rate' in clean_data and clean_data['exchange_rate'] not in (None, False, ''):
            try:
                val_rate = float(str(clean_data['exchange_rate']).replace(',', '.').strip())
                clean_data['exchange_rate'] = val_rate if (1.0 < val_rate < 100000.0) else request.env['cenipa.exchange.rate'].sudo().get_rate_for_date()
            except (ValueError, TypeError):
                clean_data['exchange_rate'] = request.env['cenipa.exchange.rate'].sudo().get_rate_for_date()
        try:
            validate_model_values(request.env, 'slide.project', clean_data)
        except ValueError as error:
            raise ValidationError(str(error)) from None
        for key, value in clean_data.items():
            if key.endswith('_id'):
                clean_data[key] = int(value) if value else False
        project.write(clean_data)
        return {'success': True}

    @http.route('/project/form/create_product', type='json', auth='user', methods=['POST'])
    def create_product(self, name, uom_category_id=None, list_price=0.0):
        try:
            validate_values({'name': name})
            if not isinstance(name, str) or not name.strip() or not math.isfinite(float(list_price)) or not 0 <= float(list_price) <= 1e12:
                raise ValueError('Datos de producto inválidos')
            ProductTemplate = request.env['product.template'].sudo()
            
            categ = request.env['product.category'].sudo().search([('name', '=', 'Propuestos por Estudiantes')], limit=1)
            if not categ:
                categ = request.env['product.category'].sudo().create({'name': 'Propuestos por Estudiantes'})
            
            vals = {
                'name': name,
                'type': 'consu',
                'categ_id': categ.id,
                'list_price': float(list_price) if list_price else 0.0
            }
            if uom_category_id:
                # Find the reference UoM for this category
                uom = request.env['uom.uom'].sudo().search([
                    ('category_id', '=', int(uom_category_id)),
                    ('uom_type', '=', 'reference')
                ], limit=1)
                
                if uom:
                    vals['uom_id'] = uom.id
                    vals['uom_po_id'] = uom.id
                
            template = ProductTemplate.create(vals)
            
            return {
                'status': 'success',
                'product_id': str(template.id),
                'product_name': template.display_name,
                'related_values': {
                    'uom_id.category_id.id': template.uom_id.category_id.id if template.uom_id else ''
                }
            }
        except Exception as e:
            import logging
            logging.getLogger(__name__).error(f"Error creating product: {str(e)}")
            return {'error': 'No se pudo crear el producto. Revise los datos introducidos.'}

    @http.route([
        '/project/report/pdf/<int:project_id>',
        '/project/<int:project_id>/report/pdf',
        '/report/pdf/custom_quiz_elearning.report_slide_project/<int:project_id>',
        '/report/pdf/custom_quiz_elearning.report_slide_project/<string:docids>',
    ], type='http', auth='user', website=True)
    def download_project_report_pdf(self, project_id=None, docids=None, download=False, **kw):
        """Descarga o visualiza en visor seguro el reporte PDF oficial del proyecto con elevación sudo()."""
        import re
        import werkzeug.exceptions
        from odoo.exceptions import AccessError, UserError
        from odoo import _

        target_id = project_id
        if not target_id and docids:
            clean_str = str(docids).split(',')[0].strip()
            if clean_str.isdigit():
                target_id = int(clean_str)

        if not target_id:
            raise werkzeug.exceptions.NotFound("Identificador de proyecto no válido.")

        project = request.env['slide.project'].sudo().browse(int(target_id))
        if not project.exists():
            raise werkzeug.exceptions.NotFound("Proyecto no encontrado.")

        has_access, err_msg = self._check_project_access(project)
        if not has_access:
            raise AccessError(_("No tiene permisos para acceder o imprimir este proyecto: %s") % (err_msg or 'Acceso denegado'))

        report_action = request.env.ref('custom_quiz_elearning.action_report_slide_project', raise_if_not_found=False)
        if not report_action:
            report_action = request.env['ir.actions.report'].sudo()._get_report_from_name('custom_quiz_elearning.report_slide_project')

        if not report_action:
            raise UserError(_("No se encontró la acción del reporte oficial de proyecto."))

        try:
            pdf_content, _ = report_action.sudo()._render_qweb_pdf([project.id])
        except Exception as e:
            _logger.exception("Error al renderizar el reporte PDF del proyecto %s: %s", project.id, str(e))
            raise UserError(_("Error al generar el documento PDF: %s") % str(e))

        clean_name = re.sub(r'[\\/*?:"<>|]', '_', project.name or 'Proyecto').strip()
        clean_name = re.sub(r'\s+', ' ', clean_name).strip('. ')
        filename = f"Proyecto_{clean_name}_{project.id}.pdf"

        # Configurar modo de visualización o descarga
        disposition_type = 'attachment' if str(download).lower() in ('1', 'true', 'yes') else 'inline'
        headers = [
            ('Content-Type', 'application/pdf'),
            ('Content-Length', str(len(pdf_content))),
            ('Content-Disposition', f'{disposition_type}; filename="{filename}"'),
            ('Cache-Control', 'no-cache, no-store, must-revalidate'),
        ]
        return request.make_response(pdf_content, headers=headers)




