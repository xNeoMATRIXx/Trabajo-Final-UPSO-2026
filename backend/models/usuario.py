"""Entidad Usuario y operaciones de persistencia asociadas."""
import re
from datetime import date, datetime

import bcrypt
import mysql.connector

from models.database import Cursor


class Usuario:
    EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    USERNAME_RE = re.compile(r"^[a-zA-Z0-9_-]{3,30}$")

    def __init__(
        self,
        id=None,
        email=None,
        username=None,
        password_hash=None,
        nombre=None,
        bio=None,
        created_at=None,
    ):
        self.id = id
        self.email = email
        self.username = username
        self.password_hash = password_hash
        self.nombre = nombre
        self.bio = bio
        self.created_at = created_at

    @staticmethod
    def email_valido(value):
        return (
            isinstance(value, str)
            and len(value) <= 190
            and Usuario.EMAIL_RE.fullmatch(value.strip()) is not None
        )

    @staticmethod
    def username_valido(value):
        return (
            isinstance(value, str)
            and Usuario.USERNAME_RE.fullmatch(value) is not None
        )

    @staticmethod
    def password_valida(value):
        if not isinstance(value, str) or len(value) < 6:
            return False
        try:
            return len(value.encode("utf-8")) <= 72
        except UnicodeError:
            return False

    @staticmethod
    def _iso(value):
        return value.isoformat() if isinstance(value, (date, datetime)) else value

    @classmethod
    def _desde_fila(cls, row):
        return cls(**dict(row)) if row is not None else None

    def to_dict(self):
        return {
            "id": self.id,
            "email": self.email,
            "username": self.username,
            "password_hash": self.password_hash,
            "nombre": self.nombre,
            "bio": self.bio,
            "created_at": self._iso(self.created_at),
        }

    def to_public_dict(self):
        return {
            "id": self.id,
            "email": self.email,
            "username": self.username,
            "nombre": self.nombre,
            "bio": self.bio,
        }

    def verificar_password(self, password):
        if not isinstance(password, str) or not self.password_hash:
            return False
        return bcrypt.checkpw(
            password.encode("utf-8"), self.password_hash.encode("utf-8")
        )

    @classmethod
    def crear(cls, email, username, password, nombre=None, bio=None):
        password_hash = bcrypt.hashpw(
            password.encode("utf-8"), bcrypt.gensalt()
        ).decode("utf-8")
        with Cursor(commit=True) as cursor:
            cursor.execute(
                "INSERT INTO usuarios (email, username, password_hash, nombre, bio) "
                "VALUES (%s, %s, %s, %s, %s)",
                (email, username, password_hash, nombre, bio),
            )
            user_id = cursor.lastrowid
        return cls(
            id=user_id,
            email=email,
            username=username,
            password_hash=password_hash,
            nombre=nombre,
            bio=bio,
        )

    @classmethod
    def buscar_por_id(cls, user_id):
        with Cursor() as cursor:
            cursor.execute(
                "SELECT id, email, username, password_hash, nombre, bio, created_at "
                "FROM usuarios WHERE id = %s",
                (user_id,),
            )
            return cls._desde_fila(cursor.fetchone())

    @classmethod
    def buscar_por_login(cls, email):
        with Cursor() as cursor:
            cursor.execute(
                "SELECT id, email, username, password_hash, nombre, bio, created_at "
                "FROM usuarios WHERE email = %s",
                (email,),
            )
            return cls._desde_fila(cursor.fetchone())

    @classmethod
    def buscar_por_username(cls, username):
        with Cursor() as cursor:
            cursor.execute(
                "SELECT id, email, username, password_hash, nombre, bio, created_at "
                "FROM usuarios WHERE username = %s",
                (username,),
            )
            return cls._desde_fila(cursor.fetchone())

    @classmethod
    def existe_email(cls, email, excluir_id=None):
        query = "SELECT id FROM usuarios WHERE email = %s"
        params = [email]
        if excluir_id is not None:
            query += " AND id <> %s"
            params.append(excluir_id)
        with Cursor() as cursor:
            cursor.execute(query, tuple(params))
            return cursor.fetchone() is not None

    @classmethod
    def existe_username(cls, username, excluir_id=None):
        query = "SELECT id FROM usuarios WHERE username = %s"
        params = [username]
        if excluir_id is not None:
            query += " AND id <> %s"
            params.append(excluir_id)
        with Cursor() as cursor:
            cursor.execute(query, tuple(params))
            return cursor.fetchone() is not None

    def actualizar(self, email, username, nombre=None, bio=None):
        try:
            with Cursor(commit=True) as cursor:
                cursor.execute(
                    "SELECT id FROM usuarios WHERE id = %s FOR UPDATE",
                    (self.id,),
                )
                if cursor.fetchone() is None:
                    return "usuario_no_encontrado"

                cursor.execute(
                    "SELECT id FROM usuarios WHERE email = %s AND id <> %s",
                    (email, self.id),
                )
                if cursor.fetchone() is not None:
                    return "email_ya_registrado"

                cursor.execute(
                    "SELECT id FROM usuarios WHERE username = %s AND id <> %s",
                    (username, self.id),
                )
                if cursor.fetchone() is not None:
                    return "username_ya_usado"

                cursor.execute(
                    "UPDATE usuarios SET email = %s, username = %s, "
                    "nombre = %s, bio = %s WHERE id = %s",
                    (email, username, nombre, bio, self.id),
                )
                self.email, self.username = email, username
                self.nombre, self.bio = nombre, bio
        except mysql.connector.IntegrityError as exc:
            if exc.errno == 1062:
                return "email_o_username_ya_utilizado"
            raise
        return None

    def eliminar(self):
        with Cursor(commit=True) as cursor:
            cursor.execute("DELETE FROM usuarios WHERE id = %s", (self.id,))
            return cursor.rowcount > 0
