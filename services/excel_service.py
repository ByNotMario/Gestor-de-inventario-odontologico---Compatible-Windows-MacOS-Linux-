import os
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from db.medicamentos_repo import MedicamentoRepository
from services.stock_service import StockService
from models.entities import Medicamento


def _parse_int(value: Any, default: int = 0) -> int:
    """Convierte de forma segura cualquier celda de Excel a número entero."""
    if value is None or str(value).strip() == "":
        return default
    try:
        return int(float(str(value).strip()))
    except (ValueError, TypeError):
        return default


class ExcelService:
    def __init__(self):
        self.med_repo = MedicamentoRepository()
        self.stock_service = StockService()

    def export_inventory(self, file_path: str) -> bool:
        try:
            meds = self.med_repo.get_all()
            wb = Workbook()
            ws = wb.active
            if ws is None:
                raise ValueError("No se pudo inicializar la hoja activa de Excel.")

            ws.title = "Inventario Odontológico"
            ws.sheet_view.showGridLines = True

            fill_banner = PatternFill(start_color="061F41", end_color="061F41", fill_type="solid")
            fill_header = PatternFill(start_color="184B7A", end_color="184B7A", fill_type="solid")
            fill_alt    = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
            fill_low_stock = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")

            font_title  = Font(name="Segoe UI", size=14, bold=True, color="FFFFFF")
            font_sub    = Font(name="Segoe UI", size=9, italic=True, color="475569")
            font_header = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
            font_data   = Font(name="Segoe UI", size=10, color="0F172A")
            font_bold   = Font(name="Segoe UI", size=10, bold=True, color="991B1B")

            thin_border = Border(
                left=Side(style='thin', color='CBD5E1'),
                right=Side(style='thin', color='CBD5E1'),
                top=Side(style='thin', color='CBD5E1'),
                bottom=Side(style='thin', color='CBD5E1')
            )

            ws.merge_cells("A1:G1")
            ws["A1"] = "CLÍNICA ODONTOLÓGICA IPSFANB TÁCHIRA — CATÁLOGO DE INVENTARIO"
            ws["A1"].font = font_title
            ws["A1"].fill = fill_banner
            ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
            ws.row_dimensions[1].height = 38

            ws.merge_cells("A2:G2")
            fecha_str = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
            ws["A2"] = f"Reporte exportado el: {fecha_str} | Total de insumos registrados: {len(meds)}"
            ws["A2"].font = font_sub
            ws["A2"].alignment = Alignment(horizontal="right", vertical="center")
            ws.row_dimensions[2].height = 18

            headers = [
                "ID", "Nombre del Insumo", "Categoría", "Unidad de Medida",
                "Stock Actual", "Stock Mínimo", "Descripción"
            ]
            for col_idx, h in enumerate(headers, 1):
                cell = ws.cell(row=4, column=col_idx, value=h)
                cell.font = font_header
                cell.fill = fill_header
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.border = thin_border
            ws.row_dimensions[4].height = 26

            for row_idx, m in enumerate(meds, 5):
                row_values = [
                    m.id,
                    m.nombre,
                    m.categoria,
                    m.unidad,
                    m.stock_actual,
                    m.stock_minimo,
                    m.descripcion
                ]
                es_bajo_stock = m.stock_actual <= m.stock_minimo

                for col_idx, val in enumerate(row_values, 1):
                    cell = ws.cell(row=row_idx, column=col_idx, value=val)
                    cell.font = font_data
                    cell.border = thin_border

                    if col_idx == 5 and es_bajo_stock:
                        cell.fill = fill_low_stock
                        cell.font = font_bold
                    elif row_idx % 2 == 0:
                        cell.fill = fill_alt

                    if col_idx in [1, 5, 6]:
                        cell.alignment = Alignment(horizontal="center", vertical="center")
                    elif col_idx in [3, 4]:
                        cell.alignment = Alignment(horizontal="center", vertical="center")
                    else:
                        cell.alignment = Alignment(horizontal="left", vertical="center")

                ws.row_dimensions[row_idx].height = 20

            for col_idx, col in enumerate(ws.columns, 1):
                col_cells = list(col)
                max_len = max(len(str(c.value or "")) for c in col_cells)
                col_letter = get_column_letter(col_idx)
                ws.column_dimensions[col_letter].width = max(max_len + 4, 12)



            wb.save(file_path)
            return True
        except PermissionError:
            print(f"Permiso denegado. El archivo Excel '{file_path}' está abierto en otro programa.")
            raise PermissionError("El archivo Excel está actualmente abierto. Ciérrelo antes de exportar.")
        except Exception as e:
            print(f"Error al exportar inventario a Excel: {e}")
            raise e

    def import_inventory(self, file_path: str, user_id: str = "SISTEMA") -> Dict[str, Any]:
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"El archivo especificado no existe: {file_path}")

        try:
            wb = load_workbook(file_path, data_only=True)
            ws = wb.active
            if ws is None:
                raise ValueError("No se encontró ninguna hoja de cálculo activa.")
        except Exception as e:
            raise ValueError(f"No se pudo leer el archivo Excel: {e}")

        header_row_idx = None
        col_map: Dict[str, int] = {}

        expected_aliases = {
            "id": "id",
            "codigo": "id",
            "código": "id",
            "nombre": "nombre",
            "insumo": "nombre",
            "medicamento": "nombre",
            "categoria": "categoria",
            "categoría": "categoria",
            "unidad": "unidad",
            "stock actual": "stock_actual",
            "cantidad": "stock_actual",
            "stock minimo": "stock_minimo",
            "stock mínimo": "stock_minimo",
            "descripcion": "descripcion",
            "descripción": "descripcion"
        }

        for r in range(1, min(16, ws.max_row + 1)):
            row_vals = [ws.cell(row=r, column=c).value for c in range(1, ws.max_column + 1)]
            detected: Dict[str, int] = {}
            for col_idx, val in enumerate(row_vals, 1):
                if val is not None:
                    norm = str(val).strip().lower()
                    if norm in expected_aliases:
                        detected[expected_aliases[norm]] = col_idx

            if "nombre" in detected and "categoria" in detected and "unidad" in detected:
                header_row_idx = r
                col_map = detected
                break

        if not header_row_idx:
            raise ValueError("El archivo Excel debe contener al menos las columnas: 'Nombre', 'Categoría' y 'Unidad'.")

        inserted_count = 0
        updated_count = 0
        errors = []
        total_data_rows = 0

        from db.usuarios_repo import UsuarioRepository
        usr_repo = UsuarioRepository()
        valid_user_id = str(user_id) if user_id else "00000000"
        if not usr_repo.get_by_cedula(valid_user_id):
            all_users = usr_repo.get_all()
            valid_user_id = all_users[0].cedula if all_users else "00000000"


        # Función auxiliar segura para parsear enteros sin NameError
        def _to_int(val, default):
            if val is None or str(val).strip() == "":
                return default
            try:
                return int(float(str(val).strip()))
            except (ValueError, TypeError):
                return default

        max_r = ws.max_row or 1
        for r in range(header_row_idx + 1, max_r + 1):
            row_cells = [ws.cell(row=r, column=c).value for c in range(1, ws.max_column + 1)]
            if all(v is None or str(v).strip() == "" for v in row_cells):
                continue

            total_data_rows += 1
            line_num = r

            try:
                nombre_raw = ws.cell(row=r, column=col_map["nombre"]).value
                if not nombre_raw or not str(nombre_raw).strip():
                    raise ValueError("El 'Nombre' del insumo es obligatorio.")
                nombre = str(nombre_raw).strip()

                cat_raw = ws.cell(row=r, column=col_map["categoria"]).value
                if not cat_raw or not str(cat_raw).strip():
                    raise ValueError("La 'Categoría' es obligatoria.")
                categoria = str(cat_raw).strip()

                uni_raw = ws.cell(row=r, column=col_map["unidad"]).value
                if not uni_raw or not str(uni_raw).strip():
                    raise ValueError("La 'Unidad de Medida' es obligatoria.")
                unidad = str(uni_raw).strip()

                stock_min = 5
                if "stock_minimo" in col_map:
                    sm_raw = ws.cell(row=r, column=col_map["stock_minimo"]).value
                    stock_min = max(0, _to_int(sm_raw, 5))

                stock_act = 0
                if "stock_actual" in col_map:
                    sa_raw = ws.cell(row=r, column=col_map["stock_actual"]).value
                    stock_act = max(0, _to_int(sa_raw, 0))

                desc = ""
                if "descripcion" in col_map:
                    desc_raw = ws.cell(row=r, column=col_map["descripcion"]).value
                    if desc_raw is not None:
                        desc = str(desc_raw).strip()

                med_id_val: Optional[int] = None
                if "id" in col_map:
                    id_raw = ws.cell(row=r, column=col_map["id"]).value
                    if id_raw not in (None, ""):
                        val_parsed = _to_int(id_raw, -1)
                        if val_parsed > 0:
                            med_id_val = val_parsed

                med_existente: Optional[Medicamento] = None
                if med_id_val is not None:
                    med_existente = self.med_repo.get_by_id(med_id_val)

                if not med_existente:
                    med_existente = self.med_repo.get_by_nombre(nombre)

                if med_existente and med_existente.id is not None:
                    # 1. ACTUALIZAR MEDICAMENTO EXISTENTE
                    med_existente.nombre = nombre
                    med_existente.categoria = categoria
                    med_existente.unidad = unidad
                    med_existente.stock_minimo = stock_min
                    if desc:
                        med_existente.descripcion = desc

                    self.med_repo.update(med_existente)

                    if stock_act > 0:
                        fecha_venc_default = (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d")
                        lote_excel_cod = f"LOT-IMP-{datetime.now().strftime('%y%m%d')}"
                        self.stock_service.register_entrada(
                            med_id=int(med_existente.id),
                            lote_codigo=lote_excel_cod,
                            fecha_venc=fecha_venc_default,
                            cantidad=stock_act,
                            user_id=valid_user_id,
                            motivo="Ingreso de existencias mediante importación de Excel"
                        )
                    updated_count += 1
                else:
                    # 2. CREAR NUEVO MEDICAMENTO (FALTABA EN TU CÓDIGO)
                    nuevo_med = Medicamento(
                        nombre=nombre,
                        categoria=categoria,
                        unidad=unidad,
                        stock_actual=0,
                        stock_minimo=stock_min,
                        descripcion=desc,
                        imagen=""
                    )
                    nuevo_id = self.med_repo.create(nuevo_med)

                    if stock_act > 0:
                        fecha_venc_default = (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d")
                        self.stock_service.register_entrada(
                            med_id=nuevo_id,
                            lote_codigo="LOT-INICIAL",
                            fecha_venc=fecha_venc_default,
                            cantidad=stock_act,
                            user_id=valid_user_id,
                            motivo="Stock inicial registrado vía importación Excel"
                        )
                    inserted_count += 1

            except Exception as row_err:
                errors.append(f"Fila {line_num}: {row_err}")

        return {
            "success": True,
            "total_rows": total_data_rows,
            "inserted": inserted_count,
            "updated": updated_count,
            "errors": errors
        }