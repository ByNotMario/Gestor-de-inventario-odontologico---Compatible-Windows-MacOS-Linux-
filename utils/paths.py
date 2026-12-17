"""=============================================================================
RESOLUCIÓN DE RUTAS DE RECURSOS Y DATOS (UTILS / PATHS.PY)
==============================================================================="""

import os
import sys
from pathlib import Path


def is_frozen() -> bool:
    """Indica si la aplicación se ejecuta empaquetada (PyInstaller / AppImage)."""
    return bool(getattr(sys, "frozen", False))


def resource_dir() -> Path:
    """Directorio de solo lectura con los recursos empaquetados (logo, etc.)."""
    if is_frozen():
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    return Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    """Directorio persistente y escribible para BD SQLite, backups y config."""
    if not is_frozen():
        return resource_dir()

    if sys.platform == "win32":
        base = os.getenv("APPDATA") or os.getenv("LOCALAPPDATA") or str(Path.home())
        path = Path(base) / "ByNotMario" / "ClinicaOdontologica"
    elif sys.platform == "darwin":
        path = Path.home() / "Library" / "Application Support" / "ByNotMario" / "ClinicaOdontologica"
    else:
        base = os.getenv("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
        path = Path(base) / "ByNotMario" / "ClinicaOdontologica"

    path.mkdir(parents=True, exist_ok=True)
    return path


def backups_dir() -> Path:
    """Directorio persistente para las copias de seguridad de SQLite."""
    path = data_dir() / "backups"
    path.mkdir(parents=True, exist_ok=True)
    return path
