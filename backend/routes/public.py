"""Controlador HTTP del portfolio público."""
from flask import Blueprint, jsonify

from models.habilidad import Habilidad
from models.proyecto import Proyecto
from models.usuario import Usuario
from .catalog import get_catalog


public_bp = Blueprint("public", __name__)


@public_bp.get("/u/<username>")
def public_profile(username):
    user = Usuario.buscar_por_username(username)
    if user is None:
        return jsonify({"error": "usuario_no_encontrado"}), 404

    skills = Habilidad.listar_por_usuario(user.id)
    projects = Proyecto.listar_por_usuario(user.id)
    catalog = get_catalog() if skills or projects else None
    return jsonify({
        "perfil": {
            "username": user.username,
            "nombre": user.nombre,
            "bio": user.bio,
        },
        "habilidades": [skill.to_dict(catalog) for skill in skills],
        "proyectos": [project.to_dict(catalog) for project in projects],
    })
