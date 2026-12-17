-- ===============================================================================
-- ESQUEMA OFICIAL DE BASE DE DATOS (MYSQL / INNODB) - CLÍNICA ODONTOLÓGICA
-- Codificación: UTF8MB4 (Soporte completo para tildes, caracteres médicos y 'ñ')
-- ===============================================================================

-- 1. TABLA DE USUARIOS Y CONTROL DE ACCESO
CREATE TABLE IF NOT EXISTS usuarios (
    cedula VARCHAR(20) NOT NULL,
    username VARCHAR(50) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    rol VARCHAR(20) NOT NULL,
    telefono VARCHAR(20) NOT NULL,
    email VARCHAR(100) NOT NULL DEFAULT '',
    activo TINYINT(1) NOT NULL DEFAULT 1,
    creado_el DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (cedula),
    UNIQUE KEY uq_usuarios_username (username),
    INDEX idx_usuarios_rol (rol)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- 2. TABLA DE MEDICAMENTOS E INSUMOS ODONTOLÓGICOS
CREATE TABLE IF NOT EXISTS medicamentos (
    id INT AUTO_INCREMENT NOT NULL,
    nombre VARCHAR(100) NOT NULL,
    categoria VARCHAR(50) NOT NULL,
    unidad VARCHAR(20) NOT NULL,
    stock_actual INT NOT NULL DEFAULT 0,
    stock_minimo INT NOT NULL DEFAULT 5,
    descripcion TEXT,
    imagen VARCHAR(255) DEFAULT '',
    PRIMARY KEY (id),
    UNIQUE KEY uq_medicamentos_nombre (nombre),
    INDEX idx_medicamentos_categoria (categoria),
    CONSTRAINT chk_stock_actual_positivo CHECK (stock_actual >= 0),
    CONSTRAINT chk_stock_minimo_positivo CHECK (stock_minimo >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- 3. TABLA DE LOTES (TRAZABILIDAD FARMACOLÓGICA Y ALGORITMO FEFO)
CREATE TABLE IF NOT EXISTS lotes (
    id INT AUTO_INCREMENT NOT NULL,
    id_medicamento INT NOT NULL,
    lote VARCHAR(50) NOT NULL,
    fecha_vencimiento DATE NOT NULL,
    cantidad INT NOT NULL DEFAULT 0,
    PRIMARY KEY (id),
    -- Evita duplicar el mismo código de lote en un mismo medicamento
    UNIQUE KEY uq_medicamento_lote (id_medicamento, lote),
    -- Índice indispensable para optimizar el ordenamiento FEFO (First Expired, First Out)
    INDEX idx_lotes_vencimiento (fecha_vencimiento ASC),
    CONSTRAINT chk_lote_cantidad_positiva CHECK (cantidad >= 0),
    CONSTRAINT fk_lotes_medicamento
        FOREIGN KEY (id_medicamento)
        REFERENCES medicamentos(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- 4. TABLA DE MOVIMIENTOS (KARDEX / AUDITORÍA DE ENTRADAS Y SALIDAS)
CREATE TABLE IF NOT EXISTS movimientos (
    id INT AUTO_INCREMENT NOT NULL,
    tipo VARCHAR(15) NOT NULL,
    fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    id_usuario VARCHAR(20) NOT NULL,
    id_medicamento INT NOT NULL,
    id_lote INT NULL,
    cantidad INT NOT NULL,
    motivo VARCHAR(255) DEFAULT '',
    PRIMARY KEY (id),
    INDEX idx_movimientos_fecha (fecha DESC),
    INDEX idx_movimientos_medicamento (id_medicamento),
    INDEX idx_movimientos_tipo (tipo),
    -- Garantiza que solo existan los tres flujos válidos del inventario
    CONSTRAINT chk_movimiento_tipo CHECK (tipo IN ('Entrada', 'Salida', 'Ajuste')),
    CONSTRAINT chk_movimiento_cantidad CHECK (cantidad > 0),
    CONSTRAINT fk_movimientos_usuario
        FOREIGN KEY (id_usuario)
        REFERENCES usuarios(cedula)
        ON DELETE RESTRICT
        ON UPDATE CASCADE,
    CONSTRAINT fk_movimientos_medicamento
        FOREIGN KEY (id_medicamento)
        REFERENCES medicamentos(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_movimientos_lote
        FOREIGN KEY (id_lote)
        REFERENCES lotes(id)
        ON DELETE SET NULL
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
