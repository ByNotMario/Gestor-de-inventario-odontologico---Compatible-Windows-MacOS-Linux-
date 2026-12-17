"""Permite al rol Auditor consultar en modo SOLO LECTURA y al Programador gestionar cuentas de emergencia."""

import hashlib
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QTreeWidget,
    QTreeWidgetItem, QFrame, QMessageBox, QDialog, QPushButton, QInputDialog
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from db.usuarios_repo import UsuarioRepository


class UsuariosTab(QWidget):
    def __init__(self, main_window, user_session, special_code=""):
        super().__init__()
        self.main_window = main_window
        self.user = user_session
        self.special_code = special_code
        self.user_repo = UsuarioRepository()
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(12)

        # Panel informativo con la Clave Especial
        info_frame = QFrame()
        info_frame.setStyleSheet("""
            QFrame {
                background-color: #31465A;
                border: 2px solid #89B9E6;
                border-radius: 12px;
                padding: 14px;
            }
            QLabel {
                color: #D9F0FF;
            }
        """)
        info_layout = QVBoxLayout(info_frame)

        lbl_title = QLabel("Registro de Usuarios y Credenciales del Sistema")
        lbl_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        info_layout.addWidget(lbl_title)

        lbl_desc = QLabel("Consulta de usuarios registrados y claves activas del sistema.")
        lbl_desc.setFont(QFont("Segoe UI", 9))
        lbl_desc.setStyleSheet("color: #89B9E6;")
        info_layout.addWidget(lbl_desc)

        key_layout = QHBoxLayout()
        key_layout.setContentsMargins(0, 8, 0, 0)

        lbl_key_tag = QLabel("🔑 Clave Especial de Registro Actual:")
        lbl_key_tag.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        key_layout.addWidget(lbl_key_tag)

        self.lbl_special_val = QLabel(self.special_code if self.special_code else "N/A")
        self.lbl_special_val.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        self.lbl_special_val.setStyleSheet("color: #061F41; background-color: #89B9E6; border: 1px solid #D9F0FF; padding: 4px 14px; border-radius: 6px;")
        key_layout.addWidget(self.lbl_special_val)
        key_layout.addStretch()

        info_layout.addLayout(key_layout)
        layout.addWidget(info_frame)

        # Barra de filtro
        filter_layout = QHBoxLayout()
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("Buscar usuario por Cédula, Usuario, Correo o Teléfono...")
        self.txt_search.setClearButtonEnabled(True)
        self.txt_search.textChanged.connect(self.load_data)
        self.txt_search.setMinimumHeight(34)
        filter_layout.addWidget(self.txt_search)
        layout.addLayout(filter_layout)

        # Tabla de visualización
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Cédula de Identidad", "Nombre de Usuario", "Correo Electrónico", "Teléfono", "Rol de Acceso"])
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        self.tree.setFont(QFont("Segoe UI", 10))
        self.tree.setSortingEnabled(True)
        self.tree.header().setStretchLastSection(True)
        self.tree.setColumnWidth(0, 150)
        self.tree.setColumnWidth(1, 160)
        self.tree.setColumnWidth(2, 220)
        self.tree.setColumnWidth(3, 140)
        self.tree.itemDoubleClicked.connect(self._show_user_details)
        layout.addWidget(self.tree)

        # Atajos con sangría exacta de 8 espacios (sin ningún 'def' colgando arriba)
        show_usr = lambda: self._show_user_details(self.tree.selectedItems()[0], 0) if self.tree.selectedItems() else None
        QShortcut(QKeySequence(Qt.Key.Key_Return), self.tree, context=Qt.ShortcutContext.WidgetShortcut).activated.connect(show_usr)
        QShortcut(QKeySequence(Qt.Key.Key_Enter), self.tree, context=Qt.ShortcutContext.WidgetShortcut).activated.connect(show_usr)
        QShortcut(QKeySequence(Qt.Key.Key_Space), self.tree, context=Qt.ShortcutContext.WidgetShortcut).activated.connect(show_usr)

        self.load_data()

    def set_special_code(self, code: str):
        self.special_code = code
        if hasattr(self, 'lbl_special_val'):
            self.lbl_special_val.setText(code)

    def load_data(self):
        self.tree.clear()
        try:
            usuarios = self.user_repo.get_all()
        except Exception as e:
            print(f"Error cargando usuarios: {e}")
            return

        search_term = self.txt_search.text().strip().lower()

        for u in usuarios:
            if u.rol == "Programador" or u.username == "admin":
                continue

            if search_term and (
                search_term not in u.cedula.lower() and
                search_term not in u.username.lower() and
                search_term not in u.email.lower() and
                search_term not in u.telefono.lower()
            ):
                continue

            item = QTreeWidgetItem([
                u.cedula,
                u.username,
                u.email if u.email else "No registrado",
                u.telefono,
                u.rol
            ])
            self.tree.addTopLevelItem(item)

    def _show_user_details(self, item, column):
        cedula = item.text(0)
        username = item.text(1)
        email = item.text(2)
        telefono = item.text(3)
        rol = item.text(4)

        d = QDialog(self)
        d.setWindowTitle(f"Detalles de Usuario: {username}")
        d.resize(360, 280)
        d.setWindowFlags(d.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        lay = QVBoxLayout(d)
        lay.setContentsMargins(20, 20, 20, 20)
        lay.setSpacing(10)

        title = QLabel(f"Información de {username}")
        title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(title)

        lay.addWidget(QLabel(f"<b>Cédula:</b> {cedula}"))
        lay.addWidget(QLabel(f"<b>Usuario:</b> {username}"))
        lay.addWidget(QLabel(f"<b>Correo:</b> {email}"))
        lay.addWidget(QLabel(f"<b>Teléfono:</b> {telefono}"))
        lay.addWidget(QLabel(f"<b>Rol:</b> {rol}"))

        lay.addSpacing(10)

        if self.user.rol == "Programador":
            btn_reset = QPushButton("🔑 Restablecer Contraseña (Admin)")
            btn_reset.setMinimumHeight(32)
            btn_reset.clicked.connect(lambda: self._reset_user_password(cedula, username, d))
            lay.addWidget(btn_reset)

            btn_delete = QPushButton("🗑 Eliminar Cuenta de Usuario")
            btn_delete.setStyleSheet("background-color: #7F1D1D; color: #FFFFFF;")
            btn_delete.setMinimumHeight(32)
            btn_delete.clicked.connect(lambda: self._delete_user_account(cedula, username, d))
            lay.addWidget(btn_delete)
        else:
            lbl_info = QLabel("Nota: Modo Auditoría (Solo Lectura). No se permite la edición directa.")
            lbl_info.setWordWrap(True)
            lbl_info.setStyleSheet("color: #89B9E6; font-size: 11px;")
            lay.addWidget(lbl_info)

        d.exec()

    def _reset_user_password(self, cedula, username, dialog_parent):
        import hashlib
        from PySide6.QtWidgets import QInputDialog
        new_pwd, ok = QInputDialog.getText(
            dialog_parent, "Restablecer Contraseña",
            f"Ingrese la nueva contraseña provisoria para '{username}':",
            QLineEdit.EchoMode.Password
        )
        if ok and new_pwd:
            if len(new_pwd) < 8:
                QMessageBox.warning(dialog_parent, "Error", "La contraseña debe tener al menos 8 caracteres.")
                return
            new_hash = hashlib.sha256(new_pwd.encode('utf-8')).hexdigest()
            self.user_repo.update_password(cedula, new_hash)
            QMessageBox.information(dialog_parent, "Éxito", f"Contraseña restablecida exitosamente para '{username}'.")
            dialog_parent.accept()

    def _delete_user_account(self, cedula, username, dialog_parent):
            if QMessageBox.question(
                dialog_parent, "Confirmar Eliminación",
                f"¿Está seguro de eliminar definitivamente la cuenta '{username}' (C.I: {cedula})?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            ) == QMessageBox.StandardButton.Yes:
                self.user_repo.delete(cedula)
                QMessageBox.information(dialog_parent, "Eliminado", f"La cuenta de '{username}' ha sido eliminada.")
                dialog_parent.accept()
                self.load_data()