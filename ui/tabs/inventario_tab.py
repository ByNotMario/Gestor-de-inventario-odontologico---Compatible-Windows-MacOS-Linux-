import os
import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QLineEdit,
    QComboBox, QTreeWidget, QTreeWidgetItem, QMessageBox, QScrollArea, QDialog,
    QFileDialog, QFrame
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QPixmap, QKeySequence, QShortcut

from db.medicamentos_repo import MedicamentoRepository
from services.stock_service import StockService
from services.excel_service import ExcelService
from ui.dialogs import MedicamentoDialog
from models.entities import Medicamento


class InventarioTab(QWidget):
    def __init__(self, main_window, user_session):
        super().__init__()
        self.main_window = main_window
        self.user = user_session
        self.med_repo = MedicamentoRepository()
        self.stock_service = StockService()
        self.excel_service = ExcelService()
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(12)

        # Panel de Tarjetas Métricas KPI para Presentación Ejecutiva
        kpi_layout = QHBoxLayout()
        kpi_layout.setSpacing(12)

        card_total = QFrame()
        card_total.setStyleSheet("QFrame { background-color: #F8FAFC; border: 1px solid #CBD5E1; border-radius: 10px; padding: 10px; }")
        c1 = QVBoxLayout(card_total)
        c1.setContentsMargins(5, 5, 5, 5)
        lbl_t1 = QLabel("📦 CATÁLOGO ACTIVO")
        lbl_t1.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        lbl_t1.setStyleSheet("color: #475569;")
        self.lbl_kpi_total = QLabel("0 insumos")
        self.lbl_kpi_total.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        self.lbl_kpi_total.setStyleSheet("color: #0F172A;")
        c1.addWidget(lbl_t1)
        c1.addWidget(self.lbl_kpi_total)
        kpi_layout.addWidget(card_total)

        card_crit = QFrame()
        card_crit.setStyleSheet("QFrame { background-color: #FEF2F2; border: 1px solid #FECACA; border-radius: 10px; padding: 10px; }")
        c2 = QVBoxLayout(card_crit)
        c2.setContentsMargins(5, 5, 5, 5)
        lbl_t2 = QLabel("⚠️ STOCK BAJO O AGOTADO")
        lbl_t2.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        lbl_t2.setStyleSheet("color: #991B1B;")
        self.lbl_kpi_crit = QLabel("0 alertas")
        self.lbl_kpi_crit.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        self.lbl_kpi_crit.setStyleSheet("color: #DC2626;")
        c2.addWidget(lbl_t2)
        c2.addWidget(self.lbl_kpi_crit)
        kpi_layout.addWidget(card_crit)

        card_cats = QFrame()
        card_cats.setStyleSheet("QFrame { background-color: #F0FDF4; border: 1px solid #BBF7D0; border-radius: 10px; padding: 10px; }")
        c3 = QVBoxLayout(card_cats)
        c3.setContentsMargins(5, 5, 5, 5)
        lbl_t3 = QLabel("🏢 LÍNEAS DE TRATAMIENTO")
        lbl_t3.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        lbl_t3.setStyleSheet("color: #166534;")
        self.lbl_kpi_cats = QLabel("0 líneas")
        self.lbl_kpi_cats.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        self.lbl_kpi_cats.setStyleSheet("color: #15803D;")
        c3.addWidget(lbl_t3)
        c3.addWidget(self.lbl_kpi_cats)
        kpi_layout.addWidget(card_cats)

        layout.addLayout(kpi_layout)

        # Fila de herramientas clínicas
        tools_layout = QHBoxLayout()
        tools_layout.setSpacing(8)

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("Buscar por insumo, marca o indicación clínica (Ctrl+F)...")
        self.txt_search.setClearButtonEnabled(True)
        self.txt_search.textChanged.connect(self.load_data)
        self.txt_search.setMinimumHeight(34)
        tools_layout.addWidget(self.txt_search)

        self.cb_cat = QComboBox()
        self.cb_cat.addItem("Todas las Categorías")
        self.cb_cat.currentTextChanged.connect(self.load_data)
        self.cb_cat.setMinimumHeight(34)
        tools_layout.addWidget(self.cb_cat)

        self.btn_add = QPushButton("➕ Agregar Insumo (Ctrl+N)")
        self.btn_add.setStyleSheet("background-color: #184B7A; color: #FFFFFF; font-weight: bold;")
        self.btn_add.clicked.connect(self._add_med)
        self.btn_add.setMinimumHeight(34)

        self.btn_edit = QPushButton("✏️ Editar (Enter)")
        self.btn_edit.clicked.connect(self._edit_med)
        self.btn_edit.setMinimumHeight(34)

        if self.user.rol in ["Odontólogo", "Auditor"]:
            self.btn_add.setVisible(False)
            self.btn_edit.setVisible(False)

        tools_layout.addWidget(self.btn_add)
        tools_layout.addWidget(self.btn_edit)

        self.btn_del = QPushButton("🗑 Eliminar (Supr)")
        self.btn_del.setStyleSheet("color: #DC2626;")
        self.btn_del.clicked.connect(self._delete_med)
        self.btn_del.setMinimumHeight(34)
        if self.user.rol != "Programador":
            self.btn_del.setVisible(False)
        tools_layout.addWidget(self.btn_del)

        self.btn_img = QPushButton("📷 Ver Insumo (Espacio)")
        self.btn_img.clicked.connect(self._show_image)
        self.btn_img.setMinimumHeight(34)
        tools_layout.addWidget(self.btn_img)

        self.btn_export = QPushButton("📊 Exportar (Ctrl+S)")
        self.btn_export.clicked.connect(self._export_excel)
        self.btn_export.setMinimumHeight(34)
        tools_layout.addWidget(self.btn_export)

        self.btn_import = QPushButton("📥 Importar (Ctrl+O)")
        self.btn_import.clicked.connect(self._import_excel)
        self.btn_import.setMinimumHeight(34)
        if self.user.rol in ["Odontólogo", "Auditor"]:
            self.btn_import.setVisible(False)
        tools_layout.addWidget(self.btn_import)

        layout.addLayout(tools_layout)

        # Tabla clínica interactiva
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["ID", "Insumo / Medicamento", "Categoría", "Presentación", "Stock Actual", "Stock Mínimo", "Especificaciones"])
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        self.tree.setFont(QFont("Segoe UI", 10))
        self.tree.setSortingEnabled(True)
        self.tree.header().setStretchLastSection(True)
        self.tree.setColumnWidth(0, 55)
        self.tree.setColumnWidth(1, 240)
        self.tree.setColumnWidth(2, 130)
        self.tree.setColumnWidth(3, 110)
        self.tree.setColumnWidth(4, 110)
        self.tree.setColumnWidth(5, 110)
        self.tree.itemDoubleClicked.connect(self._on_double_click)
        self._apply_inventory_theme_style()
        layout.addWidget(self.tree)

        # Configuración de Atajos de Teclado (Shortcuts) Seguros
        QShortcut(QKeySequence("Ctrl+N"), self, context=Qt.ShortcutContext.WidgetWithChildrenShortcut).activated.connect(self.btn_add.click)
        QShortcut(QKeySequence("Ctrl+S"), self, context=Qt.ShortcutContext.WidgetWithChildrenShortcut).activated.connect(self.btn_export.click)
        QShortcut(QKeySequence("Ctrl+O"), self, context=Qt.ShortcutContext.WidgetWithChildrenShortcut).activated.connect(self.btn_import.click)

        # Atajos estrictos solo funcionales si hay selección y la tabla tiene el foco
        safe_edit = lambda: self.btn_edit.click() if self.tree.selectedItems() else None
        safe_del = lambda: self.btn_del.click() if self.tree.selectedItems() else None
        safe_img = lambda: self.btn_img.click() if self.tree.selectedItems() else None

        QShortcut(QKeySequence(Qt.Key.Key_Return), self.tree, context=Qt.ShortcutContext.WidgetShortcut).activated.connect(safe_edit)
        QShortcut(QKeySequence(Qt.Key.Key_Enter), self.tree, context=Qt.ShortcutContext.WidgetShortcut).activated.connect(safe_edit)
        QShortcut(QKeySequence(Qt.Key.Key_Delete), self.tree, context=Qt.ShortcutContext.WidgetShortcut).activated.connect(safe_del)
        QShortcut(QKeySequence(Qt.Key.Key_Space), self.tree, context=Qt.ShortcutContext.WidgetShortcut).activated.connect(safe_img)

        # Cargar datos iniciales
        self.load_categories()
        self.load_data()

    def _apply_inventory_theme_style(self):
        es_oscuro = getattr(self.main_window, "modo_actual", 0) == 1
        if getattr(self.main_window, "modo_actual", 0) == 2:
            try:
                import darkdetect
                es_oscuro = darkdetect.theme() == "Dark"
            except Exception:
                es_oscuro = False

        self.tree.setStyleSheet("")
        self.setStyleSheet("")

        if es_oscuro:
            self.tree.setStyleSheet("""
                QTreeWidget {
                    background-color: #111D2C;
                    color: #EAF5FF;
                    border: 1px solid #2E4F71;
                    border-radius: 10px;
                    padding: 3px;
                    outline: none;
                }
                QTreeWidget::item {
                    background-color: #111D2C;
                    color: #EAF5FF;
                    padding: 6px 4px;
                    border-bottom: 1px solid #213A55;
                }
                QTreeWidget::item:selected {
                    background-color: #7EC4FF;
                    color: #0D1727;
                    font-weight: bold;
                }
                QHeaderView::section {
                    background-color: #162436;
                    color: #BFE3FF;
                    padding: 8px 6px;
                    font-weight: bold;
                    border: 1px solid #2D4765;
                }
            """)
        else:
            self.tree.setStyleSheet("""
                QTreeWidget {
                    background-color: #FFFFFF;
                    color: #123A62;
                    border: 1px solid #D9E8FF;
                    border-radius: 10px;
                    padding: 3px;
                    outline: none;
                }
                QTreeWidget::item {
                    background-color: #FFFFFF;
                    color: #123A62;
                    padding: 6px 4px;
                    border-bottom: 1px solid #EAF2FF;
                }
                QTreeWidget::item:selected {
                    background-color: #DDEEFF;
                    color: #123A62;
                    font-weight: bold;
                }
                QHeaderView::section {
                    background-color: #061F41;
                    color: #FFFFFF;
                    padding: 8px 6px;
                    font-weight: bold;
                    border: 1px solid #184B7A;
                }
            """)

    def refresh_theme_style(self):
        self._apply_inventory_theme_style()

    def _on_double_click(self, item, column):
        if self.user.rol not in ["Odontólogo", "Auditor"]:
            self._edit_med()
        else:
            self._show_image()

        self.load_categories()
        self.load_data()

    def load_categories(self):
        self.cb_cat.blockSignals(True)
        self.cb_cat.clear()
        self.cb_cat.addItem("Todas las Categorías")
        cats = self.med_repo.get_categorias()
        self.cb_cat.addItems(cats)
        self.cb_cat.blockSignals(False)

    def load_data(self):
        self.tree.clear()
        meds = self.med_repo.get_all()

        search_term = self.txt_search.text().strip().lower()
        selected_cat = self.cb_cat.currentText()

        for m in meds:
            if search_term and search_term not in m.nombre.lower():
                continue
            if selected_cat != "Todas las Categorías" and m.categoria != selected_cat:
                continue

            item = QTreeWidgetItem([
                str(m.id),
                m.nombre,
                m.categoria,
                m.unidad,
                str(m.stock_actual),
                str(m.stock_minimo),
                m.descripcion
            ])

            if m.stock_actual <= m.stock_minimo:
                item.setForeground(4, Qt.GlobalColor.red)
                item.setFont(4, QFont("Segoe UI", 10, QFont.Weight.Bold))

            self.tree.addTopLevelItem(item)

        total_insumos = len(meds)
        criticos = sum(1 for m in meds if m.stock_actual <= m.stock_minimo)
        total_cats = max(0, self.cb_cat.count() - 1)

        self.lbl_kpi_total.setText(f"{total_insumos} registrados")
        self.lbl_kpi_crit.setText(f"{criticos} en alerta")
        self.lbl_kpi_cats.setText(f"{total_cats} categorías")

    def _add_med(self):
        d = MedicamentoDialog(self, "Agregar Medicamento / Insumo")
        if d.exec():
            res = d.result_data
            nuevo_med = Medicamento(
                nombre=res["nombre"],
                categoria=res["categoria"],
                unidad=res["unidad"],
                stock_actual=0,
                stock_minimo=res["stock_minimo"],
                descripcion=res["descripcion"],
                imagen=res["imagen"]
            )
            try:
                med_id = self.med_repo.create(nuevo_med)

                if res["cantidad_inicial"] > 0:
                    fecha_venc_default = (datetime.datetime.now() + datetime.timedelta(days=365)).strftime("%Y-%m-%d")
                    self.stock_service.register_entrada(
                        med_id=med_id,
                        lote_codigo="LOT-INICIAL",
                        fecha_venc=fecha_venc_default,
                        cantidad=res["cantidad_inicial"],
                        user_id=self.user.cedula,
                        motivo="Stock inicial de registro"
                    )

                self.load_categories()
                self.load_data()
                self.main_window.refresh_all_tabs()
                QMessageBox.information(self, "Guardado", f"Insumo '{res['nombre']}' registrado correctamente.")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo guardar el medicamento: {e}")

    def _edit_med(self):
        s = self.tree.selectedItems()
        if not s:
            QMessageBox.warning(self, "Advertencia", "Seleccione un insumo para editar.")
            return

        med_id = int(s[0].text(0))
        med = self.med_repo.get_by_id(med_id)
        if not med:
            return

        d = MedicamentoDialog(self, "Editar Medicamento", med)
        if d.exec():
            res = d.result_data
            med.nombre = res["nombre"]
            med.categoria = res["categoria"]
            med.unidad = res["unidad"]
            med.stock_minimo = res["stock_minimo"]
            med.descripcion = res["descripcion"]
            med.imagen = res["imagen"]

            try:
                self.med_repo.update(med)
                self.load_categories()
                self.load_data()
                self.main_window.refresh_all_tabs()
                QMessageBox.information(self, "Actualizado", f"Insumo '{res['nombre']}' actualizado correctamente.")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo actualizar el medicamento: {e}")

    def _delete_med(self):
        s = self.tree.selectedItems()
        if not s:
            QMessageBox.warning(self, "Advertencia", "Seleccione un insumo para eliminar.")
            return

        med_id = int(s[0].text(0))
        nombre = s[0].text(1)

        btn_yes = QMessageBox.StandardButton.Yes
        btn_no = QMessageBox.StandardButton.No

        if QMessageBox.question(
            self,
            "Confirmar Eliminación",
            f"¿Está seguro de eliminar '{nombre}'? Esta acción eliminará también todos sus lotes e historial de movimientos vinculados.",
            btn_yes | btn_no
        ) == btn_yes:
            try:
                self.med_repo.delete(med_id)
                self.load_categories()
                self.load_data()
                self.main_window.refresh_all_tabs()
                QMessageBox.information(self, "Eliminado", "Insumo eliminado exitosamente.")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo eliminar el registro: {e}")

    def _show_image(self):
        s = self.tree.selectedItems()
        if not s:
            return
        med_id = int(s[0].text(0))
        med = self.med_repo.get_by_id(med_id)
        if not med or not med.imagen:
            QMessageBox.information(self, "Sin Imagen", "El insumo seleccionado no tiene imagen asociada.")
            return

        ruta = med.imagen
        if not os.path.isabs(ruta):
            ruta = os.path.join(os.path.dirname(os.path.dirname(__file__)), ruta)

        if not os.path.isfile(ruta):
            QMessageBox.critical(self, "Error", f"Archivo de imagen no encontrado en la ruta:\n{ruta}")
            return

        pix = QPixmap(ruta)
        if pix.isNull():
            QMessageBox.critical(self, "Error", "La imagen seleccionada no es válida o está dañada.")
            return

        d = QDialog(self)
        d.setWindowTitle(f"Imagen: {med.nombre}")
        d.resize(500, 500)
        d.setWindowFlags(d.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        l = QVBoxLayout(d)
        sc = QScrollArea()
        lbl = QLabel()
        lbl.setPixmap(pix.scaled(480, 480, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sc.setWidget(lbl)
        sc.setWidgetResizable(True)
        l.addWidget(sc)
        d.exec()

    def _export_excel(self):
        fecha_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        default_filename = f"Inventario_Clinica_{fecha_str}.xlsx"

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar Catálogo de Inventario a Excel",
            default_filename,
            "Archivos Excel (*.xlsx)"
        )
        if not file_path:
            return

        if not file_path.lower().endswith(".xlsx"):
            file_path += ".xlsx"

        try:
            self.excel_service.export_inventory(file_path)
            QMessageBox.information(
                self,
                "Exportación Exitosa",
                f"El inventario se ha exportado correctamente en:\n\n{file_path}"
            )
        except Exception as e:
            QMessageBox.critical(
                self,
                "Error de Exportación",
                f"Ocurrió un error al generar el archivo Excel:\n{e}"
            )

    def _import_excel(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Importar Catálogo de Inventario desde Excel",
            "",
            "Archivos Excel (*.xlsx)"
        )
        if not file_path:
            return

        try:
            res = self.excel_service.import_inventory(file_path, user_id=self.user.cedula)
            self.load_categories()
            self.load_data()
            self.main_window.refresh_all_tabs()

            msg = (
                f"Resumen del proceso de importación:\n\n"
                f"• Total de filas procesadas: {res['total_rows']}\n"
                f"• Nuevos insumos agregados: {res['inserted']}\n"
                f"• Insumos existentes actualizados: {res['updated']}\n"
            )

            if res["errors"]:
                msg += (
                    f"• Filas con observaciones/omitidas: {len(res['errors'])}\n\n"
                    f"Detalle de incidencias:\n" + "\n".join(res["errors"][:6])
                )
                if len(res["errors"]) > 6:
                    msg += f"\n... y {len(res['errors']) - 6} observaciones adicionales."
                QMessageBox.warning(self, "Importación Finalizada con Observaciones", msg)
            else:
                QMessageBox.information(self, "Importación Exitosa", msg)

        except Exception as e:
            QMessageBox.critical(
                self,
                "Error de Importación",
                f"No fue posible procesar el archivo Excel:\n{e}"
            )
