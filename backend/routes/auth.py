"""Controladores HTTP de registro, autenticación y cuenta."""
from datetime import datetime, timedelta, timezone

import mysql.connector
import jwt
from flask import Blueprint, g, jsonify

from config import Config
from models.usuario import Usuario
from . import auth_required, json_object, valid_text


auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _create_token(user_id):
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": user_id,
            "iat": now,
            "exp": now + timedelta(hours=Config.JWT_EXP_HOURS),
        },
        Config.JWT_SECRET,
        algorithm=Config.JWT_ALGORITHM,
    )


@auth_bp.post("/register")
def register():
    data = json_object()
    email = data.get("email")
    username = data.get("username")
    password = data.get("password")
    nombre = data.get("nombre")
    bio = data.get("bio")

    if not valid_text(email, max_chars=190) or not Usuario.email_valido(email):
        return jsonify({"error": "email_invalido"}), 400
    email = email.strip().lower()

    if (
        not valid_text(username, max_chars=30)
        or not Usuario.username_valido(username)
    ):
        return jsonify({"error": "username_invalido"}), 400

    if not Usuario.password_valida(password):
        return jsonify({"error": "password_invalido"}), 400

    if nombre is not None and not valid_text(nombre, max_chars=120):
        return jsonify({"error": "datos_invalidos"}), 400
    if bio is not None and not valid_text(bio, max_chars=5000):
        return jsonify({"error": "datos_invalidos"}), 400

    try:
        user = Usuario.crear(email, username, password, nombre, bio)
    except mysql.connector.IntegrityError as exc:
        if exc.errno == 1062:
            return jsonify({"error": "email_o_username_ya_utilizado"}), 409
        raise

    return jsonify({"token": _create_token(user.id), "user": user.to_public_dict()}), 201


@auth_bp.post("/login")
def login():
    data = json_object()
    email = data.get("email")
    password = data.get("password")
    if (
        not valid_text(email, max_chars=190)
        or not valid_text(password, max_bytes=72)
    ):
        return jsonify({"error": "datos_invalidos"}), 400

    user = Usuario.buscar_por_login(email.strip().lower())
    if user is None or not user.verificar_password(password):
        return jsonify({"error": "credenciales_invalidas"}), 401
    return jsonify({"token": _create_token(user.id), "user": user.to_public_dict()})


@auth_bp.get("/me")
@auth_required
def me():
    user = Usuario.buscar_por_id(g.user_id)
    if user is None:
        return jsonify({"error": "usuario_no_encontrado"}), 404
    return jsonify({"user": user.to_public_dict()})


@auth_bp.put("/me")
@auth_required
def update_me():
    data = json_object()
    allowed = {"email", "username", "nombre", "bio"}
    if set(data) - allowed:
        return jsonify({"error": "campos_no_permitidos"}), 400

    email = data.get("email")
    username = data.get("username")
    nombre = data.get("nombre")
    bio = data.get("bio")
    if not valid_text(email, max_chars=190):
        return jsonify({"error": "email_invalido"}), 400
    if not valid_text(username, max_chars=30):
        return jsonify({"error": "username_invalido"}), 400

    username = username.strip()
    if not Usuario.username_valido(username):
        return jsonify({"error": "username_invalido"}), 400
    if nombre is not None and not valid_text(nombre, max_chars=120):
        return jsonify({"error": "nombre_invalido"}), 400
    if bio is not None and not valid_text(bio, max_chars=5000):
        return jsonify({"error": "bio_invalida"}), 400

    nombre = (nombre.strip() or None) if nombre is not None else None
    bio = (bio.strip() or None) if bio is not None else None
    user = Usuario.buscar_por_id(g.user_id)
    if user is None:
        return jsonify({"error": "usuario_no_encontrado"}), 404
    error = user.actualizar(email, username, nombre, bio)
    if error == "usuario_no_encontrado":
        return jsonify({"error": error}), 404
    if error:
        return jsonify({"error": error}), 409
    return jsonify({"user": user.to_public_dict()})


@auth_bp.delete("/me")
@auth_required
def delete_me():
    user = Usuario(id=g.user_id)
    if not user.eliminar():
        return jsonify({"error": "usuario_no_encontrado"}), 404
    return jsonify({"mensaje": "cuenta_eliminada"})
