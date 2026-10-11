import importlib.util
import unittest
from datetime import date
from pathlib import Path

spec = importlib.util.spec_from_file_location('validation', Path(__file__).parents[1] / 'addons/web_drivers/validation.py')
validation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validation)


class InputValidationTest(unittest.TestCase):
    def test_valid_student_details(self):
        validation.validate_values({'name': 'María Pérez', 'email': 'maria+curso@example.org', 'phone': '+58 412 1234567', 'custom_dob': '2000-02-29', 'vat': 'V-12345678'})

    def test_invalid_emails(self):
        for value in ('a@', '@example.org', 'a b@example.org', 'a@example', 'a@example..org', '<a@example.org>', 'a\n@example.org', 'x' * 255 + '@example.org'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validation.validate_values({'email': value})

    def test_invalid_birthdates(self):
        for value in ('not-a-date', '2001-02-29', '2020-13-01', '1800-01-01', '2999-01-01', date.today().isoformat()):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validation.validate_values({'cenipa_birthdate': value})

    def test_invalid_phones(self):
        for value in ('123', '+1<script>', '1234567890123456', '-------', '1234567\n'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validation.validate_values({'phone': value})

    def test_limits_and_control_characters(self):
        for value in ('x' * 256, 'name\x00suffix', 'name\x1fsuffix'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validation.validate_values({'name': value})


if __name__ == '__main__':
    unittest.main()
