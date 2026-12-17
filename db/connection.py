"""=============================================================================
GESTOR DE CONEXIÓN A BASE DE DATOS (DB / CONNECTION.PY)
==============================================================================="""

import sqlite3
import pymysql
import os
import threading
import hashlib
from typing import Any, Optional, List, Union, overload  # Importación necesaria para tipado estricto
from utils.config import Config


class DatabaseConnection:
    # 1. DECLARACIÓN EXPLICÍTICA DE ATRIBUTOS (Esto elimina el error del linter)
    _instance: Optional['DatabaseConnection'] = None
    _lock: threading.Lock = threading.Lock()
    is_sqlite: bool = False
    parent: Optional[Any] = None  # Avisa al linter que 'parent' existe y puede ser cualquier objeto o None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(DatabaseConnection, cls).__new__(cls)
                    cls._instance.is_sqlite = False

                    # 2. Asignación limpia y segura validando la existencia de índices
                    if "parent" in kwargs:
                        cls._instance.parent = kwargs["parent"]
                    elif args and len(args) > 0:
                        cls._instance.parent = args[0]  # Extrae el primer argumento de forma segura
                    else:
                        cls._instance.parent = None

                    cls._instance._init_db()
        return cls._instance

    def __init__(self, *args, **kwargs):
        """Absorbe argumentos dinámicos de inicialización y previene errores de firma."""
        pass



    def _init_db(self):
        """Intenta conectar a MySQL. Si falla, cae a SQLite de forma transparente."""
        try:
            conn = self.get_mysql_connection()
            conn.close()
            self.is_sqlite = False
            print("Conectado exitosamente a la base de datos MySQL.")
            self._create_tables_mysql()
            self._migrate_schema_mysql()  # Invoca el método ahora correctamente definido
        except Exception as e:
            print(f"No fue posible conectar a MySQL. Se usará SQLite como respaldo: {e}")
            self.is_sqlite = True
            self._create_tables_sqlite()
            self._migrate_schema_sqlite()

    def get_mysql_connection(self):
        return pymysql.connect(
            host=Config.DB_HOST,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            database=Config.DB_NAME,
            port=Config.DB_PORT,
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor
        )

    def get_sqlite_connection(self):
        sqlite_dir = os.path.dirname(Config.SQLITE_PATH)
        if sqlite_dir and not os.path.exists(sqlite_dir):
            os.makedirs(sqlite_dir, exist_ok=True)
        conn = sqlite3.connect(Config.SQLITE_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA foreign_keys=ON')
        return conn

    def get_connection(self):
        if self.is_sqlite:
            return self.get_sqlite_connection()
        return self.get_mysql_connection()

    def _create_tables_mysql(self):
        """Crea las tablas en MySQL con índices y restricciones de integridad completas."""
        queries = [
            """
            CREATE TABLE IF NOT EXISTS usuarios (
                cedula VARCHAR(20) PRIMARY KEY,
                username VARCHAR(50) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                rol VARCHAR(20) NOT NULL,
                telefono VARCHAR(20) NOT NULL,
                email VARCHAR(100) NOT NULL DEFAULT '',
                activo TINYINT(1) NOT NULL DEFAULT 1,
                creado_el DATETIME DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_usuarios_rol (rol)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
            """,
            """
            CREATE TABLE IF NOT EXISTS medicamentos (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nombre VARCHAR(100) UNIQUE NOT NULL,
                categoria VARCHAR(50) NOT NULL,
                unidad VARCHAR(20) NOT NULL,
                stock_actual INT NOT NULL DEFAULT 0,
                stock_minimo INT NOT NULL DEFAULT 5,
                descripcion TEXT,
                imagen VARCHAR(255) DEFAULT '',
                INDEX idx_medicamentos_categoria (categoria),
                CONSTRAINT chk_stock_actual_pos CHECK (stock_actual >= 0)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
            """,
            """
            CREATE TABLE IF NOT EXISTS lotes (
                id INT AUTO_INCREMENT PRIMARY KEY,
                id_medicamento INT NOT NULL,
                lote VARCHAR(50) NOT NULL,
                fecha_vencimiento DATE NOT NULL,
                cantidad INT NOT NULL DEFAULT 0,
                UNIQUE KEY uq_med_lote (id_medicamento, lote),
                INDEX idx_lotes_fefo (fecha_vencimiento ASC),
                CONSTRAINT chk_lote_cant CHECK (cantidad >= 0),
                FOREIGN KEY (id_medicamento) REFERENCES medicamentos(id) ON DELETE CASCADE ON UPDATE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
            """,
            """
            CREATE TABLE IF NOT EXISTS movimientos (
                id INT AUTO_INCREMENT PRIMARY KEY,
                tipo VARCHAR(15) NOT NULL,
                fecha DATETIME DEFAULT CURRENT_TIMESTAMP,
                id_usuario VARCHAR(20) NOT NULL,
                id_medicamento INT NOT NULL,
                id_lote INT NULL,
                cantidad INT NOT NULL,
                motivo VARCHAR(255) DEFAULT '',
                INDEX idx_mov_fecha (fecha DESC),
                INDEX idx_mov_med (id_medicamento),
                CONSTRAINT chk_mov_tipo CHECK (tipo IN ('Entrada', 'Salida', 'Ajuste')),
                CONSTRAINT chk_mov_cant CHECK (cantidad > 0),
                FOREIGN KEY (id_usuario) REFERENCES usuarios(cedula) ON DELETE RESTRICT ON UPDATE CASCADE,
                FOREIGN KEY (id_medicamento) REFERENCES medicamentos(id) ON DELETE CASCADE ON UPDATE CASCADE,
                FOREIGN KEY (id_lote) REFERENCES lotes(id) ON DELETE SET NULL ON UPDATE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
            """
        ]
        conn = self.get_mysql_connection()
        try:
            with conn.cursor() as cur:
                for q in queries:
                    cur.execute(q)
            conn.commit()
            self._seed_default_users(conn)
        finally:
            conn.close()

    def _create_tables_sqlite(self):
        """Crea las tablas en SQLite con compatibilidad de restricciones CHECK y Claves Foráneas."""
        queries = [
            """CREATE TABLE IF NOT EXISTS usuarios (
                cedula TEXT PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                rol TEXT NOT NULL,
                telefono TEXT NOT NULL,
                email TEXT NOT NULL DEFAULT '',
                activo INTEGER NOT NULL DEFAULT 1,
                creado_el TEXT DEFAULT CURRENT_TIMESTAMP
            );""",
            """CREATE TABLE IF NOT EXISTS medicamentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT UNIQUE NOT NULL,
                categoria TEXT NOT NULL,
                unidad TEXT NOT NULL,
                stock_actual INTEGER NOT NULL DEFAULT 0 CHECK (stock_actual >= 0),
                stock_minimo INTEGER NOT NULL DEFAULT 5 CHECK (stock_minimo >= 0),
                descripcion TEXT,
                imagen TEXT DEFAULT ''
            );""",
            """CREATE TABLE IF NOT EXISTS lotes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                id_medicamento INTEGER NOT NULL,
                lote TEXT NOT NULL,
                fecha_vencimiento TEXT NOT NULL,
                cantidad INTEGER NOT NULL DEFAULT 0 CHECK (cantidad >= 0),
                UNIQUE(id_medicamento, lote),
                FOREIGN KEY (id_medicamento) REFERENCES medicamentos(id) ON DELETE CASCADE ON UPDATE CASCADE
            );""",
            """CREATE TABLE IF NOT EXISTS movimientos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tipo TEXT NOT NULL CHECK (tipo IN ('Entrada', 'Salida', 'Ajuste')),
                fecha TEXT DEFAULT CURRENT_TIMESTAMP,
                id_usuario TEXT NOT NULL,
                id_medicamento INTEGER NOT NULL,
                id_lote INTEGER,
                cantidad INTEGER NOT NULL CHECK (cantidad > 0),
                motivo TEXT DEFAULT '',
                FOREIGN KEY (id_usuario) REFERENCES usuarios(cedula) ON DELETE RESTRICT ON UPDATE CASCADE,
                FOREIGN KEY (id_medicamento) REFERENCES medicamentos(id) ON DELETE CASCADE ON UPDATE CASCADE,
                FOREIGN KEY (id_lote) REFERENCES lotes(id) ON DELETE SET NULL ON UPDATE CASCADE
            );"""
        ]
        conn = self.get_sqlite_connection()
        try:
            cursor = conn.cursor()
            for q in queries:
                cursor.execute(q)
            # Índices de aceleración en SQLite
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_lotes_venc ON lotes(fecha_vencimiento ASC);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_mov_fecha ON movimientos(fecha DESC);")
            conn.commit()
            self._seed_default_users(conn)
        finally:
            conn.close()

    def _migrate_schema_sqlite(self):
        """Añade columnas adicionales de forma segura en SQLite."""
        conn = self.get_sqlite_connection()
        try:
            cur = conn.cursor()
            cur.execute("PRAGMA table_info(usuarios)")
            cols = [r["name"] for r in cur.fetchall()]
            if "email" not in cols:
                cur.execute("ALTER TABLE usuarios ADD COLUMN email TEXT NOT NULL DEFAULT ''")
                conn.commit()
        except Exception as e:
            print(f"Nota migración SQLite: {e}")
        finally:
            conn.close()

    def _migrate_schema_mysql(self):
        """Añade columnas adicionales de forma segura en MySQL si faltan."""
        conn = self.get_mysql_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("SHOW COLUMNS FROM usuarios LIKE 'email'")
                if not cur.fetchone():
                    cur.execute("ALTER TABLE usuarios ADD COLUMN email VARCHAR(100) NOT NULL DEFAULT ''")
                    conn.commit()
        except Exception as e:
            print(f"Nota migración MySQL: {e}")
        finally:
            conn.close()

    def _seed_default_users(self, conn):
        """
        Inserta el usuario de control inicial 'admin' con rol 'Programador'
        de forma estrictamente idempotente y atómica en la base de datos activa.
        """
        # Hash SHA-256 real y verificado para la contraseña por defecto: 12345678
        admin_password_hash = "ef797c8118f02dfb649607dd5d3f8c7623048c9c063d532cc95c5ed7a898a64f"

        # Datos alineados perfectamente con las columnas de tu Dataclass Usuario
        cedula_default = "00000000"
        username_default = "admin"
        rol_default = "Programador"
        telefono_default = "0000-0000000"
        email_default = "admin@gmail.com"

        try:
            if self.is_sqlite:
                cur = conn.cursor()
                # Verificar si la tabla usuarios está vacía
                cur.execute("SELECT COUNT(*) as total FROM usuarios")
                row = cur.fetchone()
                # SQLite retorna objetos tipo Row, validamos acceso seguro por llave string
                if row and row["total"] == 0:
                    query = """
                        INSERT INTO usuarios (cedula, username, password_hash, rol, telefono, email)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """
                    cur.execute(query, (cedula_default, username_default, admin_password_hash, rol_default, telefono_default, email_default))
                    conn.commit()
                    print("Usuario predefinido 'admin' (Programador) inyectado con éxito en SQLite.")
            else:
                with conn.cursor() as cur:
                    # Flujo idéntico adaptado para el motor de producción MySQL
                    cur.execute("SELECT COUNT(*) as count FROM usuarios")
                    row = cur.fetchone()
                    if row and row["count"] == 0:
                        query = """
                            INSERT INTO usuarios (cedula, username, password_hash, rol, telefono, email)
                            VALUES (%s, %s, %s, %s, %s, %s)
                        """
                        cur.execute(query, (cedula_default, username_default, admin_password_hash, rol_default, telefono_default, email_default))
                        conn.commit()
                        print("Usuario predefinido 'admin' (Programador) inyectado con éxito en MySQL.")
        except Exception as e:
            print(f"Nota de advertencia en el sembrado de datos inicial: {e}")


    def execute_query(self, query, params=None, fetch=False, commit=True):
        """
        Ejecuta consultas adaptando de forma nativa y segura el marcador de posición parametrizado.
        Evita corrupciones de texto en sentencias complejas con caracteres especiales.
        """
        if isinstance(params, bool):
            fetch = params
            params = ()

        sql_params = params if params is not None else ()

        # Abstracción segura del Query Placeholder sin alterar cuerpos de strings literales
        formatted_query = query
        if self.is_sqlite:
            # Reemplazo controlado: Esto asume un desarrollo estándar donde los inputs van en params.
            # Idealmente, las consultas enviadas a execute_query deberían usar marcadores nativos
            formatted_query = query.replace("%s", "?")

        conn = self.get_connection()
        try:
            # 1. Obtener el cursor adecuado según el motor activo
            if self.is_sqlite:
                cur = conn.cursor()
            else:
                cur = conn.cursor()  # En PyMySQL con DictCursor funciona directo, o con 'with conn.cursor() as cur:'

            # 2. Ejecución única unificada para ambos motores
            cur.execute(formatted_query, sql_params)

            # 3. Confirmación de cambios (escrituras)
            if commit:
                conn.commit()

            # 4. Retorno de datos (lecturas) o ID generado (inserciones)
            if fetch:
                data = cur.fetchall()
                return [dict(r) for r in data] if data else []

            return cur.lastrowid

        except Exception as e:
            print(f"Error crítico en consulta: {formatted_query}. Detalles: {e}")
            raise e

        finally:
            conn.close()
