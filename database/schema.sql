-- Base de datos del Instituto Cumbres de Cóndores Poniente
-- Motor: MySQL 8.0

CREATE DATABASE IF NOT EXISTS portal_iccp
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE portal_iccp;

-- 1. Categorías de noticias

CREATE TABLE IF NOT EXISTS categorias (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL UNIQUE,
    descripcion VARCHAR(255)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- 2. Noticias institucionales

CREATE TABLE IF NOT EXISTS noticias (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    categoria_id INT UNSIGNED NOT NULL,
    titulo VARCHAR(200) NOT NULL,
    resumen VARCHAR(500),
    contenido TEXT NOT NULL,
    imagen_url VARCHAR(500),
    publicada BOOLEAN NOT NULL DEFAULT FALSE,
    fecha_publicacion DATETIME NULL,
    creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    actualizado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_noticias_categoria
        FOREIGN KEY (categoria_id)
        REFERENCES categorias(id),

    INDEX idx_noticias_publicadas (publicada, fecha_publicacion)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- 3. Eventos y actividades

CREATE TABLE IF NOT EXISTS eventos (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    titulo VARCHAR(200) NOT NULL,
    descripcion TEXT,
    fecha_inicio DATETIME NOT NULL,
    fecha_fin DATETIME NULL,
    lugar VARCHAR(200),
    publicado BOOLEAN NOT NULL DEFAULT FALSE,
    creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_eventos_fecha (fecha_inicio)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- 4. Documentos institucionales

CREATE TABLE IF NOT EXISTS documentos (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    titulo VARCHAR(200) NOT NULL,
    descripcion VARCHAR(500),
    archivo_url VARCHAR(500) NOT NULL,
    tipo_archivo VARCHAR(30),
    publicado BOOLEAN NOT NULL DEFAULT FALSE,
    fecha_publicacion DATETIME NULL,
    creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- 5. Mensajes de contacto

CREATE TABLE IF NOT EXISTS mensajes_contacto (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(150) NOT NULL,
    email VARCHAR(254) NOT NULL,
    asunto VARCHAR(200) NOT NULL,
    mensaje TEXT NOT NULL,
    fecha_recepcion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    revisado BOOLEAN NOT NULL DEFAULT FALSE,

    INDEX idx_contacto_fecha (fecha_recepcion)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;



-- 6. Usuarios administrativos del portal ICCP

CREATE TABLE IF NOT EXISTS usuarios_admin (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    usuario VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;