"""Validation shared by public forms; no database writes occur here."""
import re
import math
from datetime import date

EMAIL = re.compile(r"[^\s@<>]+@[^\s@<>.]+(?:\.[^\s@<>.]+)+\Z")
PHONE = re.compile(r"\+?[0-9 () .-]{7,25}\Z")


def validate_values(values):
    for key, value in values.items():
        if value in (None, False, ''):
            continue
        if isinstance(value, str):
            limit = 254 if key in ('email', 'login') else 255
            if key in ('password', 'confirm_password'):
                limit = 1024
            if len(value) > limit or any(ord(c) < 32 and c not in ('\n', '\r', '\t') for c in value):
                raise ValueError('Uno de los campos supera la longitud permitida o contiene caracteres inválidos.')
        if key in ('email', 'login') and (not isinstance(value, str) or not EMAIL.fullmatch(value)):
            raise ValueError('Introduzca un correo electrónico válido (máximo 254 caracteres).')
        if key in ('phone', 'mobile', 'emergency_contact_phone'):
            if not isinstance(value, str) or not PHONE.fullmatch(value) or not 7 <= sum(c.isdigit() for c in value) <= 15:
                raise ValueError('Introduzca un teléfono válido de 7 a 15 dígitos.')
        if key in ('vat', 'cenipa_id_card') and (not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9 .-]{4,20}', value)):
            raise ValueError('Introduzca un documento de identidad válido (4 a 20 caracteres).')
        if key in ('custom_dob', 'user_dob', 'cenipa_birthdate'):
            try:
                dob = date.fromisoformat(value) if isinstance(value, str) else value
                today = date.today()
                age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
                if not 10 <= age <= 120 or dob >= today:
                    raise ValueError()
            except (TypeError, AttributeError, ValueError):
                raise ValueError('Introduzca una fecha de nacimiento válida; la edad debe estar entre 10 y 120 años.') from None


def validate_model_values(env, model_name, values):
    """Validate selections and references before sudo writes, not merely HTML inputs."""
    validate_values(values)
    model = env[model_name]
    records = {}
    for name, value in values.items():
        field = model._fields.get(name)
        if not field or value in (None, False, ''):
            continue
        if field.type in ('date', 'datetime'):
            try:
                field.to_date(value) if field.type == 'date' else field.to_datetime(value)
            except (ValueError, TypeError):
                raise ValueError('Introduzca una fecha válida.') from None
        if field.type in ('integer', 'float', 'monetary'):
            try:
                clean_num = str(value).replace(',', '.').strip()
                number = float(clean_num)
                if not math.isfinite(number) or abs(number) > 1e12:
                    raise ValueError()
                if field.type == 'integer' and not number.is_integer():
                    raise ValueError()
            except (ValueError, TypeError, OverflowError):
                raise ValueError('Introduzca un número válido para %s.' % (field.string or name)) from None
        if field.type == 'selection' and value not in dict(field._description_selection(env)):
            raise ValueError('Seleccione una opción válida para %s.' % field.string)
        if field.type == 'many2one':
            if isinstance(value, bool) or not re.fullmatch(r'[1-9][0-9]{0,9}', str(value)):
                raise ValueError('Seleccione una ubicación u opción válida.')
            record = env[field.comodel_name].sudo().browse(int(value)).exists()
            if not record:
                raise ValueError('La opción seleccionada no existe.')
            records[name] = record
    for prefix in ('', 'custom_', 'user_'):
        for child, parent, relation in (('state_id', 'country_id', 'country_id'), ('municipality_id', 'state_id', 'state_id'), ('parish_id', 'municipality_id', 'municipality_id')):
            child_record = records.get(prefix + child)
            parent_record = records.get(prefix + parent)
            if child_record and parent_record and child_record[relation] != parent_record:
                raise ValueError('Las ubicaciones seleccionadas no corresponden entre sí.')
