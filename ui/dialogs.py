"""Formularios modales (QDialog) para todas las operaciones CRUD del sistema.

Módulos incluidos:
  · MedicamentoDialog  — Crear / editar insumos odontológicos
  · LoteDialog         — Registrar / editar lotes con fecha de vencimiento
  · MovimientoDialog   — Registrar Entradas, Salidas (FEFO) y Ajustes físicos
  · TutorialDialog     — Guía interactiva por pestañas para el usuario final
"""

import os
from typing import Optional

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox,
    QPushButton, QMessageBox, QFileDialog, QDateEdit, QTabWidget, QTextBrowser,
    QFrame, QScrollArea, QWidget, QLayout
)
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QIntValidator, QFont
from utils.validators import (
    validate_required, validate_positive_int, validate_future_date
)
from db.medicamentos_repo import MedicamentoRepository
from db.lotes_repo import LoteRepository
from models.entities import Medicamento, Lote

# Colores corporativos oficiales
_C_OCEAN   = "#061F41"
_C_AQUA    = "#D9F0FF"
_C_AIRY    = "#89B9E6"
_C_ACCENT  = "#31465A"


class BaseDialog(QDialog):
    """Clase base para todos los diálogos CRUD del sistema."""
    def __init__(self, parent, title: str, w: int = 440, h: int = 360):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(w, h)
        self.setModal(True)
        # Quitar el botón "?" de ayuda en Windows (Qt6 seguro)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)
        self.result_data = None

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(22, 18, 22, 18)
        self.main_layout.setSpacing(8)

        # Formulario
        self.form_layout = QVBoxLayout()
        self.main_layout.addLayout(self.form_layout)

        # Separador visual
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color: {_C_AIRY};")
        self.main_layout.addWidget(sep)

        # Botones estándar
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.btn_save = QPushButton("Guardar")
        self.btn_save.setMinimumHeight(36)
        self.btn_cancel = QPushButton("✖  Cancelar")
        self.btn_cancel.setMinimumHeight(36)
        btn_row.addWidget(self.btn_save)
        btn_row.addWidget(self.btn_cancel)
        self.main_layout.addLayout(btn_row)

        self.btn_save.clicked.connect(self._on_save)
        self.btn_cancel.clicked.connect(self.reject)

    def _on_save(self):
        pass

    def _add_row(self, label_text: str, widget_or_layout):
        row = QHBoxLayout()
        lbl = QLabel(label_text)
        lbl.setMinimumWidth(150)
        lbl.setWordWrap(True)
        row.addWidget(lbl)
        if isinstance(widget_or_layout, QLayout):
            row.addLayout(widget_or_layout)
        else:
            row.addWidget(widget_or_layout)
        self.form_layout.addLayout(row)


