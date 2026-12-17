"""=============================================================================
Compatibilidad Universal: Windows / Linux / macOS
==============================================================================="""

print("""\n\n\n
===================================================================
===================================================================
  ____  _       _    _____   _    ____  ____  _______     ______
 | __ )| |     / \  |__  /  / \  |  _ \|  _ \| ____\ \   / / ___|
 |  _ \| |    / _ \   / /  / _ \ | |_) | | | |  _|  \ \ / /\___ \
 | |_) | |___/ ___ \ / /_ / ___ \|  _ <| |_| | |___  \ V /  ___) |
 |____/|_____/_/   \_\____/_/   \_\_| \_\____/|_____|  \_/  |____/
 ===================================================================
 ===================================================================\n\n\n
   """)
import sys
import os
import site
import gc
from pathlib import Path

# =============================================================================
# 1. OPTIMIZACIONES MULTIPLATAFORMA ANTES DE INICIALIZAR QT
# =============================================================================

# Soporte Wayland / X11 para Linux sin cuelgues de ventana
if sys.platform.startswith("linux"):
    if "QT_QPA_PLATFORM" not in os.environ:
        os.environ["QT_QPA_PLATFORM"] = "wayland;xcb"

# Desactivar logs innecesarios de red/servicios de Qt para acelerar arranque
os.environ["QT_LOGGING_RULES"] = "*.debug=false;qt.qpa.*=false"

# =============================================================================
# 2. LOCALIZACIÓN INTELIGENTE DEL ENTORNO VIRTUAL (.venv / venv)
# =============================================================================
BASE_DIR = Path(__file__).resolve().parent
PARENT_DIR = BASE_DIR.parent

# Registrar directorios en sys.path prioritariamente
for path in [str(BASE_DIR), str(PARENT_DIR)]:
    if path not in sys.path:
        sys.path.insert(0, path)

# Escaneo dinámico de librerías para Windows, Linux y macOS
for search_root in [BASE_DIR, PARENT_DIR]:
    for venv_dir in [".venv", "venv", "env"]:
        cand = search_root / venv_dir
        if cand.is_dir():
            # Windows: Lib/site-packages
            # Linux/macOS: lib/pythonX.Y/site-packages
            sp_candidates = list(cand.glob("**/site-packages"))
            for sp in sp_candidates:
                if sp.is_dir():
                    site.addsitedir(str(sp))
                    if sys.platform == "win32":
                        # Carga de binarios C++ de PySide6 en Windows
                        for sub in [sp / "PySide6", sp / "shiboken6"]:
                            if sub.is_dir() and hasattr(os, "add_dll_directory"):
                                try:
                                    os.add_dll_directory(str(sub))
                                except Exception:
                                    pass
            break

# Agrupación correcta en barra de tareas en Windows
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ipsfanb.clinica.inventario.2.1")
    except Exception:
        pass

# =============================================================================
# 3. IMPORTACIONES DEL ENTORNO QT
# =============================================================================
try:
    from PySide6.QtWidgets import QApplication, QStyleFactory, QDialog, QMessageBox
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QFont, QIcon
except ImportError as exc:
    print(f"\n[ERROR CRÍTICO] Dependencias de PySide6 no encontradas: {exc}")
    print("Ejecute en su terminal: pip install PySide6 openpyxl pymysql python-dotenv\n")
    sys.exit(1)

from ui.login import LoginDialog
from ui.main_window import ClinicaInventarioApp
from db.connection import DatabaseConnection
from models.entities import Usuario


def setup_universal_styling(app: QApplication):
    """Garantiza la misma apariencia visual y velocidad en Windows, Linux y Mac."""
    # 1. Forzar estilo Fusion (El único 100% idéntico en todos los sistemas)
    fusion = QStyleFactory.create('Fusion')
    if fusion:
        app.setStyle(fusion)

    # 2. Pila de tipografía universal (Evita búsquedas lentas en el disco)
    font_stack = ["Segoe UI", "Ubuntu", "-apple-system", "Helvetica Neue", "Arial", "sans-serif"]
    base_font = QFont(font_stack, 10)
    app.setFont(base_font)

    # 3. Icono institucional si existe
    logo_path = BASE_DIR / "logo.png"
    if logo_path.is_file():
        app.setWindowIcon(QIcon(str(logo_path)))


def global_exception_handler(exctype, value, tb):
    """Intercepta errores no controlados para que la app no colapse en silencio."""
    import traceback
    error_msg = "".join(traceback.format_exception(exctype, value, tb))
    print(f"\n[ERROR DEL SISTEMA]:\n{error_msg}", file=sys.stderr)

    if QApplication.instance():
        QMessageBox.critical(
            None,
            "Error Inesperado",
            f"Se ha producido una excepción no controlada:\n\n{value}\n\nConsulte los registros para más detalles."
        )


def main():
    sys.excepthook = global_exception_handler

    # Política de escalado perfecto para monitores Full HD, 2K y 4K
    if hasattr(Qt, "HighDpiScaleFactorRoundingPolicy"):
        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )

    app = QApplication(sys.argv)
    app.setApplicationName("Clinica Odontologica")
    app.setOrganizationName("ByNotMario")

    # Aplicar motor visual multiplataforma
    setup_universal_styling(app)

    # Inicializar Base de Datos (MySQL o SQLite) de forma segura
    try:
        DatabaseConnection()
    except Exception as e:
        QMessageBox.critical(
            None,
            "Fallo de Persistencia",
            f"No fue posible establecer la infraestructura de datos:\n{e}"
        )
        sys.exit(1)

    # Bucle principal de sesiones
    while True:
        login = LoginDialog()
        result = login.exec()

        is_accepted = (result == 1) or (result == getattr(QDialog.DialogCode, 'Accepted', 1))
        if not is_accepted:
            break

        user = getattr(login, "logged_user", None)
        if not user or not isinstance(user, Usuario):
            continue

        raw_code = getattr(login, "special_code", "")
        special_code: str = str(raw_code).strip() if raw_code is not None else ""

        # Instanciar ventana principal
        window = ClinicaInventarioApp(user, special_code)
        window.is_logout = False
        window.show()

        app.exec()

        was_logout = getattr(window, "is_logout", False)

        # Limpieza de memoria exhaustiva para reiniciar sesión rápidamente
        window.deleteLater()
        del window
        app.processEvents()
        gc.collect()

        if was_logout:
            continue
        else:
            break

    sys.exit(0)


if __name__ == '__main__':
    main()
