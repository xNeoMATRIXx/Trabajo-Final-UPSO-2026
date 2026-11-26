"""Controladores HTTP para la gestión de habilidades."""
import mysql.connector
from flask import Blueprint, g, jsonify

from models.database import Cursor
from models.habilidad import Habilidad
from . import auth_required, json_object
from .catalog import get_catalog


skills_bp = Blueprint("skills", __name__, url_prefix="/habilidades")
TIPOS = Habilidad.TIPOS
NIVELES = Habilidad.NIVELES


def parse_id(value):
    if type(value) is int and 0 < value <= 2147483647:
        return value
    return None


@skills_bp.get("")
@auth_required
def list_skills():
    catalog = get_catalog()
    return jsonify([
        skill.to_dict(catalog)
        for skill in Habilidad.listar_por_usuario(g.user_id)
    ])


@skills_bp.post("")
@auth_required
def add_skill():
    data = json_object()
    tipo = data.get("tipo")
    element_id = parse_id(data.get("elemento_id"))
    level = data.get("nivel")
    if element_id is None:
        return jsonify({"error": "datos_invalidos"}), 400

    error = Habilidad.validar_datos(tipo, element_id, level)
    if error:
        return jsonify({"error": error}), 400
    catalog = get_catalog()
    error = Habilidad.validar_datos(tipo, element_id, level, catalog)
    if error:
        return jsonify({"error": error}), 400
    try:
        skill = Habilidad.crear(g.user_id, tipo, element_id, level)
    except mysql.connector.IntegrityError as exc:
        if exc.errno == 1062:
            return jsonify({"error": "habilidad_ya_existe"}), 409
        raise
    return jsonify(skill.to_dict(catalog)), 201


@skills_bp.put("/<tipo>/<int:element_id>")
@auth_required
def update_skill(tipo, element_id):
    level = json_object().get("nivel")
    if parse_id(element_id) is None:
        return jsonify({"error": "datos_invalidos"}), 400
    error = Habilidad.validar_datos(tipo, element_id, level)
    if error:
        return jsonify({"error": "datos_invalidos"}), 400
    catalog = get_catalog()

    skill = Habilidad.buscar(g.user_id, tipo, element_id)
    if skill is None:
        return jsonify({"error": "habilidad_no_encontrada"}), 404
    if not skill.actualizar_nivel(level):
        return jsonify({"error": "habilidad_no_encontrada"}), 404
    return jsonify(skill.to_dict(catalog))


@skills_bp.delete("/<tipo>/<int:element_id>")
@auth_required
def delete_skill(tipo, element_id):
    if not Habilidad.validar_tipo(tipo) or parse_id(element_id) is None:
        return jsonify({"error": "datos_invalidos"}), 400
    skill = Habilidad.buscar(g.user_id, tipo, element_id)
    if skill is None or not skill.eliminar():
        return jsonify({"error": "habilidad_no_encontrada"}), 404
    return jsonify({"mensaje": "habilidad_eliminada"})
