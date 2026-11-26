"""Controladores HTTP para la gestión de proyectos."""
from flask import Blueprint, g, jsonify

from models.database import Cursor
from models.proyecto import Proyecto
from . import auth_required, json_object, valid_id
from .catalog import get_catalog


projects_bp = Blueprint("projects", __name__, url_prefix="/proyectos")
ETAPAS = Proyecto.ETAPAS


def _validated_project(data):
    return Proyecto.validar_datos(data)


def _desde_datos(user_id, data, project_id=None):
    return Proyecto(
        id=project_id,
        usuario_id=user_id,
        nombre=data["nombre"],
        descripcion=data["descripcion"],
        etapa=data["etapa"],
        lenguajes=data["lenguajes"],
        tecnologias=data["tecnologias"],
        links=data["links"],
        fecha_deadline=data["fecha_deadline"],
        fecha_finalizacion=data["fecha_finalizacion"],
    )


@projects_bp.get("")
@auth_required
def list_projects():
    projects = Proyecto.listar_por_usuario(g.user_id)
    catalog = get_catalog() if projects else None
    return jsonify([project.to_dict(catalog) for project in projects])


@projects_bp.post("")
@auth_required
def create_project():
    data, error = _validated_project(json_object())
    if error:
        return jsonify({"error": error}), 400
    project = _desde_datos(g.user_id, data).guardar(get_catalog())
    return jsonify(project.to_dict(get_catalog())), 201


@projects_bp.put("/<int:project_id>")
@auth_required
def update_project(project_id):
    if not valid_id(project_id):
        return jsonify({"error": "id_invalido"}), 400
    data, error = _validated_project(json_object())
    if error:
        return jsonify({"error": error}), 400
    project = _desde_datos(g.user_id, data, project_id)
    updated = project.actualizar(get_catalog())
    if updated is None:
        return jsonify({"error": "proyecto_no_encontrado"}), 404
    return jsonify(updated.to_dict(get_catalog()))


@projects_bp.delete("/<int:project_id>")
@auth_required
def delete_project(project_id):
    if not valid_id(project_id):
        return jsonify({"error": "id_invalido"}), 400
    project = Proyecto.buscar_por_id(project_id, g.user_id)
    if project is None or not project.eliminar():
        return jsonify({"error": "proyecto_no_encontrado"}), 404
    return jsonify({"mensaje": "proyecto_eliminado"})
