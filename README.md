# Portfolio Devs

Proyecto Final Grupal de Proyecto Informático (UPSO). La aplicación busca reunir portfolios de desarrolladores y sus proyectos.

## Estructura

- `backend/`: API REST desarrollada con Flask y persistencia en MySQL.
- `frontend/`: cliente web con HTML, CSS y JavaScript.
- `backend/sql/schema.sql`: crea las tablas si faltan y migra habilidades antiguas sin borrar datos.

## Funcionalidades actuales

- Registro e inicio de sesión con tokens JWT.
- Administración de habilidades tecnológicas y proyectos propios.
- Asociación de lenguajes, tecnologías y enlaces a los proyectos.
- Consulta pública del portfolio de un usuario.
- Catálogos de lenguajes y tecnologías consultados mediante el servicio HTTP configurable del backend.

## Tecnologías

- Python, Flask y Flask-CORS.
- MySQL.
- HTML, CSS y JavaScript.
- JWT y bcrypt para autenticación y contraseñas.

## Puesta en marcha

1. Iniciar MySQL y ejecutar `backend/sql/schema.sql` en phpMyAdmin o Workbench sobre `portfolio_dev`. El script es repetible, no elimina tablas ni datos y migra la columna antigua `tecnologia_id` cuando corresponde.
2. Desde `backend/`, crear y activar un entorno virtual, e instalar las dependencias:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```

3. Configurar localmente las variables de entorno utilizadas por `backend/config.py` para MySQL, JWT y Flask. No publicar claves ni contraseñas.
4. Iniciar la API desde `backend/`:

   ```powershell
   python app.py
   ```

   Por defecto, Flask escucha en el puerto `5000`.
5. Servir `frontend/` con un servidor web local y abrir la aplicación en el navegador.