# Reglas de Ingeniería y Calidad — CENIPA Campus (Odoo 18)

Estas reglas rigen el desarrollo en `v18/develop` para evitar la deuda técnica detectada en Odoo 15 y están respaldadas automáticamente por [tests/test_architecture_guardrails.py](../tests/test_architecture_guardrails.py) y `.agents/rules/campus-engineering-guardrails.md`.

## 1. Alcance y Fases
1. **Una fase estable a la vez:** Ninguna fase avanza sin instalación limpia (`-i`), actualización (`-u`) y pruebas 100% aprobadas.
2. **YAGNI estricto:** No agregar modelos o campos especulativos de fases futuras.
3. **Cero copy-paste desde Odoo 15:** Solo se rescatan reglas de negocio verificadas, reescritas limpiamente.
4. **Módulos cohesionados:** Máximo ~4–6 modelos por módulo y un único dominio por addon.

## 2. Arquitectura y Código Odoo 18
5. **Controladores finos (`controllers/`):** Solo parseo HTTP/JSON, validación de entrada y delegación a `models/` o `services/`. Prohibido `create()`/`write()` en rutas `GET`.
6. **Lógica pura en `services/`:** Algoritmos de dominio en Python tipado sin importar `odoo`, con pruebas unitarias rápidas en `tests/`.
7. **Límite de tamaño:** Ningún archivo `.py` o componente `.js` en `addons/` debe superar **450 líneas** (dividir por entidad o subcomponente OWL 2).
8. **Sintaxis Odoo 18:** Usar `<list>`, atributos inline (`invisible`, `readonly`, `required`) y `Command`; prohibido `<tree>`, `attrs` o `states`.

## 3. Seguridad y Observabilidad
9. **Prohibido `.sudo()` injustificado en `controllers/` y `reports/`:** Solo se admite con autorización explícita previa, comentario `# SUDO_JUSTIFICATION: <motivo>` y test negativo de seguridad. Los permisos regulares se implementan en `security/ir.model.access.csv` y `ir.rule`.
10. **Cero `ssl.CERT_NONE` / `check_hostname = False`.**
11. **Cero `print()` en producción:** Usar `logging.getLogger(__name__)`.
12. **Sin credenciales ni puertos DB expuestos:** Cero contraseñas por defecto en scripts; PostgreSQL interno sin publicación en host.
