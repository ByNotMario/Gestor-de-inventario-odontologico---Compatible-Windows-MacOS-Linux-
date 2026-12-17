"""=============================================================================
VENTANA PRINCIPAL DEL SISTEMA (UI / MAIN_WINDOW.PY) - REVISIÓN ULTRA-SEGURA
==============================================================================="""

import os
import glob
import shutil
from datetime import datetime
from typing import Optional

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QPushButton, QLabel, QFrame, QMessageBox
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QPixmap

from models.entities import Usuario
from ui.theme import apply_theme
from ui.tabs.inventario_tab import InventarioTab
from ui.tabs.lotes_tab import LotesTab
from ui.tabs.movimientos_tab import MovimientosTab
from ui.tabs.alertas_tab import AlertasTab
from ui.tabs.reportes_tab import ReportesTab
from ui.tabs.usuarios_tab import UsuariosTab
from db.connection import DatabaseConnection
from utils.config import Config


class ClinicaInventarioApp(QMainWindow):
    def __init__(self, user_session: Usuario, special_code: str = ""):
        super().__init__()
        self.user: Usuario = user_session
        self.special_code: str = str(special_code or "").strip()
        self.setWindowTitle('Sistema de Inventario Odontológico')
        self.resize(1240, 860)
        self.modo_actual = 2  # 0: Claro, 1: Oscuro, 2: Auto
        self.is_logout = False

        self.db = DatabaseConnection()

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(12)

        # 1. Encabezado institucional
        self._build_header(main_layout)

        # 2. Contenedor de pestañas
        self.notebook = QTabWidget()
        main_layout.addWidget(self.notebook)

        # 3. Construcción modular de pestañas según rol clínico
        self.tab_inv = InventarioTab(self, self.user)
        self.notebook.addTab(self.tab_inv, 'Inventario')

        if self.user.rol in ["Programador", "Secretaria"]:
            self.tab_lot = LotesTab(self, self.user)
            self.notebook.addTab(self.tab_lot, 'Lotes')

        self.tab_mov = MovimientosTab(self, self.user)
        self.notebook.addTab(self.tab_mov, 'Movimientos')

        self.tab_ale = AlertasTab(self, self.user)
        self.notebook.addTab(self.tab_ale, 'Alertas')

        if self.user.rol in ["Programador", "Auditor"]:
            self.tab_rep = ReportesTab(self, self.user)
            self.notebook.addTab(self.tab_rep, 'Reportes')

        if self.user.rol in ["Programador", "Auditor"]:
            self.tab_usr = UsuariosTab(self, self.user, self.special_code)
            self.notebook.addTab(self.tab_usr, 'Usuarios / Claves')

        self.notebook.currentChanged.connect(self._on_tab_changed)
        self._build_menu()
        self._apply_current_theme()

    def _build_header(self, layout):
        self.header_panel = QFrame()
        self.header_panel.setObjectName("headerPanel")

        h_layout = QHBoxLayout(self.header_panel)
        h_layout.setContentsMargins(18, 10, 18, 10)
        h_layout.setSpacing(14)

        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        logo_candidatos = [
            os.path.join(base_dir, "logo.png"),
            os.path.join(base_dir, "assets", "logo.png"),
            os.path.join(base_dir, "ui", "logo.png")
        ]
        logo_path = next((p for p in logo_candidatos if os.path.isfile(p)), None)

        if logo_path:
            pix = QPixmap(logo_path).scaled(
                55, 55, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
            lbl_logo = QLabel()
            lbl_logo.setPixmap(pix)
            h_layout.addWidget(lbl_logo)

        titles_layout = QVBoxLayout()
        titles_layout.setSpacing(2)
        t = QLabel('GESTOR DE INVENTARIO PARA CLÍNICA ODONTOLÓGICA')
        t.setFont(QFont('Segoe UI', 15, QFont.Weight.Bold))
        titles_layout.addWidget(t)

        info_layout = QHBoxLayout()
        self.lbl_user_info = QLabel(f"Operador: <b>{self.user.username}</b> (C.I: {self.user.cedula})")
        self.lbl_user_info.setFont(QFont('Segoe UI', 9))
        info_layout.addWidget(self.lbl_user_info)

        # Distintivo de rol unificado con el azul claro corporativo (#89B9E6) y texto de alto contraste (#061F41)
        lbl_rol_badge = QLabel(f" {self.user.rol.upper()} ")
        lbl_rol_badge.setFont(QFont('Segoe UI', 8, QFont.Weight.Bold))
        lbl_rol_badge.setStyleSheet(
            "background-color: #89B9E6; color: #061F41; "
            "border: 1px solid #7EC4FF; border-radius: 4px; padding: 2px 6px;"
        )
        info_layout.addWidget(lbl_rol_badge)
        info_layout.addStretch()

        titles_layout.addLayout(info_layout)
        h_layout.addLayout(titles_layout)
        h_layout.addStretch()

        # Reloj digital clínico en tiempo real
        clock_layout = QVBoxLayout()
        clock_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_clock_time = QLabel()
        self.lbl_clock_time.setFont(QFont('Segoe UI', 13, QFont.Weight.Bold))
        self.lbl_clock_time.setStyleSheet("color: #184B7A;")
        self.lbl_clock_date = QLabel()
        self.lbl_clock_date.setFont(QFont('Segoe UI', 8))
        self.lbl_clock_date.setStyleSheet("color: #64748B;")

        clock_layout.addWidget(self.lbl_clock_time)
        clock_layout.addWidget(self.lbl_clock_date)
        h_layout.addLayout(clock_layout)

        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self._update_clock)
        self.clock_timer.start(1000)
        self._update_clock()

        hand_cursor = Qt.CursorShape.PointingHandCursor

        self.btn_modo = QPushButton('Auto ⚙')
        self.btn_modo.setCursor(hand_cursor)
        self.btn_modo.clicked.connect(self._toggle_theme)
        self.btn_modo.setMinimumHeight(34)
        h_layout.addWidget(self.btn_modo)

        self.btn_logout = QPushButton('Cerrar Sesión')
        self.btn_logout.setCursor(hand_cursor)
        self.btn_logout.clicked.connect(self._handle_logout)
        self.btn_logout.setMinimumHeight(34)
        h_layout.addWidget(self.btn_logout)

        layout.addWidget(self.header_panel)

    def _update_clock(self):
        ahora = datetime.now()
        self.lbl_clock_time.setText(ahora.strftime("%I:%M:%S %p"))
        self.lbl_clock_date.setText(ahora.strftime("%d/%m/%Y"))

    def _build_menu(self):
        m = self.menuBar()

        a = m.addMenu('Sistema')
        act_refresh = a.addAction('Actualizar Todo (F5)', self.refresh_all_tabs)
        act_refresh.setShortcut('F5')

        act_search = a.addAction('Buscar (Ctrl+F)', self._focus_active_search)
        act_search.setShortcut('Ctrl+F')

        a.addSeparator()
        a.addAction('Cerrar Sesión', self._handle_logout)
        a.addAction('Salir del Sistema', self.close, 'Ctrl+Q')

        # Atajos de menú con parámetro checked protegido contra reasignación
        nav = m.addMenu('Navegación')
        for idx in range(self.notebook.count()):
            tab_name = self.notebook.tabText(idx)
            act_tab = nav.addAction(f"{tab_name} (Ctrl+{idx+1})")
            act_tab.setShortcut(f'Ctrl+{idx+1}')
            act_tab.triggered.connect(lambda checked=False, target_idx=idx: self.notebook.setCurrentIndex(target_idx))

        h = m.addMenu('Ayuda')
        h.addAction('Guía de Uso (F1)', self._open_tutorial, 'F1')
        h.addSeparator()
        h.addAction('Acerca de', lambda: QMessageBox.about(
            self,
            'Acerca de - GESTOR DE INVENTARIO',
            'Sistema de Control de Inventario Odontológico v2.2\n'
            'Desarrollado por\n'
            'ByNotMario en guthib XD'
        ))

        self.status_bar = self.statusBar()
        self.lbl_status_stock = QLabel("🟢 Sistema Operativo y Conectado")
        self.lbl_status_stock.setStyleSheet("font-weight: 600; padding: 2px 8px;")
        self.status_bar.addPermanentWidget(self.lbl_status_stock)

    def _focus_active_search(self):
        current_tab = self.notebook.currentWidget()
        search_box = getattr(current_tab, "txt_search", None)
        if search_box is not None:
            search_box.setFocus()
            search_box.selectAll()

    def _open_tutorial(self):
        from ui.dialogs import TutorialDialog
        d = TutorialDialog(self)
        d.exec()

    def _toggle_theme(self):
        self.modo_actual = (self.modo_actual + 1) % 3
        self._apply_current_theme()

    def _apply_current_theme(self):
        oscuro = bool(apply_theme(self.modo_actual, self))
        modos_text = {0: "Claro 💡", 1: "Oscuro 🕯", 2: "Auto ⚙"}
        self.btn_modo.setText(modos_text[self.modo_actual])

        if oscuro:
            self.header_panel.setStyleSheet(
                'QFrame#headerPanel { background-color: #111D2C; border: 1px solid #2E4F71; border-radius: 10px; }'
                'QLabel { color: #EAF5FF; }'
            )
            self.lbl_clock_time.setStyleSheet("color: #7EC4FF;")
        else:
            self.header_panel.setStyleSheet(
                'QFrame#headerPanel { background-color: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 10px; }'
                'QLabel { color: #061F41; }'
            )
            self.lbl_clock_time.setStyleSheet("color: #184B7A;")

        # Notificar actualización de estilos visuales a todas las pestañas
        for tab_attr in ['tab_inv', 'tab_lot', 'tab_mov', 'tab_ale', 'tab_rep', 'tab_usr']:
            tab_obj = getattr(self, tab_attr, None)
            if tab_obj is not None and hasattr(tab_obj, 'refresh_theme_style'):
                try:
                    tab_obj.refresh_theme_style()
                except Exception:
                    pass

    def _on_tab_changed(self, index):
        """Sincronización Lazy-Load: Actualiza instantáneamente solo la pestaña que acabas de abrir xd"""
        current_widget = self.notebook.widget(index)

        # Extracción dinámica segura: Evita el error estricto de Pylance sobre QWidget
        load_func = getattr(current_widget, 'load_data', None)
        if callable(load_func):
            load_func()

        # Refresca el semáforo global de la barra de estado en tiempo real
        try:
            from services.alert_service import AlertService
            al = AlertService()
            criticos = len(al.get_low_stock_alerts())
            if criticos > 0:
                self.lbl_status_stock.setText(f"⚠️ {criticos} insumos críticos")
                self.lbl_status_stock.setStyleSheet("color: #DC2626; font-weight: bold; padding: 2px 8px;")
            else:
                self.lbl_status_stock.setText("🟢 Stock óptimo")
                self.lbl_status_stock.setStyleSheet("color: #166534; font-weight: 600; padding: 2px 8px;")
        except Exception:
            pass

        # Refresca el semáforo global de la barra de estado en tiempo real
        try:
            from services.alert_service import AlertService
            al = AlertService()
            criticos = len(al.get_low_stock_alerts())
            if criticos > 0:
                self.lbl_status_stock.setText(f"⚠️ {criticos} insumos críticos")
                self.lbl_status_stock.setStyleSheet("color: #DC2626; font-weight: bold; padding: 2px 8px;")
            else:
                self.lbl_status_stock.setText("🟢 Stock óptimo")
                self.lbl_status_stock.setStyleSheet("color: #166534; font-weight: 600; padding: 2px 8px;")
        except Exception:
            pass

    def refresh_all_tabs(self):
        """
        Recarga los datos de todas las pestañas de forma 100% segura.
        Corrige el error de ReportesTab evitando llamadas a métodos inexistentes.
        """
        if hasattr(self, 'tab_inv') and hasattr(self.tab_inv, 'load_data'):
            self.tab_inv.load_data()

        if hasattr(self, 'tab_lot') and hasattr(self.tab_lot, 'load_data'):
            self.tab_lot.load_data()

        if hasattr(self, 'tab_mov') and hasattr(self.tab_mov, 'load_data'):
            self.tab_mov.load_data()

        if hasattr(self, 'tab_ale') and hasattr(self.tab_ale, 'load_data'):
            self.tab_ale.load_data()

        # Inspección dinámica tolerante para ReportesTab (no asume 'load_data')
        rep_tab = getattr(self, 'tab_rep', None)
        if rep_tab is not None:
            for candidate in ('load_data', 'refresh_data', 'actualizar_datos'):
                refresh_func = getattr(rep_tab, candidate, None)
                if callable(refresh_func):
                    refresh_func()
                    break

        if hasattr(self, 'tab_usr') and hasattr(self.tab_usr, 'load_data'):
            self.tab_usr.load_data()

        try:
            from services.alert_service import AlertService
            al = AlertService()
            criticos = len(al.get_low_stock_alerts())
            if criticos > 0:
                self.lbl_status_stock.setText(f"⚠️ {criticos} insumos en stock crítico o agotados")
                self.lbl_status_stock.setStyleSheet("color: #DC2626; font-weight: bold; padding: 2px 8px;")
            else:
                self.lbl_status_stock.setText("🟢 Todos los insumos en niveles óptimos de stock")
                self.lbl_status_stock.setStyleSheet("color: #166534; font-weight: 600; padding: 2px 8px;")
        except Exception:
            pass

    def _handle_logout(self):
        self.is_logout = True
        self.close()

    def closeEvent(self, event):
        if hasattr(self, 'clock_timer') and self.clock_timer.isActive():
            self.clock_timer.stop()
        self._hacer_backup()
        event.accept()

    def _hacer_backup(self):
        try:
            if getattr(self.db, "is_sqlite", False):
                base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                backups_dir = os.path.join(base_dir, "backups")
                os.makedirs(backups_dir, exist_ok=True)

                sqlite_path = getattr(Config, "SQLITE_PATH", "")
                if sqlite_path and os.path.exists(sqlite_path):
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    backup_path = os.path.join(backups_dir, f"backup_ipsfanb_{timestamp}.db")
                    shutil.copy2(sqlite_path, backup_path)

                    # Conservar únicamente los 15 respaldos más recientes
                    archivos = sorted(glob.glob(os.path.join(backups_dir, "backup_ipsfanb_*.db")), key=os.path.getmtime)
                    while len(archivos) > 15:
                        archivo_viejo = archivos.pop(0)
                        try:
                            os.remove(archivo_viejo)
                        except OSError:
                            pass
        except Exception as e:
            print(f"Nota en respaldo de contingencia: {e}")
