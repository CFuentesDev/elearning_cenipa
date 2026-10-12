# -*- coding: utf-8 -*-
import io
import re
import zipfile
import base64
from datetime import datetime
from odoo import http, fields, _
from odoo.http import request
from odoo.exceptions import AccessError, UserError

def sanitize_path_segment(name, fallback="desconocido"):
    if not name:
        return fallback
    clean = re.sub(r'[\\/*?:"<>|]', '_', str(name).strip())
    clean = re.sub(r'\s+', ' ', clean)
    clean = clean.strip('. ')
    return clean or fallback


class StudentDossierController(http.Controller):

    @http.route('/web/student_documents/download_dossier', type='http', auth='user')
    def download_student_dossier(self, partner_ids=None, doc_ids=None, channel_id=None, **kw):
        user = request.env.user
        is_admin_or_officer = (
            user.has_group('base.group_user') or
            user.has_group('website_slides.group_website_slides_manager')
        )

        if not is_admin_or_officer:
            # Los estudiantes de portal únicamente pueden descargar su propio expediente
            current_partner_id = user.partner_id.id
            if partner_ids and int(partner_ids.split(',')[0]) != current_partner_id:
                raise AccessError(_("No tiene permisos para descargar este expediente."))
            partner_ids = str(current_partner_id)
            doc_ids = None
            channel_id = None

        env = request.env(su=True)
        docs = env['cenipa.student.document']
        course = None

        if channel_id:
            try:
                course = env['slide.channel'].browse(int(channel_id))
                if not course.exists():
                    course = None
            except Exception:
                course = None

        if doc_ids:
            try:
                ids = [int(i.strip()) for i in doc_ids.split(',') if i.strip().isdigit()]
                docs = env['cenipa.student.document'].browse(ids).filtered(lambda d: d.attachment_id and d.attachment_id.datas)
            except Exception:
                docs = env['cenipa.student.document']
        elif partner_ids:
            try:
                p_ids = [int(i.strip()) for i in partner_ids.split(',') if i.strip().isdigit()]
                docs = env['cenipa.student.document'].search([
                    ('partner_id', 'in', p_ids),
                    ('attachment_id', '!=', False)
                ]).filtered(lambda d: d.attachment_id and d.attachment_id.datas)
            except Exception:
                docs = env['cenipa.student.document']
        elif channel_id and course:
            p_ids = course.channel_partner_ids.mapped('partner_id').ids
            docs = env['cenipa.student.document'].search([
                ('partner_id', 'in', p_ids),
                ('attachment_id', '!=', False)
            ]).filtered(lambda d: d.attachment_id and d.attachment_id.datas)

        if not docs:
            raise UserError(_("No se encontraron documentos adjuntos para descargar en la selección especificada."))

        # Construcción del archivo ZIP en memoria
        zip_buffer = io.BytesIO()
        partners = docs.mapped('partner_id')
        is_single_student = len(partners) == 1

        with zipfile.ZipFile(zip_buffer, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
            used_paths = set()
            for doc in docs:
                attachment = doc.attachment_id
                if not attachment or not attachment.datas:
                    continue

                try:
                    raw_data = base64.b64decode(attachment.datas)
                except Exception:
                    continue

                # Carpetas y archivos
                state_name = sanitize_path_segment(doc.partner_state_id.name or 'Sin_Estado', 'Sin_Estado')
                
                cedula = sanitize_path_segment(doc.partner_id.cenipa_id_card or doc.partner_id.vat or f'ID_{doc.partner_id.id}', 'SC')
                student_name = sanitize_path_segment(doc.partner_id.name, 'Estudiante')
                student_folder = f"{cedula} - {student_name}"

                doc_type_name = sanitize_path_segment(doc.document_type_id.name, 'Documento')
                original_filename = doc.file_name or 'archivo.pdf'
                ext = original_filename.rsplit('.', 1)[-1].lower() if '.' in original_filename else 'pdf'
                base_file_name = f"{doc_type_name}.{ext}"

                if is_single_student:
                    # Expediente_V12345678_Juan_Perez/01_Cedula.pdf
                    folder_path = f"Expediente_{student_folder}"
                else:
                    if course:
                        course_folder = sanitize_path_segment(f"Expedientes_{course.name}", 'Expedientes_Curso')
                        folder_path = f"{course_folder}/{state_name}/{student_folder}"
                    else:
                        folder_path = f"Expedientes_CENIPA/{state_name}/{student_folder}"

                archive_path = f"{folder_path}/{base_file_name}"
                
                # Evitar colisión de nombres
                count = 1
                while archive_path in used_paths:
                    archive_path = f"{folder_path}/{doc_type_name}_{count}.{ext}"
                    count += 1

                used_paths.add(archive_path)
                zf.writestr(archive_path, raw_data)

        zip_data = zip_buffer.getvalue()
        today_str = datetime.now().strftime('%Y%m%d_%H%M')

        if is_single_student:
            student_clean = sanitize_path_segment(partners[0].name, 'Estudiante')
            cedula_clean = sanitize_path_segment(partners[0].cenipa_id_card or partners[0].vat or 'SC', 'SC')
            download_name = f"Expediente_{cedula_clean}_{student_clean}.zip"
        elif course:
            course_clean = sanitize_path_segment(course.name, 'Curso')
            download_name = f"Expedientes_{course_clean}_{today_str}.zip"
        else:
            download_name = f"Expedientes_Estudiantes_CENIPA_{today_str}.zip"

        headers = [
            ('Content-Type', 'application/zip'),
            ('Content-Disposition', f'attachment; filename="{download_name}"'),
            ('Content-Length', str(len(zip_data))),
        ]
        return request.make_response(zip_data, headers=headers)
