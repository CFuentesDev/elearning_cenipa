import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock


def _load_main_controller():
    """Carga aislada de addons/custom_quiz_elearning/controllers/main.py con dobles mínimos de Odoo."""
    saved = {name: sys.modules.get(name) for name in list(sys.modules) if name == 'odoo' or name.startswith('odoo.') or name.startswith('werkzeug')}

    try:
        odoo_mod = types.ModuleType('odoo')
        http_mod = types.ModuleType('odoo.http')
        fields_mod = types.ModuleType('odoo.fields')
        exceptions_mod = types.ModuleType('odoo.exceptions')
        addons_mod = types.ModuleType('odoo.addons')
        ws_mod = types.ModuleType('odoo.addons.website_slides')
        ws_ctrl_mod = types.ModuleType('odoo.addons.website_slides.controllers')
        ws_main_mod = types.ModuleType('odoo.addons.website_slides.controllers.main')
        web_mod = types.ModuleType('odoo.addons.web')
        web_ctrl_mod = types.ModuleType('odoo.addons.web.controllers')
        web_main_mod = types.ModuleType('odoo.addons.web.controllers.main')

        def route(*args, **kwargs):
            def decorator(fn):
                fn._route_args = args
                fn._route_kwargs = kwargs
                return fn
            return decorator

        class Controller:
            pass

        class WebsiteSlides(Controller):
            def prepare_preview(self, channel_id, slide_category, url=None):
                return {
                    'name': 'Video Existente Odoo 18',
                    'image_url': 'https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg',
                    'info': 'This video already exists in this channel on the following content: Clase 1',
                }

        class Database(Controller):
            pass

        class UserError(Exception):
            pass

        http_mod.route = route
        http_mod.Controller = Controller
        http_mod.request = MagicMock()
        exceptions_mod.UserError = UserError
        ws_main_mod.WebsiteSlides = WebsiteSlides
        web_main_mod.Database = Database

        odoo_mod.http = http_mod
        odoo_mod.fields = fields_mod
        odoo_mod._ = lambda s, *args: (s % args if args else s)

        if 'werkzeug' not in sys.modules:
            werkzeug_mod = types.ModuleType('werkzeug')
            werkzeug_urls = types.ModuleType('werkzeug.urls')
            werkzeug_wrappers = types.ModuleType('werkzeug.wrappers')
            werkzeug_mod.urls = werkzeug_urls
            werkzeug_mod.wrappers = werkzeug_wrappers
            sys.modules['werkzeug'] = werkzeug_mod
            sys.modules['werkzeug.urls'] = werkzeug_urls
            sys.modules['werkzeug.wrappers'] = werkzeug_wrappers

        for name, mod in {
            'odoo': odoo_mod,
            'odoo.http': http_mod,
            'odoo.fields': fields_mod,
            'odoo.exceptions': exceptions_mod,
            'odoo.addons': addons_mod,
            'odoo.addons.website_slides': ws_mod,
            'odoo.addons.website_slides.controllers': ws_ctrl_mod,
            'odoo.addons.website_slides.controllers.main': ws_main_mod,
            'odoo.addons.web': web_mod,
            'odoo.addons.web.controllers': web_ctrl_mod,
            'odoo.addons.web.controllers.main': web_main_mod,
        }.items():
            sys.modules[name] = mod

        ctrl_path = Path(__file__).parents[1] / 'addons/custom_quiz_elearning/controllers/main.py'
        spec = importlib.util.spec_from_file_location('cenipa_custom_main_ctrl', ctrl_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        for name in list(sys.modules):
            if (name == 'odoo' or name.startswith('odoo.')) and name not in saved:
                del sys.modules[name]
        for name, orig in saved.items():
            if orig is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = orig


class SlidePreparePreviewTest(unittest.TestCase):
    def setUp(self):
        self.main_mod = _load_main_controller()
        self.controller = self.main_mod.WebsiteSlidesCustom()

    def test_odoo15_allows_duplicate_youtube_url_in_same_channel(self):
        """Escenario 1: Aunque el video ya exista en el curso, prepare_preview no bloquea ni consulta existing_slide."""
        slide_model = MagicMock()
        slide_model._find_document_data_from_url.return_value = ('youtube', 'dQw4w9WgXcQ')
        slide_model._parse_document_url.return_value = {
            'slide_type': 'video',
            'document_id': 'dQw4w9WgXcQ',
            'completion_time': 0.25,
            'url_src': 'https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg',
            'title': 'Clase Magistral Acuicultura',
            'description': 'Contenido del curso',
        }
        self.main_mod.request.env = {'slide.slide': slide_model}

        res = self.controller.prepare_preview(
            url='https://www.youtube.com/watch?v=dQw4w9WgXcQ',
            channel_id=12,
        )

        self.assertNotIn('error', res)
        self.assertNotIn('info', res)
        self.assertEqual(res['document_id'], 'dQw4w9WgXcQ')
        self.assertEqual(res['title'], 'Clase Magistral Acuicultura')
        slide_model.search.assert_not_called()

    def test_odoo15_rejects_invalid_non_youtube_url(self):
        """Escenario 2: Si la URL no es válida de YouTube / Google Docs, conserva el error de validación."""
        slide_model = MagicMock()
        slide_model._find_document_data_from_url.return_value = (None, False)
        self.main_mod.request.env = {'slide.slide': slide_model}

        res = self.controller.prepare_preview(
            url='https://dominio-invalido.org/video.mp4',
            channel_id=12,
        )

        self.assertIn('error', res)
        slide_model._parse_document_url.assert_not_called()

    def test_odoo15_propagates_external_parse_error(self):
        """Si la API externa de YouTube reporta video inexistente o inaccesible, propaga el error."""
        slide_model = MagicMock()
        slide_model._find_document_data_from_url.return_value = ('youtube', '00000000000')
        slide_model._parse_document_url.return_value = {'error': 'Please enter valid Youtube or Google Doc URL'}
        self.main_mod.request.env = {'slide.slide': slide_model}

        res = self.controller.prepare_preview(
            url='https://youtu.be/00000000000',
            channel_id=12,
        )

        self.assertEqual(res, {'error': 'Please enter valid Youtube or Google Doc URL'})

    def test_empty_url_returns_empty_dict_safely(self):
        """Escenario 3: URL vacía o nula retorna {} sin lanzar excepción."""
        self.assertEqual(self.controller.prepare_preview(channel_id=12, url=''), {})
        self.assertEqual(self.controller.prepare_preview(channel_id=12), {})

    def test_odoo18_delegates_to_super_and_strips_duplicate_info_alert(self):
        """Escenario 4: En Odoo 18 (sin _find_document_data_from_url), delega en super() y suprime 'info'."""
        slide_model = object()  # No posee _find_document_data_from_url ni _parse_document_url
        self.main_mod.request.env = {'slide.slide': slide_model}

        res = self.controller.prepare_preview(
            channel_id=12,
            slide_category='video',
            url='https://www.youtube.com/watch?v=dQw4w9WgXcQ',
        )

        self.assertNotIn('error', res)
        self.assertNotIn('info', res)
        self.assertEqual(res['name'], 'Video Existente Odoo 18')


if __name__ == '__main__':
    unittest.main()
