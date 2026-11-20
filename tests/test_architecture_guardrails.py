import re
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
ADDONS_DIR = ROOT / 'addons'
MAX_CODE_LINES = 450


class ArchitectureGuardrailsTest(unittest.TestCase):
    def _iter_addon_files(self, *suffixes):
        for path in sorted(ADDONS_DIR.rglob('*')):
            if path.is_file() and path.suffix in suffixes and '__pycache__' not in path.parts:
                yield path

    def test_file_size_limit(self):
        for path in self._iter_addon_files('.py', '.js'):
            lines = path.read_text(encoding='utf-8').splitlines()
            self.assertLessEqual(
                len(lines),
                MAX_CODE_LINES,
                f'{path.relative_to(ROOT)} supera {MAX_CODE_LINES} líneas ({len(lines)}). Divide el archivo.',
            )

    def test_no_print_or_insecure_ssl_in_python(self):
        for path in self._iter_addon_files('.py'):
            if 'tests' in path.parts:
                continue
            text = path.read_text(encoding='utf-8')
            self.assertIsNone(
                re.search(r'(?m)^\s*print\s*\(', text),
                f'Uso prohibido de print() en {path.relative_to(ROOT)}; use _logger.',
            )
            self.assertNotIn('CERT_NONE', text, f'ssl.CERT_NONE prohibido en {path.relative_to(ROOT)}')
            self.assertNotIn('check_hostname = False', text, f'check_hostname=False prohibido en {path.relative_to(ROOT)}')

    def test_no_unjustified_sudo_in_controllers_or_reports(self):
        for path in self._iter_addon_files('.py'):
            if 'controllers' not in path.parts and 'reports' not in path.parts:
                continue
            for idx, line in enumerate(path.read_text(encoding='utf-8').splitlines(), start=1):
                if '.sudo(' in line or 'su=True' in line:
                    self.assertIn(
                        'SUDO_JUSTIFICATION:',
                        line,
                        f'Uso de sudo sin # SUDO_JUSTIFICATION: en {path.relative_to(ROOT)}:{idx}',
                    )

    def test_odoo18_xml_syntax_no_legacy_tree_or_attrs(self):
        for path in self._iter_addon_files('.xml'):
            text = path.read_text(encoding='utf-8')
            self.assertIsNone(re.search(r'<\s*tree[\s>]', text), f'Tag <tree> obsoleto en {path.relative_to(ROOT)}; use <list>.')
            self.assertIsNone(re.search(r'\battrs\s*=', text), f'Atributo attrs= obsoleto en {path.relative_to(ROOT)}.')
            self.assertIsNone(re.search(r'\bstates\s*=', text), f'Atributo states= obsoleto en {path.relative_to(ROOT)}.')


if __name__ == '__main__':
    unittest.main()