# ---------------------------------------------------------------------------
# DIÁLOGO DE MEDICAMENTOS / INSUMOS
# ---------------------------------------------------------------------------
class MedicamentoDialog(BaseDialog):
    def __init__(self, parent, title: str, med: Optional[Medicamento] = None):
        super().__init__(parent, title, 470, 460)
        self.med = med
        self._build_form()

    def _build_form(self):
        self.txt_nombre = QLineEdit()
        self.txt_nombre.setPlaceholderText("Ej: Guantes de Nitrilo Talla M")

        self.cb_categoria = QComboBox()
        self.cb_categoria.setEditable(True)
        self.cb_categoria.setInsertPolicy(QComboBox.InsertPolicy.InsertAtTop)

        self.cb_unidad = QComboBox()
        self.cb_unidad.addItems(["Unidades", "Cajas", "Mililitros", "Gramos", "Frascos", "Papeletas", "Pares"])

        self.txt_stock_min = QLineEdit()
        self.txt_stock_min.setValidator(QIntValidator(0, 9999))
        self.txt_stock_min.setPlaceholderText("Ej: 10")

        self.txt_desc = QLineEdit()
        self.txt_desc.setPlaceholderText("Notas o especificaciones del insumo (opcional)")

        # Selector de imagen
        img_row = QHBoxLayout()
        self.txt_imagen = QLineEdit()
        self.txt_imagen.setPlaceholderText("Ruta de imagen (opcional)")
        btn_img = QPushButton("📷  Seleccionar...")
        btn_img.setMaximumWidth(140)
        btn_img.clicked.connect(self._select_image)
        img_row.addWidget(self.txt_imagen)
        img_row.addWidget(btn_img)

        med_repo = MedicamentoRepository()
        cats = med_repo.get_categorias() or ["Materiales", "Instrumentos", "Medicamentos", "Consumibles", "Anestésicos"]
        self.cb_categoria.addItems(cats)

        self._add_row("Nombre del Insumo *:", self.txt_nombre)
        self._add_row("Categoría *:", self.cb_categoria)
        self._add_row("Unidad de Medida *:", self.cb_unidad)
        self._add_row("Stock Mínimo de Alerta *:", self.txt_stock_min)
        self._add_row("Descripción:", self.txt_desc)
        self._add_row("Imagen del Producto:", img_row)

        if not self.med:
            self.txt_cant_inicial = QLineEdit()
            self.txt_cant_inicial.setValidator(QIntValidator(0, 99999))
            self.txt_cant_inicial.setPlaceholderText("0 si no hay stock disponible aún")
            self._add_row("Cantidad Inicial:", self.txt_cant_inicial)
            self.txt_stock_min.setText("5")
        else:
            self.txt_nombre.setText(self.med.nombre)
            idx = self.cb_categoria.findText(self.med.categoria, Qt.MatchFlag.MatchFixedString)
            if idx >= 0:
                self.cb_categoria.setCurrentIndex(idx)
            else:
                self.cb_categoria.setCurrentText(self.med.categoria)
            self.cb_unidad.setCurrentText(self.med.unidad)
            self.txt_stock_min.setText(str(self.med.stock_minimo))
            self.txt_desc.setText(self.med.descripcion)
            self.txt_imagen.setText(self.med.imagen)

    def _select_image(self):
        from pathlib import Path
        # Resolución de ruta absoluta multiplataforma garantizada para POSIX y Windows NT
        base_dir = str(Path(__file__).resolve().parents[2])
        ruta, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar Imagen del Producto", base_dir,
            "Imágenes (*.png *.jpg *.jpeg *.bmp *.gif)"
        )
        if ruta:
            # Sanea el formato de barras (/ o \) según el kernel activo de forma transparente
            self.txt_imagen.setText(str(Path(ruta).resolve()))

        if ruta:
            self.txt_imagen.setText(os.path.abspath(ruta))

    def _on_save(self):
        try:
            nombre    = validate_required(self.txt_nombre.text(), "Nombre del Insumo")
            categoria = validate_required(self.cb_categoria.currentText(), "Categoría")
            unidad    = validate_required(self.cb_unidad.currentText(), "Unidad de Medida")
            stock_min = validate_positive_int(self.txt_stock_min.text() or "5", "Stock Mínimo")
            desc  = self.txt_desc.text().strip()
            img   = self.txt_imagen.text().strip()

            cant_inicial = 0
            if not self.med:
                cant_inicial = validate_positive_int(
                    self.txt_cant_inicial.text() or "0", "Cantidad Inicial"
                )

            self.result_data = {
                "nombre": nombre,
                "categoria": categoria,
                "unidad": unidad,
                "stock_minimo": stock_min,
                "descripcion": desc,
                "imagen": img,
                "cantidad_inicial": cant_inicial,
            }
            self.accept()
        except ValueError as e:
            QMessageBox.critical(self, "Error de Validación", str(e))


