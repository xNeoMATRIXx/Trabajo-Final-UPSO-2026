"""Entidad Habilidad y persistencia de las habilidades del usuario."""
from models.database import Cursor


class Habilidad:
    TIPOS = frozenset({"lenguaje", "tecnologia"})
    NIVELES = frozenset({"basico", "intermedio", "avanzado"})

    def __init__(self, usuario_id, tipo, elemento_id, nivel):
        self.usuario_id = usuario_id
        self.tipo = tipo
        self.elemento_id = elemento_id
        self.nivel = nivel

    @classmethod
    def validar_tipo(cls, value):
        return isinstance(value, str) and value in cls.TIPOS

    @classmethod
    def validar_nivel(cls, value):
        return isinstance(value, str) and value in cls.NIVELES

    @classmethod
    def validar_datos(cls, tipo, elemento_id, nivel, catalog=None):
        if (
            not cls.validar_tipo(tipo)
            or type(elemento_id) is not int
            or not 1 <= elemento_id <= 2147483647
            or not cls.validar_nivel(nivel)
        ):
            return "datos_invalidos"
        if catalog is not None:
            source = (
                catalog.lenguajes_por_id
                if tipo == "lenguaje"
                else catalog.tecnologias_por_id
            )
            if elemento_id not in source:
                return "elemento_no_existe_en_catalogo"
        return None

    def to_dict(self, catalog):
        element = (
            catalog.lenguaje(self.elemento_id)
            if self.tipo == "lenguaje"
            else catalog.tecnologia(self.elemento_id)
        )
        return {
            "tipo": self.tipo,
            "elemento_id": self.elemento_id,
            "nombre": element["nombre"],
            "nivel": self.nivel,
            "disponible": element.get("disponible", True),
        }

    @classmethod
    def listar_por_usuario(cls, usuario_id):
        with Cursor() as cursor:
            cursor.execute(
                "SELECT usuario_id, tipo, elemento_id, nivel FROM habilidades "
                "WHERE usuario_id = %s ORDER BY tipo, elemento_id",
                (usuario_id,),
            )
            return [cls(**row) for row in cursor.fetchall()]

    @classmethod
    def buscar(cls, usuario_id, tipo, elemento_id):
        with Cursor() as cursor:
            cursor.execute(
                "SELECT usuario_id, tipo, elemento_id, nivel FROM habilidades "
                "WHERE usuario_id = %s AND tipo = %s AND elemento_id = %s",
                (usuario_id, tipo, elemento_id),
            )
            row = cursor.fetchone()
        return cls(**row) if row is not None else None

    @classmethod
    def crear(cls, usuario_id, tipo, elemento_id, nivel):
        with Cursor(commit=True) as cursor:
            cursor.execute(
                "INSERT INTO habilidades (usuario_id, tipo, elemento_id, nivel) "
                "VALUES (%s, %s, %s, %s)",
                (usuario_id, tipo, elemento_id, nivel),
            )
        return cls(usuario_id, tipo, elemento_id, nivel)

    def actualizar_nivel(self, nivel):
        with Cursor(commit=True) as cursor:
            cursor.execute(
                "UPDATE habilidades SET nivel = %s "
                "WHERE usuario_id = %s AND tipo = %s AND elemento_id = %s",
                (nivel, self.usuario_id, self.tipo, self.elemento_id),
            )
            if cursor.rowcount == 0:
                cursor.execute(
                    "SELECT nivel FROM habilidades WHERE usuario_id = %s "
                    "AND tipo = %s AND elemento_id = %s",
                    (self.usuario_id, self.tipo, self.elemento_id),
                )
                if cursor.fetchone() is None:
                    return False
        self.nivel = nivel
        return True

    def eliminar(self):
        with Cursor(commit=True) as cursor:
            cursor.execute(
                "DELETE FROM habilidades WHERE usuario_id = %s "
                "AND tipo = %s AND elemento_id = %s",
                (self.usuario_id, self.tipo, self.elemento_id),
            )
            return cursor.rowcount > 0
