# Flujo de Trabajo Git y Sincronización de Repositorios

Este proyecto (`elearning_cenipa`) funciona como una copia independiente en `CFuentesDev/elearning_cenipa`, manteniendo la capacidad de enviar y recibir cambios respecto al repositorio original `root3b/cenipa`.

## 1. Configuración de Remotos

En el repositorio local deben existir dos remotos:

- `origin`: `git@github.com:CFuentesDev/elearning_cenipa.git` (repositorio principal de trabajo).
- `root3b`: `git@github.com:root3b/cenipa.git` (repositorio destino/original).

Si acabas de clonar `elearning_cenipa` en una máquina nueva, agrega el remoto `root3b` una sola vez:

```bash
git remote add root3b git@github.com:root3b/cenipa.git
```

Puedes verificar tus remotos con:

```bash
git remote -v
```

## 2. Flujo diario (subir cambios a `elearning_cenipa`)

Trabaja normalmente sobre tu rama (por ejemplo `develop`):

```bash
git add .
git commit -m "feat: descripción clara del cambio"
git push origin develop
```

## 3. Pasar cambios de `elearning_cenipa` a `root3b/cenipa`

Cuando los cambios ya estén probados y listos para enviarse al repositorio `root3b/cenipa`:

```bash
git push root3b develop
```

> **Nota:** Si la rama `develop` en `root3b/cenipa` está protegida o prefieres revisión previa, sube a una rama temporal y abre un Pull Request en GitHub:
> ```bash
> git push root3b develop:sync-elearning
> ```

## 4. Traer cambios desde `root3b/cenipa` hacia `elearning_cenipa`

Si alguien realizó cambios directamente en `root3b/cenipa` y necesitas incorporarlos:

```bash
git pull root3b develop
git push origin develop
```
