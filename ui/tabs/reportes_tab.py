import os
import re
import tempfile
import webbrowser
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTreeWidget,
    QTreeWidgetItem, QMessageBox, QLabel, QComboBox, QFileDialog, QDateEdit
)
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QFont, QKeySequence, QShortcut

from services.report_service import ReportService
from db.movimientos_repo import MovimientoRepository
from db.usuarios_repo import UsuarioRepository
from services.alert_service import AlertService
from utils.config import Config


class ReportesTab(QWidget):
    def __init__(self, main_window, user_session):
        super().__init__()
        self.main_window = main_window
        self.user = user_session
        self.report_service = ReportService()

        # Conexión directa y blindada a la Base de Datos
        self.mov_repo = MovimientoRepository()
        self.user_repo = UsuarioRepository()
        self.alert_service = AlertService()

        self.active_report_headers = []
        self.active_report_rows = []
        self.active_report_title = ""

        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)

        # Fila superior de filtros
        filters_layout = QHBoxLayout()

        filters_layout.addWidget(QLabel("Tipo de Reporte:"))
        self.cb_report = QComboBox()
        self.cb_report.addItems([
            "Consumo Mensual (Salidas por Mes)",
            "Entradas por Período",
            "Medicamentos más Consumidos",
            "Lotes Vencidos / Próximos a Vencer (por Período)",
            "Usuarios del Sistema (Auditoría)"
        ])
        self.cb_report.currentTextChanged.connect(self._on_report_changed)
        self.cb_report.setMinimumHeight(32)
        filters_layout.addWidget(self.cb_report)

        # Contenedor rígido para evitar colapsos visuales en la interfaz
        self.date_container = QWidget()
        date_layout = QHBoxLayout(self.date_container)
        date_layout.setContentsMargins(0, 0, 0, 0)

        self.lbl_start = QLabel("Inicio:")
        self.txt_start = QDateEdit()
        self.txt_start.setDisplayFormat("yyyy-MM-dd")
        self.txt_start.setDate(QDate.currentDate().addDays(-30))
        self.txt_start.setCalendarPopup(True)
        self.txt_start.setMinimumHeight(32)
        self.txt_start.setMaximumWidth(140)

        self.lbl_end = QLabel("Fin:")
        self.txt_end = QDateEdit()
        self.txt_end.setDisplayFormat("yyyy-MM-dd")
        self.txt_end.setDate(QDate.currentDate())
        self.txt_end.setCalendarPopup(True)
        self.txt_end.setMinimumHeight(32)
        self.txt_end.setMaximumWidth(140)

        date_layout.addWidget(self.lbl_start)
        date_layout.addWidget(self.txt_start)
        date_layout.addWidget(self.lbl_end)
        date_layout.addWidget(self.txt_end)

        filters_layout.addWidget(self.date_container)

        self.btn_generate = QPushButton("📊 Generar (Ctrl+G)")
        self.btn_generate.clicked.connect(self.generate_report)
        self.btn_generate.setMinimumHeight(32)
        filters_layout.addWidget(self.btn_generate)

        layout.addLayout(filters_layout)

        # Tabla de visualización del reporte
        self.tree = QTreeWidget()
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        self.tree.setFont(QFont("Segoe UI", 10))
        layout.addWidget(self.tree)

        # Resumen y exportaciones
        footer_layout = QHBoxLayout()

        self.lbl_summary = QLabel("Haga clic en 'Generar' para visualizar datos.")
        self.lbl_summary.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        footer_layout.addWidget(self.lbl_summary)

        footer_layout.addStretch()

        self.btn_excel = QPushButton("Exportar a Excel (Ctrl+S)")
        self.btn_excel.clicked.connect(self._export_excel)
        self.btn_excel.setMinimumHeight(32)
        self.btn_excel.setEnabled(False)
        footer_layout.addWidget(self.btn_excel)

        self.btn_pdf = QPushButton("📄 Exportar a PDF (Ctrl+P)")
        self.btn_pdf.clicked.connect(self._export_pdf)
        self.btn_pdf.setMinimumHeight(32)
        self.btn_pdf.setEnabled(False)
        footer_layout.addWidget(self.btn_pdf)

        self.btn_csv = QPushButton("Exportar a CSV")
        self.btn_csv.clicked.connect(self._export_csv)
        self.btn_csv.setMinimumHeight(32)
        self.btn_csv.setEnabled(False)
        footer_layout.addWidget(self.btn_csv)

        self.btn_print = QPushButton("Vista de Impresión (Ctrl+I)")
        self.btn_print.clicked.connect(self._open_print_preview)
        self.btn_print.setMinimumHeight(32)
        self.btn_print.setEnabled(False)
        footer_layout.addWidget(self.btn_print)

        layout.addLayout(footer_layout)

        QShortcut(QKeySequence("Ctrl+G"), self, context=Qt.ShortcutContext.WidgetWithChildrenShortcut).activated.connect(self.btn_generate.click)
        QShortcut(QKeySequence("Return"), self, context=Qt.ShortcutContext.WidgetWithChildrenShortcut).activated.connect(self.btn_generate.click)
        QShortcut(QKeySequence("Ctrl+S"), self, context=Qt.ShortcutContext.WidgetWithChildrenShortcut).activated.connect(self.btn_excel.click)
        QShortcut(QKeySequence("Ctrl+P"), self, context=Qt.ShortcutContext.WidgetWithChildrenShortcut).activated.connect(self.btn_pdf.click)
        QShortcut(QKeySequence("Ctrl+I"), self, context=Qt.ShortcutContext.WidgetWithChildrenShortcut).activated.connect(self.btn_print.click)

        self._on_report_changed(self.cb_report.currentText())

    def _on_report_changed(self, text):
        # Ocultamos el contenedor completo de forma fluida
        if "Mensual" in text or "más Consumidos" in text or "Usuarios" in text or "Lotes Vencidos" in text:
            self.date_container.setVisible(False)
        else:
            self.date_container.setVisible(True)

    def generate_report(self):
        report_type = self.cb_report.currentText()
        self.tree.clear()

        start_str = self.txt_start.date().toString("yyyy-MM-dd")
        end_str = self.txt_end.date().toString("yyyy-MM-dd")

        if self.txt_start.isVisible():
            if self.txt_start.date() > self.txt_end.date():
                QMessageBox.critical(self, "Error de Fecha", "La fecha de inicio no puede ser posterior a la fecha de fin.")
                return

        headers = []
        rows = []
        title = ""
        summary_text = ""

        try:
            if "Consumo Mensual" in report_type:
                title = "Reporte de Consumo Mensual (Egresos)"
                headers = ["Mes", "Total Unidades Despachadas"]
                data = self.mov_repo.get_monthly_consumption()

                total_unidades = 0
                for d in data:
                    rows.append([str(d.get("mes", "")), str(d.get("total", 0))])
                    total_unidades += int(d.get("total") or 0)

                summary_text = f"Total unidades consumidas en el período histórico: {total_unidades} uds."

            elif "Entradas por Período" in report_type:
                title = f"Reporte de Entradas de Stock ({start_str} al {end_str})"
                headers = ["Fecha / Hora", "Medicamento", "Lote", "Cantidad", "Usuario", "Motivo"]
                data = self.mov_repo.get_period_entries(start_str, end_str)

                total_entradas = 0
                for m in data:
                    rows.append([str(m.fecha), str(m.nombre_medicamento), str(m.codigo_lote or "N/A"), str(m.cantidad), str(m.nombre_usuario), str(m.motivo)])
                    total_entradas += m.cantidad

                summary_text = f"Total unidades ingresadas: {total_entradas} uds. (Movimientos: {len(data)})"

            elif "Medicamentos más Consumidos" in report_type:
                title = "Top 10 Medicamentos e Insumos Más Consumidos"
                headers = ["Medicamento / Insumo", "Unidades Egresadas"]
                data = self.mov_repo.get_most_consumed(limit=10)

                for d in data:
                    rows.append([str(d.get("medicamento", "")), str(d.get("total_salidas", 0))])

                summary_text = f"Top {len(rows)} productos con mayor volumen de egresos."

            elif "Usuarios" in report_type:
                title = "Listado Oficial de Cuentas y Usuarios del Sistema"
                headers = ["Cédula", "Nombre de Usuario", "Correo Electrónico", "Teléfono", "Rol de Acceso"]
                data = self.user_repo.get_all()
                for u in data:
                    # El acceso correcto a los atributos del objeto Usuario evita el crash
                    rows.append([str(u.cedula), str(u.username), str(u.email or "N/A"), str(u.telefono), str(u.rol)])
                summary_text = f"Total de cuentas registradas auditadas: {len(rows)} usuarios."

            else:  # Lotes Vencidos / Próximos a Vencer
                title = f"Reporte de Lotes Vencidos o Próximos a Vencer"
                headers = ["Medicamento", "Código de Lote", "Fecha Vencimiento", "Días Margen", "Cantidad en Lote", "Estado"]
                data = self.alert_service.get_expiration_alerts(Config.DIAS_VENCIMIENTO_ALERTA)

                total_alertados = 0
                for d in data:
                    dias = d.get("dias_restantes", 0)
                    estado = d.get("nivel", "Advertencia")
                    if dias < 0:
                        margen = f"Vencido hace {abs(dias)} días"
                    else:
                        margen = f"Vence en {dias} días"

                    rows.append([
                        str(d.get("nombre", "N/A")),
                        str(d.get("lote", "N/A")),
                        str(d.get("fecha", "N/A")),
                        margen,
                        f"{d.get('cantidad', 0)} uds",
                        estado
                    ])
                    total_alertados += 1

                summary_text = f"Total de lotes alertados: {total_alertados} lotes."

            self.active_report_headers = headers
            self.active_report_rows = rows
            self.active_report_title = title

            self.tree.clear()
            self.tree.setHeaderLabels(headers)

            for col_idx in range(len(headers)):
                self.tree.setColumnWidth(col_idx, 150)

            for row in rows:
                item = QTreeWidgetItem([str(val) for val in row])
                self.tree.addTopLevelItem(item)

            self.lbl_summary.setText(summary_text)

            has_data = len(rows) > 0
            self.btn_excel.setEnabled(has_data)
            self.btn_pdf.setEnabled(has_data)
            self.btn_csv.setEnabled(has_data)
            self.btn_print.setEnabled(has_data)

            if not has_data:
                QMessageBox.information(self, "Reporte Vacío", "No se encontraron registros para los filtros seleccionados.")

        except Exception as e:
            QMessageBox.critical(self, "Error al Generar Reporte", f"No se pudo compilar el reporte:\n{e}")

    def _export_excel(self):
        if not self.active_report_rows:
            return

        fecha_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        nombre_defecto = f"Reporte_{fecha_str}.xlsx"

        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar Reporte a Excel", nombre_defecto, "Archivo Excel (*.xlsx)"
        )
        if not path:
            return

        if not path.lower().endswith(".xlsx"):
            path += ".xlsx"

        success = self.report_service.export_to_excel(
            file_path=path,
            title=self.active_report_title,
            headers=self.active_report_headers,
            rows=self.active_report_rows
        )
        if success:
            QMessageBox.information(self, "Reporte Exportado", f"El archivo Excel se generó correctamente en:\n\n{path}")
        else:
            QMessageBox.critical(self, "Error", "No se pudo crear el archivo Excel.")

    def _export_pdf(self):
        if not self.active_report_rows:
            return

        fecha_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        nombre_defecto = f"Reporte_{fecha_str}.pdf"

        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar Reporte a PDF", nombre_defecto, "Archivo PDF (*.pdf)"
        )
        if not path:
            return

        if not path.lower().endswith(".pdf"):
            path += ".pdf"

        success = self.report_service.export_to_pdf(
            file_path=path,
            title=self.active_report_title,
            headers=self.active_report_headers,
            rows=self.active_report_rows
        )
        if success:
            QMessageBox.information(self, "PDF Generado", f"El archivo PDF se creó correctamente en:\n\n{path}")
        else:
            QMessageBox.critical(self, "Error", "No se pudo generar el documento PDF.")

    def _export_csv(self):
        if not self.active_report_rows:
            return

        fecha_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        nombre_defecto = f"Reporte_{fecha_str}.csv"

        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar Reporte a CSV", nombre_defecto, "Valores separados por comas (*.csv)"
        )
        if not path:
            return

        if not path.lower().endswith(".csv"):
            path += ".csv"

        success = self.report_service.export_to_csv(
            file_path=path,
            headers=self.active_report_headers,
            rows=self.active_report_rows
        )
        if success:
            QMessageBox.information(self, "Reporte Exportado", f"El archivo CSV se generó correctamente en:\n\n{path}")
        else:
            QMessageBox.critical(self, "Error", "No se pudo crear el archivo CSV.")

    def _open_print_preview(self):
        if not self.active_report_rows:
            return

        try:
            # Intento de usar el servicio oficial
            html_content = self.report_service.generate_html_printout(
                title=self.active_report_title,
                headers=self.active_report_headers,
                rows=self.active_report_rows
            )
        except AttributeError:
            # FALLBACK DE EMERGENCIA: Si ReportService falla, generamos el HTML nativamente
            html_content = f"<html><head><meta charset='utf-8'><title>{self.active_report_title}</title>"
            html_content += "<style>body{font-family: Arial, sans-serif;} table { width: 100%; border-collapse: collapse; margin-top: 20px;} "
            html_content += "th, td { border: 1px solid #000; padding: 10px; text-align: left;} th { background-color: #f2f2f2; }</style></head><body>"
            html_content += f"<h2>CLÍNICA ODONTOLÓGICA</h2>"
            html_content += f"<h3>{self.active_report_title}</h3><table><tr>"
            for h in self.active_report_headers:
                html_content += f"<th>{h}</th>"
            html_content += "</tr>"
            for row in self.active_report_rows:
                html_content += "<tr>"
                for val in row:
                    html_content += f"<td>{val}</td>"
                html_content += "</tr>"
            html_content += "</table><br><p><i>Reporte generado por el Sistema de Inventario.</i></p></body></html>"

        try:
            with tempfile.NamedTemporaryFile(suffix=".html", delete=False, mode="w", encoding="utf-8") as f:
                f.write(html_content)
                temp_path = f.name

            webbrowser.open(f"file:///{temp_path}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo lanzar la vista de impresión: {e}")
