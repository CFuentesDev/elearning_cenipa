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
            return request.make_response(
                """<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Aviso - Expedientes Estudiantiles</title>
    <link rel="stylesheet" href="/web/static/lib/bootstrap/css/bootstrap.css">
    <style>
        body { background-color: #f8f9fa; display: flex; align-items: center; justify-content: center; height: 100vh; font-family: sans-serif; }
        .card { max-width: 480px; width: 90%; border-radius: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.1); border: 1px solid #dee2e6; }
    </style>
</head>
<body>
    <div class="card p-4 text-center bg-white">
        <div class="text-warning mb-3">
            <svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" fill="currentColor" class="bi bi-exclamation-triangle" viewBox="0 0 16 16">
                <path d="M7.938 2.016A.13.13 0 0 1 8.002 2a.13.13 0 0 1 .063.016.146.146 0 0 1 .054.057l6.857 11.667c.036.06.035.124.002.183a.163.163 0 0 1-.054.06.116.116 0 0 1-.066.017H1.146a.115.115 0 0 1-.066-.017.163.163 0 0 1-.054-.06c-.033-.059-.034-.123.002-.183L7.884 2.073a.147.147 0 0 1 .054-.057zm1.044-.45a1.13 1.13 0 0 0-1.96 0L.165 13.233c-.457.778.091 1.767.98 1.767h13.713c.889 0 1.438-.99.98-1.767L8.982 1.566z"/>
                <path d="M7.002 12a1 1 0 1 1 2 0 1 1 0 0 1-2 0zM7.1 5.995a.905.905 0 1 1 1.8 0l-.35 3.507a.552.552 0 0 1-1.1 0L7.1 5.995z"/>
            </svg>
        </div>
        <h4 class="card-title text-dark">Sin Archivos Disponibles</h4>
        <p class="text-muted mt-2">No se encontraron documentos adjuntos físicos para descargar en la selección especificada.</p>
        <div class="mt-3">
            <button onclick="window.history.back();" class="btn btn-primary px-4">Volver</button>
        </div>
    </div>
</body>
</html>""",
                headers=[('Content-Type', 'text/html; charset=utf-8')]
            )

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
