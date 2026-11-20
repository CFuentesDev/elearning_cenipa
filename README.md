# CENIPA Campus Universitario (Odoo 18)

Plataforma educativa universitaria modular (**SIS + LMS**) construida sobre **Odoo 18.0**, **PostgreSQL 17** y **Nginx 1.28** en rama paralela `v18/develop`.

## Arranque rápido en desarrollo

1. Copie las variables de entorno:
   ```sh
   cp .env.example .env
   ```
   Ajuste `DB_PASSWORD` con una contraseña segura. Por defecto se usa el puerto HTTP `9169` y PostgreSQL permanece interno en la red Docker (sin puerto publicado) para no colisionar con la instancia Odoo 15 (`9069`/`5555`).

2. Inicialice la base de datos e instale el módulo núcleo:
   ```sh
   docker compose up -d db
   docker compose run --rm web -d cenipa_campus -i cenipa_academic_core --stop-after-init --workers=0
   docker compose up -d
   ```

3. Verificación:
   ```sh
   python3 -m unittest discover -s tests -v
   docker compose run --rm web -d cenipa_campus_test -i cenipa_academic_core --test-enable --test-tags /cenipa_academic_core --stop-after-init --workers=0
   ```

## Documentación del proyecto
Ver punto único de verdad en [context/index.md](context/index.md).
