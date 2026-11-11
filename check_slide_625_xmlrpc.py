#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de Diagnóstico XML-RPC para Material de Apoyo (Slide 625) en Odoo CENIPA.
Verifica:
1. Datos de la lección 625 (tipo, publicación, adjuntos, tamaño, privacidad).
2. Datos del curso y estado de 'Forzar Prelación' (restrict_sequence).
3. Secuencia de lecciones del curso y lección previa que bloquea a los alumnos.
4. Conteo de estudiantes bloqueados vs completados.
"""

import sys
import os
import argparse
import xmlrpc.client
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger("CenipaXMLRPC")

def parse_args():
    parser = argparse.ArgumentParser(description='Diagnosticar Slide 625 vía Odoo XML-RPC.')
    parser.add_argument('--url', default=os.getenv('ODOO_URL', 'http://24.144.89.60:8069'), help='URL de Odoo (default: http://24.144.89.60:8069)')
    parser.add_argument('--db', default=os.getenv('ODOO_DB', 'main'), help='Base de datos (default: main)')
    parser.add_argument('--user', default=os.getenv('ODOO_USER', 'admin'), help='Usuario / Email de Odoo')
    parser.add_argument('--password', default=os.getenv('ODOO_PASSWORD', ''), help='Contraseña de usuario')
    parser.add_argument('--slide_id', type=int, default=625, help='ID de la lección a diagnosticar (default: 625)')
    return parser.parse_args()

def main():
    args = parse_args()
    if not args.password:
        print("\n⚠️  Por favor ingresa la contraseña de Odoo:")
        import getpass
        args.password = getpass.getpass("Password: ")

    logger.info(f"Conectando a {args.url} (DB: {args.db}, Usuario: {args.user})...")
    common = xmlrpc.client.ServerProxy(f'{args.url}/xmlrpc/2/common')
    
    try:
        uid = common.authenticate(args.db, args.user, args.password, {})
    except Exception as e:
        logger.error(f"Error de conexión con el servidor Odoo: {e}")
        sys.exit(1)

    if not uid:
        logger.error("❌ Credenciales inválidas. Verifica tu usuario y contraseña de Odoo.")
        sys.exit(1)

    logger.info(f"✅ Autenticado exitosamente en Odoo. UID: {uid}")
    models = xmlrpc.client.ServerProxy(f'{args.url}/xmlrpc/2/object')

    def execute(model, method, m_args=None, m_kwargs=None):
        if m_args is None: m_args = []
        if m_kwargs is None: m_kwargs = {}
        return models.execute_kw(args.db, uid, args.password, model, method, m_args, m_kwargs)

    # 1. Leer información de la lección
    print(f"\n=======================================================")
    print(f" 🔍 1. INFORMACIÓN DE LA LECCIÓN (ID: {args.slide_id})")
    print(f"=======================================================")
    
    slides = execute('slide.slide', 'read', [[args.slide_id]], {
        'fields': [
            'id', 'name', 'slide_type', 'sequence', 'is_published', 'active',
            'channel_id', 'is_category', 'category_id', 'is_preview',
            'document_id', 'url', 'mime_type'
        ]
    })

    if not slides:
        print(f"❌ La lección con ID {args.slide_id} no existe en la base de datos.")
        sys.exit(1)

    slide = slides[0]
    print(f"• Nombre: {slide.get('name')}")
    print(f"• Tipo de contenido: {slide.get('slide_type')}")
    print(f"• Secuencia: {slide.get('sequence')}")
    print(f"• Publicado: {'✅ Sí' if slide.get('is_published') else '❌ No (Despublicado)'}")
    print(f"• Activo: {'✅ Sí' if slide.get('active') else '❌ No (Archivado)'}")
    
    channel_info = slide.get('channel_id')
    channel_id = channel_info[0] if channel_info else None
    print(f"• Curso Asociado: {channel_info[1] if channel_info else 'Ninguno'} (ID: {channel_id})")

    # 2. Diagnóstico del Curso y Prelación
    if channel_id:
        print(f"\n=======================================================")
        print(f" 📚 2. ESTADO DEL CURSO Y PRELACIÓN")
        print(f"=======================================================")
        
        channel = execute('slide.channel', 'read', [[channel_id]], {
            'fields': ['id', 'name', 'restrict_sequence', 'is_published', 'members_count', 'enroll']
        })[0]

        has_prelacion = channel.get('restrict_sequence', False)
        print(f"• Curso: {channel.get('name')}")
        print(f"• Forzar Prelación: {'🔒 ACTIVA (Bloquea lecciones si no se completa la previa)' if has_prelacion else '🔓 DESACTIVADA (Acceso libre)'}")
        print(f"• Total Estudiantes Inscritos: {channel.get('members_count', 0)}")

        # 3. Mapeo de la Secuencia de Lecciones
        all_slides = execute('slide.slide', 'search_read', [
            [('channel_id', '=', channel_id), ('is_published', '=', True), ('is_category', '=', False)]
        ], {'fields': ['id', 'name', 'sequence', 'slide_type'], 'order': 'sequence asc, id asc'})

        print(f"\nOrden de Lecciones en el Curso:")
        prev_slide = None
        for idx, s in enumerate(all_slides):
            is_target = (s['id'] == args.slide_id)
            flag = " 👈 [LECCIÓN AFECTADA]" if is_target else ""
            print(f"  {idx+1:02d}. [ID {s['id']}] (Seq: {s['sequence']}) [{s['slide_type']}] {s['name']}{flag}")
            if is_target and idx > 0:
                prev_slide = all_slides[idx-1]

        # 4. Evaluación de Bloqueo
        if has_prelacion and prev_slide:
            print(f"\n=======================================================")
            print(f" ⚠️  3. ANÁLISIS DE BLOQUEO POR PRELACIÓN")
            print(f"=======================================================")
            print(f"Lección Requisito Inmediato Previo: ID {prev_slide['id']} - \"{prev_slide['name']}\"")
            
            completed_prev = execute('slide.slide.partner', 'search_count', [
                [('slide_id', '=', prev_slide['id']), ('completed', '=', True)]
            ])
            total_members = channel.get('members_count', 0)
            blocked_count = max(0, total_members - completed_prev)

            print(f"• Estudiantes que COMPLETARON la lección previa: {completed_prev}")
            print(f"• Estudiantes BLOQUEADOS sin acceso al Material 625: {blocked_count}")
            
            if blocked_count > 0:
                print(f"\n👉 DIAGNÓSTICO: Hay {blocked_count} participantes bloqueados porque el sistema les exige completar primero la lección '{prev_slide['name']}'.")

    # 5. Archivos Adjuntos
    print(f"\n=======================================================")
    print(f" 📎 4. ARCHIVOS ADJUNTOS (ir.attachment)")
    print(f"=======================================================")
    attachments = execute('ir.attachment', 'search_read', [
        [('res_model', '=', 'slide.slide'), ('res_id', '=', args.slide_id)]
    ], {'fields': ['id', 'name', 'mimetype', 'file_size', 'public', 'type']})

    if not attachments:
        print("⚠️  No hay registros en ir.attachment vinculados directamente a esta slide.")
    else:
        for att in attachments:
            size_kb = round(att.get('file_size', 0) / 1024, 2)
            is_pub = att.get('public', False)
            print(f"• Adjunto ID {att['id']}: \"{att.get('name')}\" | {size_kb} KB | Tipo: {att.get('mimetype')} | Público: {'✅ Sí' if is_pub else '❌ No (Privado)'}")
            if not is_pub:
                print(f"  ⚠️  ALERTA: El adjunto {att['id']} es PRIVADO. Los estudiantes del portal no podrán descargarlo.")

    print(f"\n=======================================================\n")

if __name__ == '__main__':
    main()
