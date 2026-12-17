from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTreeWidget,
    QTreeWidgetItem, QMessageBox, QLineEdit
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor, QKeySequence, QShortcut

from db.movimientos_repo import MovimientoRepository
from db.lotes_repo import LoteRepository
from db.medicamentos_repo import MedicamentoRepository
from services.stock_service import StockService
from ui.dialogs import MovimientoDialog
from models.entities import Movimiento


class MovimientosTab(QWidget):
    def __init__(self, main_window, user_session):
        super().__init__()
        self.main_window = main_window
        self.user = user_session
        self.mov_repo = MovimientoRepository()
        self.lote_repo = LoteRepository()
        self.med_repo = MedicamentoRepository()
        self.stock_service = StockService()
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)

        # Fila superior de herramientas y transacciones
        tools = QHBoxLayout()

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("Filtrar movimientos por insumo (Ctrl+F)...")
        self.txt_search.setClearButtonEnabled(True)
        self.txt_search.textChanged.connect(self.load_data)
        self.txt_search.setMinimumHeight(34)
        tools.addWidget(self.txt_search)

        self.btn_entrada = QPushButton("➕ Registrar Entrada (Alt+E)")
        self.btn_entrada.clicked.connect(self._do_entrada)
        self.btn_entrada.setMinimumHeight(32)
        tools.addWidget(self.btn_entrada)

        self.btn_salida = QPushButton("➖ Registrar Salida (Alt+S)")
        self.btn_salida.clicked.connect(self._do_salida)
        self.btn_salida.setMinimumHeight(32)
        tools.addWidget(self.btn_salida)

        self.btn_ajuste = QPushButton("🔧 Ajustes (Alt+A)")
        self.btn_ajuste.clicked.connect(self._do_ajuste)
        self.btn_ajuste.setMinimumHeight(32)
        tools.addWidget(self.btn_ajuste)

        # Control estricto de operaciones de inventario por Rol
        if self.user.rol == "Auditor":
            self.btn_entrada.setVisible(False)
            self.btn_salida.setVisible(False)
            self.btn_ajuste.setVisible(False)

        elif self.user.rol == "Odontólogo":
            self.btn_entrada.setVisible(False)
            self.btn_salida.setVisible(True)
            self.btn_ajuste.setVisible(False)

        elif self.user.rol == "Secretaria":
            self.btn_entrada.setVisible(True)
            self.btn_salida.setVisible(True)
            self.btn_ajuste.setVisible(False)

        elif self.user.rol == "Programador":
            self.btn_entrada.setVisible(True)
            self.btn_salida.setVisible(True)
            self.btn_ajuste.setVisible(True)

        layout.addLayout(tools)

        # Tabla de movimientos
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["ID Mov", "Fecha / Hora", "Tipo", "Medicamento", "Lote", "Cantidad", "Usuario", "Motivo / Observación"])
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        self.tree.setFont(QFont("Segoe UI", 10))
        self.tree.setSortingEnabled(True)
        self.tree.header().setStretchLastSection(True)
        self.tree.setColumnWidth(0, 75)
        self.tree.setColumnWidth(1, 160)
        self.tree.setColumnWidth(2, 90)
        self.tree.setColumnWidth(3, 200)
        self.tree.setColumnWidth(4, 110)
        self.tree.setColumnWidth(5, 100)
        self.tree.setColumnWidth(6, 110)
        self.tree.itemDoubleClicked.connect(self._show_movement_detail)
        layout.addWidget(self.tree)
        QShortcut(QKeySequence("Alt+E"), self, context=Qt.ShortcutContext.WidgetWithChildrenShortcut).activated.connect(self.btn_entrada.click)
        QShortcut(QKeySequence("Alt+S"), self, context=Qt.ShortcutContext.WidgetWithChildrenShortcut).activated.connect(self.btn_salida.click)
        QShortcut(QKeySequence("Alt+A"), self, context=Qt.ShortcutContext.WidgetWithChildrenShortcut).activated.connect(self.btn_ajuste.click)

        def safe_show_movement():
            s = self.tree.selectedItems()
            if s: self._show_movement_detail(s[0], 0)
                
        QShortcut(QKeySequence(Qt.Key.Key_Return), self.tree, context=Qt.ShortcutContext.WidgetShortcut).activated.connect(safe_show_movement)
        QShortcut(QKeySequence(Qt.Key.Key_Enter), self.tree, context=Qt.ShortcutContext.WidgetShortcut).activated.connect(safe_show_movement)
        QShortcut(QKeySequence(Qt.Key.Key_Space), self.tree, context=Qt.ShortcutContext.WidgetShortcut).activated.connect(safe_show_movement)

    def _show_movement_detail(self, item, column):
        mov_id = item.text(0)
        fecha = item.text(1)
        tipo = item.text(2)
        med = item.text(3)
        lote = item.text(4)
        cant = item.text(5)
        usr = item.text(6)
        motivo = item.text(7)

        msg = (
            f"<b>ID Movimiento:</b> {mov_id}<br>"
            f"<b>Fecha / Hora:</b> {fecha}<br>"
            f"<b>Tipo:</b> {tipo}<br>"
            f"<b>Medicamento:</b> {med}<br>"
            f"<b>Lote:</b> {lote}<br>"
            f"<b>Cantidad:</b> {cant}<br>"
            f"<b>Registrado por:</b> {usr}<br>"
            f"<b>Motivo / Observación:</b><br>{motivo}"
        )
        QMessageBox.information(self, f"Detalle de Movimiento #{mov_id}", msg)

    def load_data(self):
        self.tree.clear()
        movs = self.mov_repo.get_all()

        search_term = self.txt_search.text().strip().lower()

        for m in movs:
            # Protección contra posibles valores None en nombre_medicamento
            nombre_med = (m.nombre_medicamento or "").lower()
            if search_term and search_term not in nombre_med:
                continue

            cant = int(m.cantidad or 0)
            if m.tipo == "Entrada":
                cant_str = f"+{abs(cant)} uds"
            elif m.tipo == "Salida":
                cant_str = f"-{abs(cant)} uds"
            else:
                cant_str = f"{cant:+} uds" if cant != 0 else "0 uds"

            # Garantía estricta de cadenas de texto (str) para QTreeWidgetItem en Qt6
            item = QTreeWidgetItem([
                str(m.id or ""),
                str(m.fecha or ""),
                str(m.tipo or ""),
                str(m.nombre_medicamento or ""),
                str(m.codigo_lote or ""),
                cant_str,
                str(m.nombre_usuario or ""),
                str(m.motivo or "")
            ])

            if m.tipo == "Entrada":
                item.setForeground(2, QColor("#15803D"))
            elif m.tipo == "Salida":
                item.setForeground(2, QColor("#DC2626"))
            else:
                item.setForeground(2, QColor("#2563EB"))

            self.tree.addTopLevelItem(item)

    def _do_entrada(self):
        d = MovimientoDialog(self, "Registrar Entrada de Stock", "Entrada")
        if d.exec():
            res = d.result_data
            if not isinstance(res, dict):
                return
            try:
                self.stock_service.register_entrada(
                    med_id=int(res["id_medicamento"]),
                    lote_codigo=str(res["lote"]),
                    fecha_venc=str(res["fecha_vencimiento"]),
                    cantidad=int(res["cantidad"]),
                    user_id=self.user.cedula,
                    motivo=str(res["motivo"])
                )
                self.load_data()
                self.main_window.refresh_all_tabs()
                QMessageBox.information(self, "Entrada Registrada", "El stock e historial se actualizaron correctamente.")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo registrar la entrada: {e}")

    def _do_salida(self):
        d = MovimientoDialog(self, "Registrar Salida de Stock (FEFO)", "Salida")
        if d.exec():
            res = d.result_data
            if not isinstance(res, dict):
                return
            try:
                id_lote_sel = res.get("id_lote")
                if id_lote_sel:
                    lote = self.lote_repo.get_by_id(int(id_lote_sel))
                    # Validación estricta para complacer al linter de Python 3.14
                    if lote is None or not hasattr(lote, "id") or lote.id is None:
                        raise ValueError("El lote seleccionado no existe o es inválido.")
                    
                    cant_salida = int(res["cantidad"])
                    if lote.cantidad < cant_salida:
                        raise ValueError(f"El lote '{lote.lote}' sólo tiene {lote.cantidad} unidades disponibles.")

                    med = self.med_repo.get_by_id(int(res["id_medicamento"]))
                    if not med or med.id is None:
                        raise ValueError("El insumo seleccionado no existe o es inválido.")

                    lote_id_valid = int(lote.id)
                    med_id_valid = int(med.id)

                    self.lote_repo.update_cantidad(lote_id_valid, lote.cantidad - cant_salida)
                    self.med_repo.update_stock(med_id_valid, med.stock_actual - cant_salida)

                    mov = Movimiento(
                        tipo="Salida",
                        id_usuario=self.user.cedula,
                        id_medicamento=med_id_valid,
                        id_lote=lote_id_valid,
                        cantidad=cant_salida,
                        motivo=str(res["motivo"])
                    )
                    self.mov_repo.create(mov)
                    afectados_str = f"Lote: {lote.lote} (-{cant_salida} uds)"
                else:
                    lotes_afectados = self.stock_service.register_salida_fefo(
                        med_id=int(res["id_medicamento"]),
                        cantidad=int(res["cantidad"]),
                        user_id=self.user.cedula,
                        user_role=self.user.rol,
                        motivo=str(res["motivo"])
                    )
                    afectados_str = "\n".join(f"Lote: {codigo} (-{cant} uds)" for codigo, cant in lotes_afectados)

                self.load_data()
                self.main_window.refresh_all_tabs()
                QMessageBox.information(
                    self,
                    "Salida Exitosa",
                    f"Salida registrada exitosamente mediante despacho FEFO:\n\n{afectados_str}"
                )
            except PermissionError as pe:
                QMessageBox.warning(self, "Autorización Requerida", str(pe))
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo completar la salida: {e}")

    def _do_ajuste(self):
        d = MovimientoDialog(self, "Ajustar Stock Físico", "Ajuste")
        if d.exec():
            res = d.result_data
            if not isinstance(res, dict):
                return
            try:
                lote_val = int(res["id_lote"]) if res.get("id_lote") else None
                diferencia = self.stock_service.register_ajuste(
                    med_id=int(res["id_medicamento"]),
                    lote_id=lote_val,
                    cantidad_nueva=int(res["cantidad"]),
                    user_id=self.user.cedula,
                    motivo=str(res["motivo"])
                )
                self.load_data()
                self.main_window.refresh_all_tabs()
                QMessageBox.information(
                    self,
                    "Ajuste Completado",
                    f"Inventario físico actualizado correctamente.\nDiferencia registrada: {diferencia:+} unidades."
                )
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo completar el ajuste: {e}")