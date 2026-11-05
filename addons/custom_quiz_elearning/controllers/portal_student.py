# -*- coding: utf-8 -*-
import base64
import json
import logging
import time
import psycopg2
import werkzeug.urls
from odoo.addons.web_drivers.validation import validate_model_values

_logger = logging.getLogger(__name__)
from odoo import http, fields, _
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal

class CenipaStudentPortal(CustomerPortal):

    @http.route(['/my/account'], type='http', auth='user', website=True)
    def account(self, **kw):
        """Redirigir la cuenta nativa de Odoo al panel integral de estudiante"""
        return request.redirect('/my/student/profile')

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        partner = request.env.user.partner_id
        if 'student_docs_count' in counters:
            values['student_docs_count'] = len(partner.cenipa_student_document_ids)
        if 'student_courses_count' in counters:
            values['student_courses_count'] = request.env['slide.channel.partner'].sudo().search_count([
                ('partner_id', '=', partner.id)
            ])
        return values

    @http.route(['/my/student/profile'], type='http', auth='user', website=True)
    def portal_my_student_profile(self, **kw):
        partner = request.env.user.partner_id
        
        # 1. Documentos y Recaudos
        doc_types = request.env['cenipa.student.document.type'].sudo().search([], order='sequence, id')
        student_docs = partner.sudo().cenipa_student_document_ids
        docs_by_type = {doc.document_type_id.id: doc for doc in student_docs}

        # 2. Cursos Inscritos, Calificaciones y Progreso Académico
        channel_partners = request.env['slide.channel.partner'].sudo().search([
            ('partner_id', '=', partner.id)
        ], order='create_date desc')

        courses_academic_data = []
        for cp in channel_partners:
            channel = cp.channel_id
            
            # Calificaciones de quizzes del curso
            course_quiz_grades = request.env['slide.quiz.grade'].sudo().search([
                ('channel_id', '=', channel.id),
                ('partner_id', '=', partner.id)
            ], order='id asc')
            
            # Lecciones evaluables
            evaluable_slides = channel.slide_ids.filtered(lambda s: s.active and s.is_published and not s.is_category and (s.slide_type == 'quiz' or bool(s.question_ids)))
            grades_by_slide = {g.slide_id.id: g for g in course_quiz_grades}
            
            activities = []
            for s in evaluable_slides:
                g = grades_by_slide.get(s.id)
                activities.append({
                    'slide_id': s.id,
                    'name': s.name,
                    'is_graded': bool(g),
                    'grade': g.grade if g else 0.0,
                    'attempts': g.attempt_count if g else 0,
                    'date': g.create_date.strftime('%d/%m/%Y %H:%M') if g and g.create_date else False,
                    'is_approved': g.grade >= 10.0 if g else False,
                })
            
            # Incluir notas de slides que ya no tienen el flag pero tienen registro
            for g in course_quiz_grades:
                if g.slide_id.id not in [a['slide_id'] for a in activities]:
                    activities.append({
                        'slide_id': g.slide_id.id,
                        'name': g.slide_id.name,
                        'is_graded': True,
                        'grade': g.grade,
                        'attempts': g.attempt_count,
                        'date': g.create_date.strftime('%d/%m/%Y %H:%M') if g.create_date else False,
                        'is_approved': g.grade >= 10.0,
                    })
            
            # Proyectos asociados
            projects = cp.project_ids or request.env['slide.project'].sudo().search([
                ('channel_id', '=', channel.id),
                '|', ('leader_id', '=', cp.id), ('participant_ids', 'in', [cp.id])
            ])
            
            # Calcular progreso real
            total_slides_count = channel.total_slides or len(channel.slide_ids.filtered(lambda s: s.is_published and not s.is_category))
            completed_slides_count = request.env['slide.slide.partner'].sudo().search_count([
                ('channel_id', '=', channel.id),
                ('partner_id', '=', partner.id),
                ('completed', '=', True)
            ])
            
            calc_progress = round(cp.completion or 0)
            if cp.completed:
                calc_progress = 100
            else:
                progress_candidates = [calc_progress]
                if total_slides_count > 0 and completed_slides_count > 0:
                    progress_candidates.append(round((completed_slides_count / total_slides_count) * 100))
                if len(activities) > 0 and len(course_quiz_grades) > 0:
                    progress_candidates.append(round((len(course_quiz_grades) / len(activities)) * 100))
                calc_progress = min(100, max(progress_candidates))
            
            avg_grade = round(sum(g.grade for g in course_quiz_grades) / len(course_quiz_grades), 2) if course_quiz_grades else None
            
            courses_academic_data.append({
                'channel_partner': cp,
                'channel': channel,
                'progress': calc_progress,
                'completed': cp.completed or calc_progress >= 100,
                'avg_grade': avg_grade,
                'total_evaluable': len(activities),
                'graded_count': len(course_quiz_grades),
                'activities': activities,
                'projects': projects,
            })

        # 3. Ubicaciones, Municipios y Parroquias
        countries = request.env['res.country'].sudo().search([])
        default_country = request.env['res.country'].sudo().search([('code', '=', 'VE')], limit=1)
        partner_country = partner.country_id or default_country
        states = partner_country.state_ids if partner_country else request.env['res.country.state']
        
        all_munis = request.env['res.country.municipality'].sudo().search([], order='name')
        munis_data = [{
            'id': m.id,
            'name': m.name,
            'state_id': m.state_id.id if m.state_id else 0,
        } for m in all_munis]

        all_parishes = request.env['res.country.parish'].sudo().search([], order='name')
        parishes_data = [{
            'id': p.id,
            'name': p.name,
            'municipality_id': p.municipality_id.id if p.municipality_id else 0,
            'state_id': p.municipality_id.state_id.id if p.municipality_id and p.municipality_id.state_id else 0,
        } for p in all_parishes]

        current_municipality_id = (
            (hasattr(partner, 'user_municipality_id') and partner.user_municipality_id.id) or
            (hasattr(request.env.user, 'custom_municipality_id') and request.env.user.custom_municipality_id.id) or
            False
        )

        current_parish_id = (
            (hasattr(partner, 'user_parish_id') and partner.user_parish_id.id) or
            (hasattr(request.env.user, 'custom_parish_id') and request.env.user.custom_parish_id.id) or
            False
        )

        # 4. Opciones de Ente de Adscripción desde web_drivers / res.users / res.partner
        entity_options = []
        if 'user_entity_sel' in request.env['res.partner']._fields:
            sel = request.env['res.partner']._fields['user_entity_sel'].selection
            entity_options = sel(partner) if callable(sel) else sel
        elif 'entity_sel' in request.env['res.users']._fields:
            sel = request.env['res.users']._fields['entity_sel'].selection
            entity_options = sel(request.env.user) if callable(sel) else sel
        if not entity_options:
            entity_options = [
                ("mpppa", "MPPPA"), 
                ("insopesca", "INSOPESCA"), 
                ("corpesca", "CORPESCA"), 
                ("fonpesca", "FONPESCA"), 
                ("cenipa", "CENIPA"), 
                ("pescalba", "PESCALBA"), 
                ("juventud_pesquera", "Juventud Pesquera"), 
                ("conppa", "CONPPA"), 
                ("cooperativa", "Cooperativa"), 
                ("movimiento_estudiantil", "Movimiento Estudiantil"), 
                ("consejo_comunal", "Consejo Comunal")
            ]

        current_entity_val = (
            getattr(partner, 'cenipa_ente_adscripcion', False) or
            getattr(partner, 'user_entity_sel', False) or
            getattr(request.env.user, 'entity_sel', False) or
            ''
        )

        values = {
            'partner': partner,
            'doc_types': doc_types,
            'docs_by_type': docs_by_type,
            'student_docs': student_docs,
            'channel_partners': channel_partners,
            'courses_academic_data': courses_academic_data,
            'countries': countries,
            'states': states,
            'munis_data_json': json.dumps(munis_data),
            'current_municipality_id': current_municipality_id,
            'parishes_data_json': json.dumps(parishes_data),
            'current_parish_id': current_parish_id,
            'entity_options': entity_options,
            'current_entity_val': current_entity_val,
            'selected_country': partner_country,
            'page_name': 'student_profile',
            'active_tab': kw.get('tab', 'personal'),
            'success_msg': kw.get('success_msg', False),
            'error_msg': kw.get('error_msg', False),
            'is_gate': bool(kw.get('gate')),
            'redirect_url': kw.get('redirect', '') if (kw.get('redirect') and kw.get('redirect').startswith('/') and not kw.get('redirect').startswith('//')) else '',
            'missing_profile_fields': partner.get_missing_student_profile_fields() if hasattr(partner, 'get_missing_student_profile_fields') else [],
        }
        return request.render('custom_quiz_elearning.portal_my_student_profile', values)

    @http.route(['/my/student/update_profile'], type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def portal_update_student_profile(self, **post):
        partner = request.env.user.partner_id
        user = request.env.user
        
        try:
            with request.env.cr.savepoint():
                user_vals = {}
                first_name = (post.get('cenipa_first_name') or '').strip()
                middle_name = (post.get('cenipa_middle_name') or '').strip()
                last_name = (post.get('cenipa_last_name') or '').strip()
                second_last_name = (post.get('cenipa_second_last_name') or '').strip()

                full_name = " ".join(filter(None, [first_name, middle_name, last_name, second_last_name]))
                if not full_name:
                    full_name = post.get('name', partner.name)

                selected_entity = post.get('cenipa_ente_adscripcion') or post.get('user_entity_sel') or partner.cenipa_ente_adscripcion

                write_vals = {
                    'name': full_name,
                    'cenipa_first_name': first_name,
                    'cenipa_middle_name': middle_name,
                    'cenipa_last_name': last_name,
                    'cenipa_second_last_name': second_last_name,
                    'phone': post.get('phone', partner.phone),
                    'mobile': post.get('mobile', partner.mobile),
                    'street': post.get('street', partner.street),
                    'city': post.get('city', partner.city),
                    'cenipa_id_card_prefix': post.get('cenipa_id_card_prefix', partner.cenipa_id_card_prefix or 'V'),
                    'cenipa_id_card': post.get('cenipa_id_card', partner.cenipa_id_card),
                    'cenipa_gender': post.get('cenipa_gender', partner.cenipa_gender),
                    'cenipa_profession': post.get('cenipa_profession', partner.cenipa_profession),
                    'cenipa_ente_adscripcion': selected_entity,
                    'cenipa_institution': post.get('cenipa_institution', partner.cenipa_institution),
                    'cenipa_academic_level': post.get('cenipa_academic_level', partner.cenipa_academic_level),
                    'emergency_contact_name': post.get('emergency_contact_name', partner.emergency_contact_name),
                    'emergency_contact_phone': post.get('emergency_contact_phone', partner.emergency_contact_phone),
                }

                legacy_entities = dict(user._fields['entity_sel']._description_selection(request.env))
                if hasattr(partner, 'user_entity_sel') and selected_entity in legacy_entities:
                    write_vals['user_entity_sel'] = selected_entity

                # Municipio
                muni_val = post.get('municipality_id') or post.get('custom_municipality_id') or post.get('user_municipality_id')
                if muni_val:
                    m_id = int(muni_val)
                    if hasattr(partner, 'user_municipality_id'):
                        write_vals['user_municipality_id'] = m_id
                    if hasattr(user, 'custom_municipality_id'):
                        user_vals['custom_municipality_id'] = m_id

                # Parroquia
                parish_val = post.get('parish_id') or post.get('custom_parish_id') or post.get('user_parish_id')
                if parish_val:
                    p_id = int(parish_val)
                    if hasattr(partner, 'user_parish_id'):
                        write_vals['user_parish_id'] = p_id
                    if hasattr(user, 'custom_parish_id'):
                        user_vals['custom_parish_id'] = p_id

                if post.get('country_id'):
                    write_vals['country_id'] = int(post.get('country_id'))
                if post.get('state_id'):
                    write_vals['state_id'] = int(post.get('state_id'))
                if post.get('cenipa_birthdate'):
                    write_vals['cenipa_birthdate'] = post.get('cenipa_birthdate')

                if hasattr(user, 'entity_sel') and selected_entity in legacy_entities:
                    user_vals['entity_sel'] = selected_entity

                # Validate all values before making either write.
                validate_model_values(request.env, 'res.partner', write_vals)
                validate_model_values(request.env, 'res.users', user_vals)
                validate_model_values(request.env, 'res.users', {
                    'custom_country_id': write_vals.get('country_id', partner.country_id.id),
                    'custom_state_id': write_vals.get('state_id', partner.state_id.id),
                    'custom_municipality_id': user_vals.get('custom_municipality_id', user.custom_municipality_id.id),
                    'custom_parish_id': user_vals.get('custom_parish_id', user.custom_parish_id.id),
                })
                max_retries = 3
                for attempt in range(max_retries):
                    try:
                        with request.env.cr.savepoint():
                            if user_vals:
                                user.sudo().write(user_vals)
                            partner.sudo().write(write_vals)
                        break
                    except psycopg2.errors.SerializationFailure:
                        _logger.warning("Falla de concurrencia al actualizar perfil de estudiante %s (intento %s/%s). Reintentando...", partner.id, attempt + 1, max_retries)
                        if attempt == max_retries - 1:
                            raise
                        time.sleep(0.15 * (attempt + 1))

                # Si venía de una lección o curso bloqueado y ya completó la ficha, retornarlo fluidamente
                raw_redirect = post.get('redirect')
                redirect_url = raw_redirect if (raw_redirect and raw_redirect.startswith('/') and not raw_redirect.startswith('//')) else None
                if redirect_url and partner.is_student_profile_completed:
                    return request.redirect(redirect_url)

                return request.redirect('/my/student/profile?tab=personal&success_msg=1')
        except Exception:
            _logger.exception('Student profile update failed')
            raw_redirect = post.get('redirect')
            safe_redirect = raw_redirect if (raw_redirect and raw_redirect.startswith('/') and not raw_redirect.startswith('//')) else None
            redirect_param = ('&redirect=' + werkzeug.urls.url_quote(safe_redirect)) if safe_redirect else ''
            gate_param = '&gate=1' if safe_redirect else ''
            return request.redirect('/my/student/profile?tab=personal&error_msg=Revise+los+datos+introducidos.' + gate_param + redirect_param)

    @http.route(['/my/student/upload_document'], type='http', auth='user', methods=['POST'], website=True, csrf=True)
    def portal_upload_student_document(self, **post):
        """Sube un documento y lo asocia al estudiante de forma segura y atómica"""
        partner = request.env.user.partner_id
        
        try:
            with request.env.cr.savepoint():
                doc_type_id = post.get('doc_type_id') or request.httprequest.form.get('doc_type_id')
                file = request.httprequest.files.get('file') or post.get('file')

                if not doc_type_id:
                    return request.make_response(json.dumps({
                        'success': False,
                        'message': 'No se ha seleccionado el tipo de documento.'
                    }), headers=[('Content-Type', 'application/json')])

                if not file or not hasattr(file, 'read'):
                    return request.make_response(json.dumps({
                        'success': False,
                        'message': 'No se ha recibido ningún archivo válido.'
                    }), headers=[('Content-Type', 'application/json')])

                doc_type = request.env['cenipa.student.document.type'].sudo().browse(int(doc_type_id))
                if not doc_type.exists():
                    return request.make_response(json.dumps({
                        'success': False,
                        'message': 'Tipo de documento no válido.'
                    }), headers=[('Content-Type', 'application/json')])

                # Buscar si ya existe un documento de este tipo
                existing_doc = request.env['cenipa.student.document'].sudo().search([
                    ('partner_id', '=', partner.id),
                    ('document_type_id', '=', doc_type.id)
                ], limit=1)

                if existing_doc and existing_doc.state == 'approved':
                    return request.make_response(json.dumps({
                        'success': False,
                        'message': 'Este documento ya ha sido aprobado por la administración y no puede modificarse.'
                    }), headers=[('Content-Type', 'application/json')])

                filename = getattr(file, 'filename', 'documento') or 'documento'
                max_bytes = min(int(doc_type.max_size_mb * 1024 * 1024), 25 * 1024 * 1024)
                file_content = file.read(max_bytes + 1)

                # Validar tamaño
                if len(file_content) > max_bytes:
                    return request.make_response(json.dumps({
                        'success': False,
                        'message': f'El archivo supera el límite permitido de {doc_type.max_size_mb} MB.'
                    }), headers=[('Content-Type', 'application/json')])

                # Validar extensión
                ext = filename.split('.')[-1].lower() if '.' in filename else ''
                allowed = [e.strip().lower() for e in (doc_type.allowed_extensions or '').split(',') if e.strip()]
                if allowed and ext not in allowed:
                    return request.make_response(json.dumps({
                        'success': False,
                        'message': f'Extensión .{ext} no permitida. Formatos válidos: {", ".join(allowed)}'
                    }), headers=[('Content-Type', 'application/json')])

                # Never accept active XML/HTML content as student documents.
                signatures = {'pdf': b'%PDF-', 'png': b'\x89PNG\r\n\x1a\n', 'jpg': b'\xff\xd8\xff', 'jpeg': b'\xff\xd8\xff'}
                if ext not in signatures or not file_content.startswith(signatures[ext]) or len(filename) > 255:
                    return request.make_response(json.dumps({'success': False, 'message': 'Seleccione un archivo PDF, PNG o JPEG válido.'}), headers=[('Content-Type', 'application/json')])

                # Crear o actualizar el adjunto ir.attachment
                encoded_content = base64.b64encode(file_content).decode('ascii')
                attachment = request.env['ir.attachment'].sudo().create({
                    'name': filename,
                    'datas': encoded_content,
                    'res_model': 'cenipa.student.document',
                    'res_id': existing_doc.id if existing_doc else 0,
                    'type': 'binary',
                    'public': False
                })

                if existing_doc:
                    existing_doc.write({
                        'attachment_id': attachment.id,
                        'state': 'pending',
                        'rejection_reason': False,
                        'rejection_reason_id': False,
                        'upload_date': fields.Datetime.now()
                    })
                    doc_record = existing_doc
                else:
                    doc_record = request.env['cenipa.student.document'].sudo().create({
                        'partner_id': partner.id,
                        'document_type_id': doc_type.id,
                        'attachment_id': attachment.id,
                        'state': 'pending',
                        'upload_date': fields.Datetime.now()
                    })
                    attachment.write({'res_id': doc_record.id})

                return request.make_response(json.dumps({
                    'success': True,
                    'message': f'Documento "{doc_type.name}" cargado exitosamente. Ahora está en revisión.',
                    'doc_id': doc_record.id,
                    'file_name': filename,
                    'state': 'pending',
                    'state_label': 'En Revisión'
                }), headers=[('Content-Type', 'application/json')])

        except Exception:
            _logger.exception('Student document upload failed')
            return request.make_response(json.dumps({
                'success': False,
                'message': 'No se pudo procesar el archivo. Revise los datos e inténtelo nuevamente.'
            }), headers=[('Content-Type', 'application/json')])

    @http.route(['/my/student/delete_document'], type='json', auth='user', website=True)
    def portal_delete_student_document(self, doc_id):
        partner = request.env.user.partner_id
        doc = request.env['cenipa.student.document'].sudo().browse(int(doc_id))
        
        if not doc.exists() or doc.partner_id.id != partner.id:
            return {'success': False, 'message': 'Documento no encontrado o no autorizado.'}
            
        if doc.state == 'approved':
            return {'success': False, 'message': 'No puede eliminar un documento ya aprobado.'}

        doc.sudo().unlink()
        return {'success': True, 'message': 'Documento eliminado correctamente.'}
