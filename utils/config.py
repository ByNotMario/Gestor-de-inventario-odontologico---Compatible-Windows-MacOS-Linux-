"""=============================================================================
CONFIGURACIÓN CENTRALIZADA (UTILS / CONFIG.PY)
==============================================================================="""

import os
import json
import shutil
import pymysql
from dotenv import load_dotenv
from utils.paths import is_frozen, resource_dir, data_dir

# Determinar la ruta base absoluta del proyecto de forma invariable
BASE_DIR = str(resource_dir())
# En ejecución empaquetada los datos persistentes van al directorio de usuario
DATA_DIR = str(data_dir())
PERSIST_DIR = DATA_DIR if is_frozen() else BASE_DIR

CONFIG_FILE_PATH = os.getenv("CONFIG_FILE_PATH", os.path.join(PERSIST_DIR, "config.json"))
SQLITE_DEFAULT_PATH = os.path.join(PERSIST_DIR, "data", "inventario_clinica.db")

# En la primera ejecución empaquetada, sembrar config.json desde los recursos
if is_frozen() and not os.path.exists(CONFIG_FILE_PATH):
    bundled_config = os.path.join(BASE_DIR, "config.json")
    if os.path.exists(bundled_config):
        try:
            shutil.copy2(bundled_config, CONFIG_FILE_PATH)
        except Exception:
            pass

# Cargar variables de entorno del archivo .env si existe en la raíz
load_dotenv(os.path.join(PERSIST_DIR, ".env"))


def _safe_int_env(key: str, default: int) -> int:
    """Convierte de forma segura variables de entorno a entero, resistiendo valores vacíos."""
    val = os.getenv(key)
    if val is None or not str(val).strip():
        return default
    try:
        return int(str(val).strip())
    except ValueError:
        return default


class Config:
    # 1. Configuración del Servidor MySQL
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "clinica_ipsfanb")
    DB_PORT = _safe_int_env("DB_PORT", 3306)

    # 2. Configuración de Base de Datos SQLite (Persistente en disco)
    _raw_sqlite = os.getenv("SQLITE_PATH", SQLITE_DEFAULT_PATH)
    if not _raw_sqlite or _raw_sqlite.strip() in (":memory:", ""):
        SQLITE_PATH = SQLITE_DEFAULT_PATH
    elif not os.path.isabs(_raw_sqlite):
        SQLITE_PATH = os.path.abspath(os.path.join(BASE_DIR, _raw_sqlite))
    else:
        SQLITE_PATH = _raw_sqlite

    # 3. Parámetros Clínicos Operativos
    DIAS_VENCIMIENTO_ALERTA = _safe_int_env("DIAS_VENCIMIENTO_ALERTA", 30)

    @classmethod
    def get_db_config(cls) -> dict:
        """Retorna el diccionario de conexión normalizado para PyMySQL."""
        return {
            "host": cls.DB_HOST,
            "user": cls.DB_USER,
            "password": cls.DB_PASSWORD,
            "database": cls.DB_NAME,
            "port": cls.DB_PORT,
            "charset": "utf8mb4",
            "cursorclass": pymysql.cursors.DictCursor
        }

    @classmethod
    def save_alert_settings(cls, dias: int):
        """
        Guarda la configuración de alertas en config.json de manera segura
        sin sobreescribir ni destruir otras configuraciones presentes.
        """
        try:
            dias_val = int(dias)
            if dias_val <= 0:
                raise ValueError("Los días de alerta deben ser un número positivo.")
        except (ValueError, TypeError):
            dias_val = 30

        cls.DIAS_VENCIMIENTO_ALERTA = dias_val

        # Leer configuración existente para no destruirla
        current_data = {}
        if os.path.exists(CONFIG_FILE_PATH):
            try:
                with open(CONFIG_FILE_PATH, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                    if content:
                        current_data = json.loads(content)
            except Exception as e:
                print(f"Nota: No se pudo leer configuración previa para fusionar ({e}). Se creará una nueva.")

        current_data["DIAS_VENCIMIENTO_ALERTA"] = dias_val

        try:
            config_dir = os.path.dirname(CONFIG_FILE_PATH)
            if config_dir and not os.path.exists(config_dir):
                os.makedirs(config_dir, exist_ok=True)

            with open(CONFIG_FILE_PATH, "w", encoding="utf-8") as f:
                json.dump(current_data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error guardando configuración en {CONFIG_FILE_PATH}: {e}")

    @classmethod
    def load_persisted_settings(cls):
        """Carga configuraciones persistidas desde config.json asegurando validación de tipos."""
        if os.path.exists(CONFIG_FILE_PATH):
            try:
                with open(CONFIG_FILE_PATH, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                    if not content:
                        return
                    data = json.loads(content)
                    if isinstance(data, dict):
                        dias = data.get("DIAS_VENCIMIENTO_ALERTA")
                        if dias is not None:
                            cls.DIAS_VENCIMIENTO_ALERTA = int(dias)
            except Exception as e:
                print(f"Nota: Usando valores por defecto tras advertencia en {CONFIG_FILE_PATH}: {e}")


# Inicializar configuraciones persistidas
Config.load_persisted_settings()
