"""Entidades Proyecto y EnlaceProyecto con persistencia MySQL."""
from datetime import date, datetime

from models.database import Cursor
from services.catalog_service import get_catalog


class EnlaceProyecto:
    TIPOS = frozenset({"repositorio", "demo", "documentacion", "video", "otro"})

    def __init__(self, id=None, proyecto_id=None, tipo=None, url=None):
        self.id = id
        self.proyecto_id = proyecto_id
        self.tipo = tipo
        self.url = url

    def to_dict(self):
        return {"tipo": self.tipo, "url": self.url}


class Proyecto:
    ETAPAS = frozenset({
        "formulacion", "modelado", "implementacion",
        "testing", "produccion", "mantenimiento",
    })

    def __init__(
        self,
        usuario_id,
        nombre,
        descripcion=None,
        etapa=None,
        lenguajes=None,
        tecnologias=None,
        links=None,
        id=None,
        fecha_creacion=None,
        fecha_actualizacion=None,
        fecha_finalizacion=None,
        fecha_deadline=None,
    ):
        self.id = id
        self.usuario_id = usuario_id
        self.nombre = nombre
        self.descripcion = descripcion
        self.etapa = etapa
        self.lenguajes = list(lenguajes or [])
        self.tecnologias = list(tecnologias or [])
        self.links = [
            item if isinstance(item, EnlaceProyecto) else EnlaceProyecto(**item)
            for item in (links or [])
        ]
        self.fecha_creacion = fecha_creacion
        self.fecha_actualizacion = fecha_actualizacion
        self.fecha_finalizacion = fecha_finalizacion
        self.fecha_deadline = fecha_deadline

    @staticmethod
    def _texto_valido(value, max_chars=None, max_bytes=None):
        if not isinstance(value, str):
            return False
        if max_chars is not None and len(value) > max_chars:
            return False
        try:
            encoded = value.encode("utf-8")
        except UnicodeError:
            return False
        return max_bytes is None or len(encoded) <= max_bytes

    @staticmethod
    def _id_valido(value):
        return type(value) is int and 1 <= value <= 2147483647

    @classmethod
    def _lista_ids(cls, values, catalog_items):
        if not isinstance(values, list):
            return None
        result = []
        for value in values:
            if not cls._id_valido(value) or value not in catalog_items:
                return None
            if value not in result:
                result.append(value)
        return result

    @classmethod
    def validar_datos(cls, data, catalog=None):
        if not isinstance(data, dict):
            return None, "datos_invalidos"

        allowed = {
            "nombre", "descripcion", "etapa", "lenguajes", "tecnologias",
            "links", "fecha_deadline", "fecha_finalizacion",
        }
        if set(data) - allowed:
            return None, "campos_no_permitidos"

        name = data.get("nombre")
        if not isinstance(name, str):
            return None, "nombre_invalido"
        name = name.strip()
        if not name or not cls._texto_valido(name, max_chars=160):
            return None, "nombre_invalido"

        description = data.get("descripcion")
        if description is not None and not cls._texto_valido(
            description, max_bytes=65535
        ):
            return None, "descripcion_invalida"

        stage = data.get("etapa")
        if not isinstance(stage, str) or stage not in cls.ETAPAS:
            return None, "etapa_invalida"

        links = data.get("links", [])
        if not isinstance(links, list):
            return None, "links_invalidos"
        clean_links = []
        for link in links:
            if not isinstance(link, dict):
                return None, "links_invalidos"
            kind, url = link.get("tipo"), link.get("url")
            if (
                not isinstance(kind, str)
                or kind not in EnlaceProyecto.TIPOS
                or not isinstance(url, str)
            ):
                return None, "links_invalidos"
            url = url.strip()
            if not url or not cls._texto_valido(url, max_chars=500):
                return None, "links_invalidos"
            clean_links.append({"tipo": kind, "url": url})

        dates = {}
        for key in ("fecha_deadline", "fecha_finalizacion"):
            value = data.get(key)
            if value is None or value == "":
                dates[key] = None
                continue
            if not isinstance(value, str):
                return None, "fecha_invalida"
            try:
                parsed = date.fromisoformat(value)
            except ValueError:
                return None, "fecha_invalida"
            if parsed.isoformat() != value or parsed.year < 1000:
                return None, "fecha_invalida"
            dates[key] = value

        catalog = catalog or get_catalog()
        languages = cls._lista_ids(
            data.get("lenguajes", []), catalog.lenguajes_por_id
        )
        technologies = cls._lista_ids(
            data.get("tecnologias", []), catalog.tecnologias_por_id
        )
        if languages is None or technologies is None:
            return None, "relaciones_invalidas"
        if not languages:
            return None, "lenguajes_requeridos"
        if not technologies:
            return None, "tecnologias_requeridas"

        return {
            "nombre": name,
            "descripcion": description,
            "etapa": stage,
            "lenguajes": languages,
            "tecnologias": technologies,
            "links": clean_links,
            "fecha_deadline": dates["fecha_deadline"],
            "fecha_finalizacion": dates["fecha_finalizacion"],
        }, None

    @staticmethod
    def _iso(value):
        return value.isoformat() if isinstance(value, (date, datetime)) else value

    def to_dict(self, catalog):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "descripcion": self.descripcion,
            "etapa": self.etapa,
            "fecha_creacion": self._iso(self.fecha_creacion),
            "fecha_actualizacion": self._iso(self.fecha_actualizacion),
            "fecha_finalizacion": self._iso(self.fecha_finalizacion),
            "fecha_deadline": self._iso(self.fecha_deadline),
            "lenguajes": [catalog.lenguaje(item_id) for item_id in self.lenguajes],
            "tecnologias": [
                catalog.tecnologia(item_id) for item_id in self.tecnologias
            ],
            "links": [link.to_dict() for link in self.links],
        }

    @staticmethod
    def _escribir_relaciones(cursor, project_id, project):
        cursor.execute(
            "DELETE FROM proyecto_lenguaje WHERE proyecto_id = %s", (project_id,)
        )
        cursor.execute(
            "DELETE FROM proyecto_tecnologia WHERE proyecto_id = %s", (project_id,)
        )
        cursor.execute(
            "DELETE FROM proyecto_links WHERE proyecto_id = %s", (project_id,)
        )
        if project.lenguajes:
            cursor.executemany(
                "INSERT INTO proyecto_lenguaje (proyecto_id, lenguaje_id) "
                "VALUES (%s, %s)",
                [(project_id, item_id) for item_id in project.lenguajes],
            )
        if project.tecnologias:
            cursor.executemany(
                "INSERT INTO proyecto_tecnologia (proyecto_id, tecnologia_id) "
                "VALUES (%s, %s)",
                [(project_id, item_id) for item_id in project.tecnologias],
            )
        if project.links:
            cursor.executemany(
                "INSERT INTO proyecto_links (proyecto_id, tipo, url) "
                "VALUES (%s, %s, %s)",
                [(project_id, link.tipo, link.url) for link in project.links],
            )

    def guardar(self, catalog=None):
        with Cursor(commit=True) as cursor:
            cursor.execute(
                "INSERT INTO proyectos (usuario_id, nombre, descripcion, etapa, "
                "fecha_deadline, fecha_finalizacion) VALUES (%s, %s, %s, %s, %s, %s)",
                (
                    self.usuario_id, self.nombre, self.descripcion, self.etapa,
                    self.fecha_deadline, self.fecha_finalizacion,
                ),
            )
            self.id = cursor.lastrowid
            self._escribir_relaciones(cursor, self.id, self)
        return self.buscar_por_id(self.id, self.usuario_id, catalog=catalog)

    def actualizar(self, catalog=None):
        with Cursor(commit=True) as cursor:
            cursor.execute(
                "SELECT id FROM proyectos WHERE id = %s AND usuario_id = %s FOR UPDATE",
                (self.id, self.usuario_id),
            )
            if cursor.fetchone() is None:
                return None
            cursor.execute(
                "UPDATE proyectos SET nombre = %s, descripcion = %s, etapa = %s, "
                "fecha_deadline = %s, fecha_finalizacion = %s, "
                "fecha_actualizacion = CURRENT_TIMESTAMP "
                "WHERE id = %s AND usuario_id = %s",
                (
                    self.nombre, self.descripcion, self.etapa,
                    self.fecha_deadline, self.fecha_finalizacion,
                    self.id, self.usuario_id,
                ),
            )
            self._escribir_relaciones(cursor, self.id, self)
        return self.buscar_por_id(self.id, self.usuario_id, catalog=catalog)

    def eliminar(self):
        with Cursor(commit=True) as cursor:
            cursor.execute(
                "DELETE FROM proyectos WHERE id = %s AND usuario_id = %s",
                (self.id, self.usuario_id),
            )
            return cursor.rowcount > 0

    @classmethod
    def _desde_fila(cls, cursor, row):
        project_id = row["id"]
        cursor.execute(
            "SELECT lenguaje_id FROM proyecto_lenguaje "
            "WHERE proyecto_id = %s ORDER BY lenguaje_id",
            (project_id,),
        )
        languages = [item["lenguaje_id"] for item in cursor.fetchall()]
        cursor.execute(
            "SELECT tecnologia_id FROM proyecto_tecnologia "
            "WHERE proyecto_id = %s ORDER BY tecnologia_id",
            (project_id,),
        )
        technologies = [item["tecnologia_id"] for item in cursor.fetchall()]
        cursor.execute(
            "SELECT id, proyecto_id, tipo, url FROM proyecto_links "
            "WHERE proyecto_id = %s ORDER BY id",
            (project_id,),
        )
        links = [EnlaceProyecto(**item) for item in cursor.fetchall()]
        return cls(
            id=project_id,
            usuario_id=row["usuario_id"],
            nombre=row["nombre"],
            descripcion=row["descripcion"],
            etapa=row["etapa"],
            lenguajes=languages,
            tecnologias=technologies,
            links=links,
            fecha_creacion=row["fecha_creacion"],
            fecha_actualizacion=row["fecha_actualizacion"],
            fecha_finalizacion=row["fecha_finalizacion"],
            fecha_deadline=row["fecha_deadline"],
        )

    @classmethod
    def listar_por_usuario(cls, usuario_id, catalog=None):
        with Cursor() as cursor:
            cursor.execute(
                "SELECT id, usuario_id, nombre, descripcion, etapa, fecha_creacion, "
                "fecha_actualizacion, fecha_finalizacion, fecha_deadline FROM proyectos "
                "WHERE usuario_id = %s ORDER BY fecha_creacion DESC, id DESC",
                (usuario_id,),
            )
            rows = cursor.fetchall()
            return [cls._desde_fila(cursor, row) for row in rows]

    @classmethod
    def buscar_por_id(cls, project_id, usuario_id=None, catalog=None):
        query = (
            "SELECT id, usuario_id, nombre, descripcion, etapa, fecha_creacion, "
            "fecha_actualizacion, fecha_finalizacion, fecha_deadline "
            "FROM proyectos WHERE id = %s"
        )
        params = [project_id]
        if usuario_id is not None:
            query += " AND usuario_id = %s"
            params.append(usuario_id)
        with Cursor() as cursor:
            cursor.execute(query, tuple(params))
            row = cursor.fetchone()
            return cls._desde_fila(cursor, row) if row is not None else None