# ---------------------------------------------------------------------------
# DIÁLOGO DE LOTES
# ---------------------------------------------------------------------------
class LoteDialog(BaseDialog):
    def __init__(self, parent, title: str, lote_obj: Optional[Lote] = None, med_id_fixed: Optional[int] = None):
        super().__init__(parent, title, 440, 320)
        self.lote_obj     = lote_obj
        self.med_id_fixed = med_id_fixed
        self.med_repo     = MedicamentoRepository()
        self._build_form()

    def _build_form(self):
        self.cb_med = QComboBox()

        self.txt_lote = QLineEdit()
        self.txt_lote.setPlaceholderText("Ej: LOT-2026-X")

        self.date_venc = QDateEdit()
        self.date_venc.setDisplayFormat("yyyy-MM-dd")
        self.date_venc.setCalendarPopup(True)
        self.date_venc.setDate(QDate.currentDate().addDays(180))

        self.txt_cant = QLineEdit()
        self.txt_cant.setValidator(QIntValidator(0, 99999))
        self.txt_cant.setPlaceholderText("Ej: 100")

        for m in self.med_repo.get_all():
            self.cb_med.addItem(f"{m.nombre}", m.id)

        if self.med_id_fixed is not None:
            idx = self.cb_med.findData(self.med_id_fixed)
            if idx >= 0:
                self.cb_med.setCurrentIndex(idx)
            self.cb_med.setEnabled(False)

        self._add_row("Medicamento / Insumo *:", self.cb_med)
        self._add_row("Código de Lote *:", self.txt_lote)
        self._add_row("Fecha de Vencimiento *:", self.date_venc)
        self._add_row("Cantidad en Lote *:", self.txt_cant)

        if self.lote_obj:
            idx = self.cb_med.findData(self.lote_obj.id_medicamento)
            if idx >= 0:
                self.cb_med.setCurrentIndex(idx)
            self.cb_med.setEnabled(False)
            self.txt_lote.setText(self.lote_obj.lote)
            try:
                self.date_venc.setDate(
                    QDate.fromString(self.lote_obj.fecha_vencimiento, "yyyy-MM-dd")
                )
            except Exception:
                pass
            self.txt_cant.setText(str(self.lote_obj.cantidad))

    def _on_save(self):
        try:
            med_id = self.cb_med.currentData()
            if not med_id:
                raise ValueError("Debe seleccionar un medicamento/insumo.")
            lote_code = validate_required(self.txt_lote.text(), "Código de Lote")
            fecha_v   = validate_future_date(
                self.date_venc.date().toString("yyyy-MM-dd"), "Fecha de Vencimiento"
            )
            cant = validate_positive_int(self.txt_cant.text() or "0", "Cantidad")
            self.result_data = {
                "id_medicamento": med_id,
                "lote": lote_code,
                "fecha_vencimiento": fecha_v,
                "cantidad": cant,
            }
            self.accept()
        except ValueError as e:
            QMessageBox.critical(self, "Error de Validación", str(e))


