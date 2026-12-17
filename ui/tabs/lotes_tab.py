from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTreeWidget,
    QTreeWidgetItem, QMessageBox, QLineEdit
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QKeySequence, QShortcut

from db.lotes_repo import LoteRepository
from db.medicamentos_repo import MedicamentoRepository
from services.stock_service import StockService
from ui.dialogs import LoteDialog
from models.entities import Lote


class LotesTab(QWidget):
    def __init__(self, main_window, user_session):
        super().__init__()
        self.main_window = main_window
        self.user = user_session
        self.lote_repo = LoteRepository()
        self.med_repo = MedicamentoRepository()
        self.stock_service = StockService()
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)

        # Barra de Herramientas
        tools = QHBoxLayout()

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("Filtrar por código de lote o medicamento...")
        self.txt_search.setClearButtonEnabled(True)
        self.txt_search.textChanged.connect(self.load_data)
        self.txt_search.setMinimumHeight(32)
        tools.addWidget(self.txt_search)

        self.btn_add = QPushButton("Registrar Lote (Ctrl+N)")
        self.btn_add.clicked.connect(self._add_lote)
        self.btn_add.setMinimumHeight(32)
        tools.addWidget(self.btn_add)

        self.btn_edit = QPushButton("Editar Lote (Enter)")
        self.btn_edit.clicked.connect(self._edit_lote)
        self.btn_edit.setMinimumHeight(32)
        tools.addWidget(self.btn_edit)

        if self.user.rol == "Auditor":
            self.btn_add.setVisible(False)
            self.btn_edit.setVisible(False)

        self.btn_del = QPushButton("Eliminar Lote (Supr)")
        self.btn_del.clicked.connect(self._delete_lote)
        self.btn_del.setMinimumHeight(32)
        if self.user.rol != "Programador":
            self.btn_del.setVisible(False)
        tools.addWidget(self.btn_del)

        layout.addLayout(tools)

        # Árbol de visualización
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["ID Lote", "Medicamento", "Código de Lote", "Fecha de Vencimiento", "Stock Disponible"])
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        self.tree.setFont(QFont("Segoe UI", 10))
        self.tree.setSortingEnabled(True)
        self.tree.header().setStretchLastSection(True)
        self.tree.setColumnWidth(0, 80)
        self.tree.setColumnWidth(1, 250)
        self.tree.setColumnWidth(2, 180)
        self.tree.setColumnWidth(3, 180)
        self.tree.setColumnWidth(4, 150)
        layout.addWidget(self.tree)

        QShortcut(QKeySequence("Ctrl+N"), self, context=Qt.ShortcutContext.WidgetWithChildrenShortcut).activated.connect(self.btn_add.click)
        
        safe_edit_lote = lambda: self.btn_edit.click() if self.tree.selectedItems() else None
        safe_del_lote = lambda: self.btn_del.click() if self.tree.selectedItems() else None

        QShortcut(QKeySequence(Qt.Key.Key_Return), self.tree, context=Qt.ShortcutContext.WidgetShortcut).activated.connect(safe_edit_lote)
        QShortcut(QKeySequence(Qt.Key.Key_Enter), self.tree, context=Qt.ShortcutContext.WidgetShortcut).activated.connect(safe_edit_lote)
        QShortcut(QKeySequence(Qt.Key.Key_Delete), self.tree, context=Qt.ShortcutContext.WidgetShortcut).activated.connect(safe_del_lote)

        self.load_data()

    def load_data(self):
        self.tree.clear()
        lotes = self.lote_repo.get_all()
        meds = {m.id: m.nombre for m in self.med_repo.get_all()}

        filter_term = self.txt_search.text().strip().lower()

        for l in lotes:
            med_nombre = meds.get(l.id_medicamento, f"ID: {l.id_medicamento}")

            if filter_term and (filter_term not in l.lote.lower() and filter_term not in med_nombre.lower()):
                continue

            item = QTreeWidgetItem([
                str(l.id),
                med_nombre,
                l.lote,
                l.fecha_vencimiento,
                f"{l.cantidad} unidades"
            ])

            if l.cantidad == 0:
                item.setForeground(4, Qt.GlobalColor.gray)

            self.tree.addTopLevelItem(item)

    def _add_lote(self):
        d = LoteDialog(self, "Registrar Nuevo Lote")
        if d.exec():
            res = d.result_data
            if not res:
                return
            nuevo = Lote(
                id_medicamento=res["id_medicamento"],
                lote=res["lote"],
                fecha_vencimiento=res["fecha_vencimiento"],
                cantidad=res["cantidad"]
            )
            try:
                existente = self.lote_repo.find_by_code(res["id_medicamento"], res["lote"])
                if existente:
                    raise ValueError(f"El lote '{res['lote']}' ya existe para este medicamento. Si desea sumar cantidad, registre una Entrada.")

                self.lote_repo.create(nuevo)
                self.stock_service.recalculate_and_sync_stock(res["id_medicamento"])

                self.load_data()
                self.main_window.refresh_all_tabs()
                QMessageBox.information(self, "Lote Creado", f"El lote '{res['lote']}' se registró correctamente.")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo guardar el lote: {e}")

    def _edit_lote(self):
        s = self.tree.selectedItems()
        if not s:
            QMessageBox.warning(self, "Advertencia", "Seleccione un lote para editar.")
            return

        lote_id = int(s[0].text(0))
        lote_obj = self.lote_repo.get_by_id(lote_id)
        if not lote_obj:
            return

        d = LoteDialog(self, "Editar Lote", lote_obj)
        if d.exec():
            res = d.result_data
            if not res:
                return
            lote_obj.lote = res["lote"]
            lote_obj.fecha_vencimiento = res["fecha_vencimiento"]
            lote_obj.cantidad = res["cantidad"]

            try:
                self.lote_repo.update(lote_obj)
                self.stock_service.recalculate_and_sync_stock(lote_obj.id_medicamento)

                self.load_data()
                self.main_window.refresh_all_tabs()
                QMessageBox.information(self, "Actualizado", "Lote actualizado correctamente.")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo actualizar el lote: {e}")

    def _delete_lote(self):
        s = self.tree.selectedItems()
        if not s:
            QMessageBox.warning(self, "Advertencia", "Seleccione un lote para eliminar.")
            return

        lote_id = int(s[0].text(0))
        lote_code = s[0].text(2)
        med_nombre = s[0].text(1)

        btn_yes = QMessageBox.StandardButton.Yes
        btn_no = QMessageBox.StandardButton.No

        if QMessageBox.question(
            self, 
            "Confirmar Eliminación", 
            f"¿Está seguro de eliminar el lote '{lote_code}' de '{med_nombre}'?\nEsto afectará el stock global del medicamento.", 
            btn_yes | btn_no
        ) == btn_yes:
            try:
                lote_obj = self.lote_repo.get_by_id(lote_id)
                med_id = lote_obj.id_medicamento if lote_obj else None

                self.lote_repo.delete(lote_id)
                if med_id:
                    self.stock_service.recalculate_and_sync_stock(med_id)

                self.load_data()
                self.main_window.refresh_all_tabs()
                QMessageBox.information(self, "Eliminado", "Lote eliminado exitosamente.")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo eliminar el lote: {e}")