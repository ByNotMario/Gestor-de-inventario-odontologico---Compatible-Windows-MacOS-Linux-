"""Define la paleta corporativa y aplica las hojas de estilo QSS."""

from PySide6.QtWidgets import QApplication

COLOR_DEEP_OCEAN   = "#123A62"
COLOR_FROZEN_AQUA  = "#F5F9FF"
COLOR_AIRY_BLUE    = "#CFE6FF"
COLOR_DARK_BG      = "#06233A"

# HOJA DE ESTILOS QSS — MODO CLARO
QSS_LIGHT = f"""
QMainWindow, QDialog {{
    background-color: {COLOR_FROZEN_AQUA};
}}
QWidget {{
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 13px;
    color: {COLOR_DEEP_OCEAN};
    background-color: {COLOR_FROZEN_AQUA};
}}
QLabel {{
    color: {COLOR_DEEP_OCEAN};
    background-color: transparent;
}}
QPushButton {{
    background-color: #EAF4FF;
    color: {COLOR_DEEP_OCEAN};
    border: 1px solid #D0E5FF;
    border-radius: 8px;
    padding: 7px 16px;
    font-weight: 600;
}}
QPushButton:hover {{
    background-color: #D9ECFF;
    border-color: #AFCFFF;
}}
QTabWidget::pane {{
    border: 1px solid #D8E9FF;
    background-color: #FFFFFF;
    border-radius: 10px;
    top: -1px;
}}
QTabBar::tab {{
    background-color: #ECF5FF;
    color: {COLOR_DEEP_OCEAN};
    padding: 9px 18px;
    font-weight: 600;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    margin-right: 3px;
    border: 1px solid #D5E8FF;
}}
QTabBar::tab:selected {{
    background-color: #FFFFFF;
    color: {COLOR_DEEP_OCEAN};
    border-bottom: 2px solid #184B7A;
}}
QLineEdit, QComboBox, QDateEdit, QSpinBox {{
    background-color: #FFFFFF;
    color: {COLOR_DEEP_OCEAN};
    border: 1px solid #CBD5E1;
    border-radius: 7px;
    padding: 6px 8px;
}}
QTreeWidget {{
    background-color: #FFFFFF;
    color: #061F41;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 4px;
}}
QTreeWidget::item:selected {{
    background-color: #E0F2FE;
    color: #0369A1;
    font-weight: bold;
}}
QHeaderView::section {{
    background-color: #061F41;
    color: #FFFFFF;
    padding: 8px;
    font-weight: bold;
    border: none;
}}
"""

# HOJA DE ESTILOS QSS — MODO OSCURO
QSS_DARK = f"""
QMainWindow, QDialog {{
    background-color: {COLOR_DARK_BG};
}}
QWidget {{
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 13px;
    color: #EAF5FF;
    background-color: {COLOR_DARK_BG};
}}
QLabel {{
    color: #EAF5FF;
    background-color: transparent;
}}
QPushButton {{
    background-color: #1B3551;
    color: #EAF5FF;
    border: 1px solid #2B4F78;
    border-radius: 8px;
    padding: 7px 16px;
    font-weight: 600;
}}
QPushButton:hover {{
    background-color: #234B77;
    color: #FFFFFF;
}}
QTabWidget::pane {{
    border: 1px solid #2E4F71;
    background-color: #111D2C;
    border-radius: 10px;
    top: -1px;
}}
QTabBar::tab {{
    background-color: #17273A;
    color: #DCEEFF;
    padding: 9px 18px;
    font-weight: 600;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    margin-right: 3px;
    border: 1px solid #2D4765;
}}
QTabBar::tab:selected {{
    background-color: #7EC4FF;
    color: #0D1727;
    font-weight: bold;
}}
QLineEdit, QComboBox, QDateEdit, QSpinBox {{
    background-color: #121E2C;
    color: #EAF5FF;
    border: 1px solid #2E4F71;
    border-radius: 7px;
    padding: 6px 8px;
}}
QTreeWidget {{
    background-color: #111D2C;
    color: #EAF5FF;
    border: 1px solid #2E4F71;
    border-radius: 8px;
    padding: 4px;
}}
QTreeWidget::item:selected {{
    background-color: #7EC4FF;
    color: #0D1727;
    font-weight: bold;
}}
QHeaderView::section {{
    background-color: #162436;
    color: #BFE3FF;
    padding: 8px;
    font-weight: bold;
    border: 1px solid #2D4765;
}}
"""

def _detect_system_dark() -> bool:
    """Detecta si el sistema operativo está configurado en modo oscuro."""
    try:
        import darkdetect
        return darkdetect.theme() == "Dark"
    except Exception:
        return False


def apply_theme(modo_actual: int, qt_window=None) -> bool:
    """Aplica el tema visual validando el tipo de aplicación para evitar errores de Pylance."""
    app = QApplication.instance()
    # Verificación explícita de tipo para habilitar setStyle y setStyleSheet sin advertencias
    if not isinstance(app, QApplication):
        return False

    app.setStyle("Fusion")

    if modo_actual == 0:
        es_oscuro = False
    elif modo_actual == 1:
        es_oscuro = True
    else:
        try:
            import darkdetect
            es_oscuro = darkdetect.theme() == "Dark"
        except Exception:
            es_oscuro = False

    app.setStyleSheet(QSS_DARK if es_oscuro else QSS_LIGHT)
    return es_oscuro