# ---------------------------------------------------------------------------
# DIÁLOGO DE MOVIMIENTOS
# ---------------------------------------------------------------------------
class MovimientoDialog(BaseDialog):
    def __init__(self, parent, title: str, tipo_inicial: str = "Entrada", med_id_fixed: Optional[int] = None):
        super().__init__(parent, title, 500, 480)
        self.tipo_inicial = tipo_inicial
        self.med_id_fixed = med_id_fixed
        self.med_repo  = MedicamentoRepository()
        self.lote_repo = LoteRepository()
        self._build_form()

    def _build_form(self):
        # 1. Crear TODOS los widgets de la interfaz primero para que existan en memoria
        self.cb_tipo = QComboBox()
        self.cb_tipo.addItems(["Entrada", "Salida", "Ajuste"])
        self.cb_tipo.setCurrentText(self.tipo_inicial)

        self.cb_med = QComboBox()
        self.cb_med.blockSignals(True)  # Bloqueo preventivo de señales durante la carga inicial
        for m in self.med_repo.get_all():
            self.cb_med.addItem(f"{m.nombre}  (Stock: {m.stock_actual})", m.id)
        if self.med_id_fixed:
            idx = self.cb_med.findData(self.med_id_fixed)
            if idx >= 0:
                self.cb_med.setCurrentIndex(idx)
            self.cb_med.setEnabled(False)

        # Widgets de lotes creados ANTES de cualquier evento
        self.lbl_lote = QLabel("Código de Lote *:")
        self.lbl_lote.setMinimumWidth(150)
        self.txt_lote_nuevo = QLineEdit()
        self.txt_lote_nuevo.setPlaceholderText("Ej: LOT-2026-A")
        self.cb_lote = QComboBox()

        lote_row = QHBoxLayout()
        lote_row.addWidget(self.txt_lote_nuevo)
        lote_row.addWidget(self.cb_lote)

        row_widget = QHBoxLayout()
        row_widget.addWidget(self.lbl_lote)
        row_widget.addLayout(lote_row)
        self.form_layout.addLayout(row_widget)

        self.lbl_venc = QLabel("Vencimiento *:")
        self.lbl_venc.setMinimumWidth(150)
        self.date_venc = QDateEdit()
        self.date_venc.setDisplayFormat("yyyy-MM-dd")
        self.date_venc.setCalendarPopup(True)
        self.date_venc.setDate(QDate.currentDate().addDays(180))

        venc_row = QHBoxLayout()
        venc_row.addWidget(self.lbl_venc)
        venc_row.addWidget(self.date_venc)
        self.form_layout.addLayout(venc_row)

        self.lbl_cant = QLabel("Cantidad *:")
        self.lbl_cant.setMinimumWidth(150)
        self.txt_cant = QLineEdit()
        self.txt_cant.setValidator(QIntValidator(1, 999999))
        self.txt_cant.setPlaceholderText("Ej: 50")

        cant_row = QHBoxLayout()
        cant_row.addWidget(self.lbl_cant)
        cant_row.addWidget(self.txt_cant)
        self.form_layout.addLayout(cant_row)

        motivo_layout = QVBoxLayout()
        self.cb_motivos_preset = QComboBox()
        self.cb_motivos_preset.addItems([
            "Seleccionar motivos...",
            "Atención en Consulta Odontológica",
            "Procedimiento de Endodoncia / Operatoria",
            "Cirugía Bucal / Extracción",
            "Limpieza y Esterilización Instrumental",
            "Reposición de Inventario por Compra",
            "Recepción de Donación / Entrega",
            "Vencimiento / Deterioro",
            ""
        ])
        self.cb_motivos_preset.currentTextChanged.connect(self._apply_preset_motivo)

        self.txt_motivo = QLineEdit()
        self.txt_motivo.setPlaceholderText("O escriba una observación personalizada...")
        self.txt_motivo.setClearButtonEnabled(True)

        motivo_layout.addWidget(self.cb_motivos_preset)
        motivo_layout.addWidget(self.txt_motivo)
        self._add_row("Motivo / Destino *:", motivo_layout)

        # 2. Agregar los selectores principales al formulario
        self._add_row("Tipo de Movimiento *:", self.cb_tipo)
        self._add_row("Medicamento / Insumo *:", self.cb_med)

        # 3. Conectar señales y habilitar eventos AHORA QUE TODO EXISTE
        self.cb_med.blockSignals(False)
        self.cb_tipo.currentTextChanged.connect(self._on_tipo_changed)
        self.cb_med.currentIndexChanged.connect(self._on_med_changed)

        # 4. Establecer estado visual inicial
        self._on_tipo_changed(self.cb_tipo.currentText())

    def _apply_preset_motivo(self, text: str):
        if text and not text.startswith("Seleccionar"):
            self.txt_motivo.setText(text)

    def _on_med_changed(self, _idx):
        tipo = self.cb_tipo.currentText()
        if tipo == "Entrada":
            return
        med_id = self.cb_med.currentData()
        if not med_id:
            return
        self.cb_lote.clear()
        if tipo == "Salida":
            self.cb_lote.addItem("🔄 Automático (recomendado)", 0)
            for lt in self.lote_repo.get_by_medicamento(med_id):
                if lt.cantidad > 0:
                    self.cb_lote.addItem(
                        f"{lt.lote}  (Stock: {lt.cantidad} — Vence: {lt.fecha_vencimiento})", lt.id
                    )
        else:  # Ajuste
            self.cb_lote.addItem("Ajustar global (todos los lotes)", 0)
            for lt in self.lote_repo.get_by_medicamento(med_id):
                self.cb_lote.addItem(
                    f"Lote: {lt.lote}  (Stock: {lt.cantidad})", lt.id
                )

    def _on_tipo_changed(self, tipo: str):
        if tipo == "Entrada":
            self.lbl_lote.setText("Código de Lote Nuevo *:")
            self.txt_lote_nuevo.setVisible(True)
            self.cb_lote.setVisible(False)
            self.lbl_venc.setVisible(True)
            self.date_venc.setVisible(True)
            self.lbl_cant.setText("Cantidad a Ingresar *:")
            self.txt_cant.setPlaceholderText("Unidades recibidas")
        elif tipo == "Salida":
            self.lbl_lote.setText("Lote de Despacho:")
            self.txt_lote_nuevo.setVisible(False)
            self.cb_lote.setVisible(True)
            self.lbl_venc.setVisible(False)
            self.date_venc.setVisible(False)
            self.lbl_cant.setText("Cantidad a Despachar *:")
            self.txt_cant.setPlaceholderText("Unidades a salir")
            self._on_med_changed(0)
        else:  # Ajuste
            self.lbl_lote.setText("Lote a Ajustar:")
            self.txt_lote_nuevo.setVisible(False)
            self.cb_lote.setVisible(True)
            self.lbl_venc.setVisible(False)
            self.date_venc.setVisible(False)
            self.lbl_cant.setText("Nueva Cantidad Física *:")
            self.txt_cant.setPlaceholderText("Cantidad real contada en bodega")
            self._on_med_changed(0)

    def _on_save(self):
        try:
            tipo   = self.cb_tipo.currentText()
            med_id = self.cb_med.currentData()
            if not med_id:
                raise ValueError("Debe seleccionar un medicamento/insumo.")

            motivo = self.txt_motivo.text().strip() or f"Movimiento de {tipo.lower()}"
            result = {"tipo": tipo, "id_medicamento": med_id, "motivo": motivo}

            if tipo == "Entrada":
                lote_code = validate_required(self.txt_lote_nuevo.text(), "Código de Lote")
                fecha_v   = validate_future_date(
                    self.date_venc.date().toString("yyyy-MM-dd"), "Fecha de Vencimiento"
                )
                cant = validate_positive_int(self.txt_cant.text(), "Cantidad de Entrada")
                if cant <= 0:
                    raise ValueError("La cantidad de entrada debe ser mayor a cero.")
                result.update({"lote": lote_code, "fecha_vencimiento": fecha_v, "cantidad": cant})

            elif tipo == "Salida":
                cant = validate_positive_int(self.txt_cant.text(), "Cantidad de Salida")
                if cant <= 0:
                    raise ValueError("La cantidad de salida debe ser mayor a cero.")
                lote_id = self.cb_lote.currentData() or 0
                result.update({"cantidad": cant, "id_lote": lote_id if lote_id > 0 else None})

            else:  # Ajuste
                cant_fisica = validate_positive_int(self.txt_cant.text(), "Nueva Cantidad Física")
                lote_id     = self.cb_lote.currentData() or 0
                result.update({"cantidad": cant_fisica, "id_lote": lote_id if lote_id > 0 else None})

            self.result_data = result
            self.accept()
        except ValueError as e:
            QMessageBox.critical(self, "Error de Validación", str(e))


class TutorialDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Guía de Uso")
        self.resize(800, 600)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        header = QFrame()
        header.setStyleSheet(f"""
            QFrame {{
                background-color: {_C_OCEAN};
                border-radius: 10px;
                padding: 10px;
            }}
            QLabel {{ color: {_C_AQUA}; background: transparent; }}
        """)
        h_lay = QVBoxLayout(header)
        t = QLabel("Manual de Usuario — Sistema de Inventario Odontológico")
        t.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        h_lay.addWidget(t)
        s = QLabel("Aprenda a usar cada módulo del sistema clínico paso a paso.")
        s.setFont(QFont("Segoe UI", 9))
        s.setStyleSheet(f"color: {_C_AIRY};")
        h_lay.addWidget(s)
        layout.addWidget(header)

        tabs = QTabWidget()
        tabs.addTab(self._tab_inventario(),  "Inventario")
        tabs.addTab(self._tab_lotes(),       "Lotes")
        tabs.addTab(self._tab_movimientos(), "Movimientos")
        tabs.addTab(self._tab_alertas(),     "Alertas")
        tabs.addTab(self._tab_reportes(),    "Reportes")
        tabs.addTab(self._tab_seguridad(),   "Seguridad y Roles")

        layout.addWidget(tabs)

        btn_ok = QPushButton("✔  Entendido, Cerrar Tutorial")
        btn_ok.setMinimumHeight(38)
        btn_ok.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_ok.clicked.connect(self.accept)
        layout.addWidget(btn_ok)

    def _make_browser(self, html: str) -> QTextBrowser:
        b = QTextBrowser()
        b.setHtml(html)
        b.setOpenExternalLinks(True)
        return b

    def _tab_inventario(self) -> QWidget:
        html = f"""
        <h3 style='color:{_C_OCEAN};'>Módulo de Inventario</h3>
        <p>El <b>Inventario</b> es el catálogo maestro de todos los insumos y materiales odontológicos.</p>
        <h4 style='color:{_C_ACCENT};'>Búsqueda y Edición</h4>
        <ul>
            <li>Barra de búsqueda con filtrado en tiempo real y borrado con un clic.</li>
            <li>Doble clic sobre cualquier fila para editar el insumo directamente.</li>
        </ul>
        """
        return self._make_browser(html)

    def _tab_lotes(self) -> QWidget:
        html = f"""
        <h3 style='color:{_C_OCEAN};'>Módulo de Lotes y Algoritmo FEFO</h3>
        <p><b>FEFO = First Expired, First Out</b> (Primero en Vencer, Primero en Salir).</p>
        <p>Garantiza que el sistema despache siempre los insumos con vencimiento más próximo.</p>
        """
        return self._make_browser(html)

    def _tab_movimientos(self) -> QWidget:
        html = f"""
        <h3 style='color:{_C_OCEAN};'>Registro de Movimientos (Kardex)</h3>
        <p>Control de Entradas (+), Salidas (-) y Ajustes físicos (±) con registro permanente de usuario y fecha.</p>
        """
        return self._make_browser(html)

    def _tab_alertas(self) -> QWidget:
        html = f"""
        <h3 style='color:{_C_OCEAN};'>Semáforo de Alertas Clínicas</h3>
        <p>🔴 <b>Rojo:</b> Insumos vencidos o que vencen hoy (prohibidos en consulta).</p>
        <p>🟡 <b>Amarillo:</b> Insumos en stock crítico o próximos a caducar.</p>
        """
        return self._make_browser(html)

    def _tab_reportes(self) -> QWidget:
        html = f"""
        <h3 style='color:{_C_OCEAN};'>Reportes y Exportaciones</h3>
        <p>Generación de reportes ejecutivos en <b>Excel (.xlsx)</b>, <b>PDF oficial</b> y CSV.</p>
        """
        return self._make_browser(html)

    def _tab_seguridad(self) -> QWidget:
        html = f"""
        <h3 style='color:{_C_OCEAN};'>Seguridad y Roles (RBAC)</h3>
        <p><b>Programador:</b> Control total y restauración del sistema.</p>
        <p><b>Auditor:</b> Supervisión y fiscalización (Solo Lectura).</p>
        <p><b>Secretaria:</b> Abastecimiento y almacén.</p>
        <p><b>Odontólogo:</b> Despacho en consulta clínica.</p>
        """
        return self._make_browser(html)
#
