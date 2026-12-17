import csv
from datetime import datetime
from typing import List, Any
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from PySide6.QtGui import QTextDocument, QPdfWriter, QPageSize
from PySide6.QtCore import QMarginsF

from db.movimientos_repo import MovimientoRepository
from db.lotes_repo import LoteRepository
from db.medicamentos_repo import MedicamentoRepository
from db.usuarios_repo import UsuarioRepository
from services.alert_service import AlertService


class ReportService:
    def __init__(self):
        self.mov_repo = MovimientoRepository()
        self.lote_repo = LoteRepository()
        self.med_repo = MedicamentoRepository()
        self.user_repo = UsuarioRepository()
        self.alert_service = AlertService()

    def get_users_data(self) -> List[dict]:
        usuarios = self.user_repo.get_all()
        data = []
        for u in usuarios:
            if u.rol == "Programador" or u.username == "admin":
                continue
            data.append({
                "cedula": u.cedula,
                "username": u.username,
                "email": u.email if u.email else "No registrado",
                "telefono": u.telefono,
                "rol": u.rol
            })
        return data

    def get_monthly_consumption_data(self) -> List[dict]:
        return self.mov_repo.get_monthly_consumption()

    def get_period_entries_data(self, start_date: str, end_date: str) -> List[Any]:
        return self.mov_repo.get_period_entries(start_date, end_date)

    def get_most_consumed_data(self, limit: int = 10) -> List[dict]:
        return self.mov_repo.get_most_consumed(limit)

    def get_expiring_lots_data(self, dias_umbral: int = 30) -> List[dict]:
        return self.alert_service.get_expiration_alerts(dias_umbral)

    def export_to_csv(self, file_path: str, headers: List[str], rows: List[List[Any]]) -> bool:
        try:
            # utf-8-sig añade la marca BOM para que Microsoft Excel en Windows abra tildes y eñes correctamente
            with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(headers)
                writer.writerows(rows)
            return True
        except Exception as e:
            print(f"Error exportando a CSV: {e}")
            return False

    def export_to_excel(self, file_path: str, title: str, headers: List[str], rows: List[List[Any]]) -> bool:
        try:
            wb = Workbook()
            ws = wb.active
            if ws is None:
                return False

            ws.title = "Reporte Oficial"
            ws.sheet_view.showGridLines = True

            total_cols = max(len(headers), 1)
            end_col_letter = get_column_letter(total_cols)

            fill_banner = PatternFill(start_color="061F41", end_color="061F41", fill_type="solid")
            fill_header = PatternFill(start_color="184B7A", end_color="184B7A", fill_type="solid")
            fill_alt    = PatternFill(start_color="F5F9FF", end_color="F5F9FF", fill_type="solid")

            font_title  = Font(name="Segoe UI", size=14, bold=True, color="FFFFFF")
            font_sub    = Font(name="Segoe UI", size=9, italic=True, color="64748B")
            font_header = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
            font_data   = Font(name="Segoe UI", size=10, color="0F172A")

            thin_border = Border(
                left=Side(style='thin', color='CBD5E1'),
                right=Side(style='thin', color='CBD5E1'),
                top=Side(style='thin', color='CBD5E1'),
                bottom=Side(style='thin', color='CBD5E1')
            )

            ws.merge_cells(f"A1:{end_col_letter}1")
            ws["A1"] = f"CLÍNICA ODONTOLÓGICA IPSFANB — {title.upper()}"
            ws["A1"].font = font_title
            ws["A1"].fill = fill_banner
            ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
            ws.row_dimensions[1].height = 36

            ws.merge_cells(f"A2:{end_col_letter}2")
            ws["A2"] = f"Generado el: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')} | Total de registros: {len(rows)}"
            ws["A2"].font = font_sub
            ws["A2"].alignment = Alignment(horizontal="right", vertical="center")
            ws.row_dimensions[2].height = 18

            for col_idx, header in enumerate(headers, 1):
                cell = ws.cell(row=4, column=col_idx, value=str(header))
                cell.font = font_header
                cell.fill = fill_header
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.border = thin_border
            ws.row_dimensions[4].height = 26

            for row_idx, row_data in enumerate(rows, 5):
                for col_idx, val in enumerate(row_data, 1):
                    cell = ws.cell(row=row_idx, column=col_idx, value=val)
                    cell.font = font_data
                    cell.border = thin_border
                    if row_idx % 2 == 0:
                        cell.fill = fill_alt
                    if isinstance(val, (int, float)):
                        cell.alignment = Alignment(horizontal="right", vertical="center")
                    else:
                        cell.alignment = Alignment(horizontal="left", vertical="center")
                ws.row_dimensions[row_idx].height = 20

            # Ajuste automático del ancho ignorando filas 1 y 2 para no ensanchar la Columna A
            for col_idx, col in enumerate(ws.columns, 1):
                max_len = max((len(str(c.value or "")) for c in col if c.row is not None and c.row > 2), default=10)
                col_letter = get_column_letter(col_idx)
                ws.column_dimensions[col_letter].width = max(max_len + 4, 14)


            wb.save(file_path)
            return True
        except Exception as e:
            print(f"Error exportando a Excel: {e}")
            return False

    def export_to_pdf(self, file_path: str, title: str, headers: List[str], rows: List[List[Any]]) -> bool:
        try:
            html = self.generate_html_printout(title, headers, rows)
            doc = QTextDocument()
            doc.setHtml(html)

            writer = QPdfWriter(file_path)
            # Sintaxis estricta Qt6 para tamaño de página estándar de reportes clínicos
            writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
            writer.setPageMargins(QMarginsF(15, 15, 15, 15))
            
            # Compatibilidad total entre PySide6 y Qt6 (admite 'print' y 'print_')
            print_method = getattr(doc, "print", getattr(doc, "print_", None))
            if callable(print_method):
                print_method(writer)
            else:
                return False
            return True
        except Exception as e:
            print(f"Error generando PDF: {e}")
            return False


    def generate_html_printout(self, title: str, headers: List[str], rows: List[List[Any]]) -> str:
        # Declaración atómica de fuente celda por celda para los encabezados de la tabla
        html_headers = "".join(
            f"<th style='font-family: Arial, sans-serif; background-color:#184B7A; color:#FFFFFF; padding:8px 10px; border:1px solid #CBD5E1;'>{h}</th>" 
            for h in headers
        )
        
        html_rows = ""
        for i, row in enumerate(rows):
            bg = "#F5F9FF" if i % 2 == 1 else "#FFFFFF"
            # Declaración atómica de fuente celda por celda para los datos en Linux/Windows
            tds = "".join(
                f"<td style='font-family: Arial, sans-serif; padding:6px 10px; border:1px solid #CBD5E1;'>{str(v)}</td>" 
                for v in row
            )
            html_rows += f"<tr style='background-color:{bg};'>{tds}</tr>"

        # Plantilla final con estilos atómicos en la etiqueta <style> e inline para blindar el PDF de Qt6
        return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset='utf-8'>
    <title>{title}</title>
    <style>
        * {{ font-family: Arial, sans-serif !important; }}
        table, th, td {{ font-family: Arial, sans-serif !important; }}
    </style>
</head>
<body style='font-family: Arial, sans-serif; color:#061F41; margin:20px;'>
    <div style='text-align:center; border-bottom:3px solid #184B7A; padding-bottom:10px; margin-bottom:20px;'>
        <h2 style='font-family: Arial, sans-serif; color:#061F41; margin:0;'>CLÍNICA ODONTOLÓGICA IPSFANB TÁCHIRA</h2>
        <h3 style='font-family: Arial, sans-serif; color:#184B7A; margin:5px 0 0 0;'>{title.upper()}</h3>
        <p style='font-family: Arial, sans-serif; color:#64748B; font-size:12px; margin:4px 0;'>Fecha de Emisión: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')} | Total de Registros: {len(rows)}</p>
    </div>
    <table style='width:100%; border-collapse:collapse; font-size:12px; margin-top:10px;'>
        <thead><tr>{html_headers}</tr></thead>
        <tbody>{html_rows}</tbody>
    </table>
    <div style='font-family: Arial, sans-serif; margin-top:30px; text-align:center; font-size:10px; color:#94A3B8; border-top:1px solid #E2E8F0; padding-top:8px;'>
        Sistema de Control y Trazabilidad Odontológica IPSFANB — Documento Interno Oficial.
    </div>
</body>
</html>"""
