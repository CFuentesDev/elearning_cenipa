# -*- coding: utf-8 -*-
from types import SimpleNamespace
from unittest.mock import patch
from odoo.tests import common, tagged
from ..controllers import main as slides_main_ctrl


@tagged('post_install', '-at_install')
class SlideDuplicateYoutubeTest(common.TransactionCase):
    def setUp(self):
        super().setUp()
        self.course = self.env['slide.channel'].create({
            'name': 'Curso Reutilización Video YouTube',
            'restrict_sequence': True,
        })
        self.controller = slides_main_ctrl.WebsiteSlidesCustom()
        self.youtube_url = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'

    def test_allow_multiple_slides_with_same_youtube_link_in_course(self):
        """Permite crear múltiples clases con el mismo link de YouTube en el mismo curso y previsualizarlas sin bloqueo."""
        Slide = self.env['slide.slide']
        slide_vals_base = {
            'channel_id': self.course.id,
            'url': self.youtube_url,
            'is_published': True,
        }
        if 'slide_category' in Slide._fields:
            slide_vals_base['slide_category'] = 'video'
        else:
            slide_vals_base['slide_type'] = 'video'
            slide_vals_base['document_id'] = 'dQw4w9WgXcQ'

        with patch.object(type(Slide), '_parse_document_url', create=True, return_value={
            'values': {
                'slide_type': 'video',
                'document_id': 'dQw4w9WgXcQ',
                'name': 'Clase 1 YouTube',
            }
        }):
            slide_1 = Slide.create(dict(slide_vals_base, name='Clase 1 - Parte Teórica', sequence=10))
            slide_2 = Slide.create(dict(slide_vals_base, name='Clase 2 - Caso Práctico', sequence=20))

        self.assertTrue(slide_1.exists())
        self.assertTrue(slide_2.exists())
        self.assertNotEqual(slide_1.id, slide_2.id)
        self.assertEqual(slide_1.channel_id, slide_2.channel_id)

        # Verificar que prepare_preview tampoco bloquee cuando ya existen dos clases con ese video
        fake_request = SimpleNamespace(env=self.env)
        preview_fn = getattr(self.controller.prepare_preview, 'original_func', self.controller.prepare_preview)

        if hasattr(Slide, '_find_document_data_from_url') and hasattr(Slide, '_parse_document_url'):
            mocked_preview = {
                'slide_type': 'video',
                'document_id': 'dQw4w9WgXcQ',
                'url_src': 'https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg',
                'title': 'Video Compartido',
                'description': 'Descripción',
            }
            with patch.object(slides_main_ctrl, 'request', fake_request), \
                 patch.object(type(Slide), '_parse_document_url', return_value=mocked_preview):
                res = preview_fn(self.controller, channel_id=self.course.id, url=self.youtube_url)
                self.assertNotIn('error', res)
                self.assertEqual(res.get('document_id'), 'dQw4w9WgXcQ')
        else:
            mocked_meta = ({'name': 'Video Compartido', 'image_url': 'https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg'}, None)
            with patch.object(slides_main_ctrl, 'request', fake_request), \
                 patch.object(type(Slide), '_fetch_external_metadata', return_value=mocked_meta):
                res = preview_fn(self.controller, channel_id=self.course.id, slide_category='video', url=self.youtube_url)
                self.assertNotIn('error', res)
                self.assertNotIn('info', res)
                self.assertEqual(res.get('name'), 'Video Compartido')
