-- Esquema unificado de Portfolio Devs (MySQL).
-- Seguro para ejecuciones repetidas: no elimina tablas ni registros.
-- En una base antigua migra habilidades.tecnologia_id a tipo/elemento_id.

CREATE DATABASE IF NOT EXISTS portfolio_dev
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE portfolio_dev;

CREATE TABLE IF NOT EXISTS usuarios (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  email           VARCHAR(190) NOT NULL UNIQUE,
  username        VARCHAR(30) NOT NULL UNIQUE,
  password_hash   VARCHAR(255) NOT NULL,
  nombre          VARCHAR(120) NULL,
  bio             TEXT NULL,
  created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS habilidades (
  usuario_id     INT NOT NULL,
  tipo           ENUM('lenguaje', 'tecnologia') NOT NULL DEFAULT 'tecnologia',
  elemento_id    INT NOT NULL,
  nivel          ENUM('basico', 'intermedio', 'avanzado') NOT NULL,
  PRIMARY KEY (usuario_id, tipo, elemento_id),
  CONSTRAINT fk_habilidades_usuario FOREIGN KEY (usuario_id)
    REFERENCES usuarios(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Migra el esquema anterior sin perder sus registros. En caso de ser una
-- instalación nueva o una base ya migrada, la sentencia no hace cambios.
SET @portfolio_has_tipo = (
  SELECT COUNT(*) FROM information_schema.columns
  WHERE table_schema = DATABASE()
    AND table_name = 'habilidades'
    AND column_name = 'tipo'
);
SET @portfolio_has_elemento_id = (
  SELECT COUNT(*) FROM information_schema.columns
  WHERE table_schema = DATABASE()
    AND table_name = 'habilidades'
    AND column_name = 'elemento_id'
);
SET @portfolio_has_tecnologia_id = (
  SELECT COUNT(*) FROM information_schema.columns
  WHERE table_schema = DATABASE()
    AND table_name = 'habilidades'
    AND column_name = 'tecnologia_id'
);
SET @portfolio_skills_migration = IF(
  @portfolio_has_tipo = 0
    AND @portfolio_has_elemento_id = 0
    AND @portfolio_has_tecnologia_id = 1,
  'ALTER TABLE habilidades
     ADD COLUMN tipo ENUM(''lenguaje'', ''tecnologia'') NOT NULL
       DEFAULT ''tecnologia'' AFTER usuario_id,
     CHANGE COLUMN tecnologia_id elemento_id INT NOT NULL,
     DROP PRIMARY KEY,
     ADD PRIMARY KEY (usuario_id, tipo, elemento_id)',
  'SELECT ''No hay migracion pendiente para habilidades'' AS estado'
);
PREPARE portfolio_skills_stmt FROM @portfolio_skills_migration;
EXECUTE portfolio_skills_stmt;
DEALLOCATE PREPARE portfolio_skills_stmt;

CREATE TABLE IF NOT EXISTS proyectos (
  id                     INT AUTO_INCREMENT PRIMARY KEY,
  usuario_id             INT NOT NULL,
  nombre                 VARCHAR(160) NOT NULL,
  descripcion            TEXT NULL,
  etapa                  ENUM(
    'formulacion', 'modelado', 'implementacion',
    'testing', 'produccion', 'mantenimiento'
  ) NOT NULL,
  fecha_creacion         TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  fecha_actualizacion    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                           ON UPDATE CURRENT_TIMESTAMP,
  fecha_finalizacion     DATE NULL,
  fecha_deadline         DATE NULL,
  CONSTRAINT fk_proyectos_usuario FOREIGN KEY (usuario_id)
    REFERENCES usuarios(id) ON DELETE CASCADE,
  INDEX idx_proyectos_usuario (usuario_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS proyecto_lenguaje (
  proyecto_id   INT NOT NULL,
  lenguaje_id   INT NOT NULL,
  PRIMARY KEY (proyecto_id, lenguaje_id),
  CONSTRAINT fk_proylen_proy FOREIGN KEY (proyecto_id)
    REFERENCES proyectos(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS proyecto_tecnologia (
  proyecto_id    INT NOT NULL,
  tecnologia_id  INT NOT NULL,
  PRIMARY KEY (proyecto_id, tecnologia_id),
  CONSTRAINT fk_proytec_proy FOREIGN KEY (proyecto_id)
    REFERENCES proyectos(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS proyecto_links (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  proyecto_id   INT NOT NULL,
  tipo          ENUM('repositorio', 'demo', 'documentacion', 'video', 'otro') NOT NULL,
  url           VARCHAR(500) NOT NULL,
  CONSTRAINT fk_proylinks_proy FOREIGN KEY (proyecto_id)
    REFERENCES proyectos(id) ON DELETE CASCADE,
  INDEX idx_proylinks_proy (proyecto_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Verificación final de la estructura de habilidades.
SHOW COLUMNS FROM habilidades;
