"""Configuración centralizada. Lee variables de entorno con defaults seguros para Laragon."""
import os
import secrets
from dotenv import load_dotenv

load_dotenv()


class Config:
    # MySQL (Laragon por defecto: localhost, root, sin password)
    MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", "3306"))
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "portfolio_dev")

    # JWT
    JWT_SECRET = os.environ.get("JWT_SECRET") or secrets.token_urlsafe(32)
    JWT_ALGORITHM = "HS256"
    JWT_EXP_HOURS = int(os.environ.get("JWT_EXP_HOURS", "24"))

    # Flask
    FLASK_PORT = int(os.environ.get("FLASK_PORT", "5000"))
    FLASK_DEBUG = os.environ.get("FLASK_DEBUG", "1") == "1"

    # Catálogo externo. La aplicación usa HTTP por defecto; no incluye credenciales.
    CATALOGO_MODO = os.environ.get("CATALOGO_MODO", "http").strip().lower()
    CATALOGO_API_URL = os.environ.get("CATALOGO_API_URL", "").strip()
    CATALOGO_API_HEADER = os.environ.get(
        "CATALOGO_API_HEADER", "Grupo-Access-Key"
    ).strip()
    CATALOGO_API_TOKEN = os.environ.get("CATALOGO_API_TOKEN", "")
    CATALOGO_API_PREFIX = os.environ.get("CATALOGO_API_PREFIX", "")
    CATALOGO_LENGUAJES_PATH = os.environ.get(
        "CATALOGO_LENGUAJES_PATH", "/lenguajes"
    )
    CATALOGO_TECNOLOGIAS_PATH = os.environ.get(
        "CATALOGO_TECNOLOGIAS_PATH", "/tecnologias"
    )
    CATALOGO_CACHE_SEGUNDOS = os.environ.get("CATALOGO_CACHE_SEGUNDOS", "300")
    CATALOGO_TIMEOUT_SEGUNDOS = os.environ.get("CATALOGO_TIMEOUT_SEGUNDOS", "5")

    @classmethod
    def db_config(cls):
        return {
            "host": cls.MYSQL_HOST,
            "port": cls.MYSQL_PORT,
            "user": cls.MYSQL_USER,
            "password": cls.MYSQL_PASSWORD,
            "database": cls.MYSQL_DATABASE,
        }