# Claves, restricciones y lectura del modelo

**MODELO DE DATOS**

## Catálogo de diagramas UML

| Archivo | Vista | Contenido |
|---|---|---|
| `01_tablas_y_claves.puml` | Modelo físico | Tablas MySQL, claves, restricciones y relaciones en cascada. |
| `02_modelo_logico_catalogos.puml` | Modelo lógico | Entidades locales, referencias lógicas a catálogos y cardinalidades. |
| `03_diagrama_clases_poo.puml` | Estructura POO | `Database`, `Cursor`, `Usuario`, `Habilidad`, `Proyecto`, `EnlaceProyecto` y `CatalogService`; visibilidad, firmas, composición y dependencias. |
| `04_diagrama_casos_de_uso.puml` | Comportamiento | Visitante público, desarrollador autenticado, API del Profesor y funcionalidades del sistema. |
| `05_diagrama_secuencia_proyecto.puml` | Interacción | Flujo autenticado de `POST /proyectos`, consulta de catálogos, persistencia SQL y respuesta JSON. |

## Arquitectura POO y persistencia

Las rutas Flask son controladores HTTP: extraen identidad y JSON, invocan las entidades y traducen sus resultados a las respuestas existentes. `Usuario`, `Habilidad`, `Proyecto` y `EnlaceProyecto` encapsulan datos y operaciones del dominio; sus consultas usan `Cursor` y el pool de `Database` de `mysql-connector-python`, sin ORM.

`CatalogService` obtiene y normaliza los catálogos externos. Las habilidades y los proyectos dependen de su instantánea para validar IDs y formar sus respuestas. Un `Proyecto` contiene cero o más `EnlaceProyecto`; el usuario es propietario de sus proyectos y habilidades. La identidad del propietario se obtiene del JWT, no del JSON del cliente.

Los diagramas `.puml` se pueden renderizar con PlantUML. Los dos primeros describen persistencia física/lógica y los tres siguientes completan la vista de clases, casos de uso y secuencia.

## Claves compuestas

`habilidades`: (`usuario_id`, `tipo`, `elemento_id`). `proyecto_lenguaje`: (`proyecto_id`, `lenguaje_id`). `proyecto_tecnologia`: (`proyecto_id`, `tecnologia_id`). Evitan repetir una relación. Un usuario puede registrar lenguaje 1 y tecnología 1 porque `tipo` diferencia los catálogos.

## Propiedad e integridad referencial

`usuarios` es el padre de `habilidades` y `proyectos`. `proyectos` es el padre de `proyecto_lenguaje`, `proyecto_tecnologia` y `proyecto_links`. En cada relación física, el hijo pertenece exactamente a un padre y el padre puede tener cero o muchos hijos.

## Eliminación en cascada

Las cinco FK usan `ON DELETE CASCADE`. Eliminar un usuario elimina sus habilidades y proyectos; eliminar un proyecto elimina sus filas de lenguajes, tecnologías y enlaces. Las operaciones no modifican los catálogos externos.

## Fechas y actualización

`created_at`, `fecha_creacion` y `fecha_actualizacion` admiten `NULL` y tienen `CURRENT_TIMESTAMP` como valor por defecto. `fecha_actualizacion` también tiene `ON UPDATE CURRENT_TIMESTAMP`. El endpoint trabajado actualiza explícitamente esa marca cuando se cambian solo relaciones. `fecha_finalizacion` y `fecha_deadline` son `DATE` opcionales.

## Enumeraciones SQL

### TipoHabilidad

`lenguaje`, `tecnologia`

### NivelDominio

`basico`, `intermedio`, `avanzado`

### EtapaProyecto

`formulacion`, `modelado`, `implementacion`, `testing`, `produccion`, `mantenimiento`

### TipoLink

`repositorio`, `demo`, `documentacion`, `video`, `otro`

## Referencias a catálogos

`elemento_id`, `lenguaje_id` y `tecnologia_id` no tienen FK SQL hacia tablas de catálogo locales. El backend valida los IDs contra el catálogo adecuado. `categoria` es un atributo de Tecnología en el adaptador/mock actual; no existe una tabla `categorias`. El modelo se revisará al integrar la API oficial.

## Reglas de proyectos y habilidades

Cada proyecto exige uno o más lenguajes y una o más tecnologías al crear y editar. Habilidad utiliza un único catálogo según `tipo`: `{xor}`. El propietario se obtiene del token. `proyecto_links` permite varios enlaces del mismo tipo; cada fila tiene su propio `id`.