from db.connection import DatabaseConnection
from models.entities import Movimiento
from typing import List, Optional, Any, cast

class MovimientoRepository:
    def __init__(self):
        self.db = DatabaseConnection()

    def _map_row_to_movimiento(self, r: dict) -> Movimiento:
        """Mapeador seguro para homogeneizar fechas entre MySQL y SQLite."""
        fecha_str = str(r["fecha"]) if r.get("fecha") is not None else ""
        return Movimiento(
            id=r["id"],
            tipo=r["tipo"],
            fecha=fecha_str,
            id_usuario=r["id_usuario"],
            id_medicamento=r["id_medicamento"],
            id_lote=r["id_lote"],
            cantidad=r["cantidad"],
            motivo=r["motivo"] or "",
            nombre_medicamento=r.get("nombre_medicamento", ""),
            nombre_usuario=r.get("nombre_usuario", ""),
            codigo_lote=r.get("codigo_lote") or "N/A"
        )

    def get_all(self) -> List[Movimiento]:
        query = """
            SELECT m.id, m.tipo, m.fecha, m.id_usuario, m.id_medicamento, m.id_lote, m.cantidad, m.motivo,
                   med.nombre as nombre_medicamento, u.username as nombre_usuario, l.lote as codigo_lote
            FROM movimientos m
            JOIN medicamentos med ON m.id_medicamento = med.id
            JOIN usuarios u ON m.id_usuario = u.cedula
            LEFT JOIN lotes l ON m.id_lote = l.id
            ORDER BY m.fecha DESC
        """
        res = cast(List[dict], self.db.execute_query(query, fetch=True))
        return [self._map_row_to_movimiento(r) for r in res] if res else []

    def get_by_medicamento(self, med_id: int) -> List[Movimiento]:
        query = """
            SELECT m.id, m.tipo, m.fecha, m.id_usuario, m.id_medicamento, m.id_lote, m.cantidad, m.motivo,
                   med.nombre as nombre_medicamento, u.username as nombre_usuario, l.lote as codigo_lote
            FROM movimientos m
            JOIN medicamentos med ON m.id_medicamento = med.id
            JOIN usuarios u ON m.id_usuario = u.cedula
            LEFT JOIN lotes l ON m.id_lote = l.id
            WHERE m.id_medicamento = %s
            ORDER BY m.fecha DESC
        """
        res = cast(List[dict], self.db.execute_query(query, (med_id,), fetch=True))
        return [self._map_row_to_movimiento(r) for r in res] if res else []

    def create(self, m: Movimiento) -> int:
        query = """
            INSERT INTO movimientos (tipo, id_usuario, id_medicamento, id_lote, cantidad, motivo)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        lote_id = m.id_lote if (m.id_lote and m.id_lote != "N/A" and str(m.id_lote).strip() != "0") else None
        params = (
            str(m.tipo).strip(),
            str(m.id_usuario).strip(),
            int(m.id_medicamento),
            lote_id,
            int(m.cantidad),
            str(m.motivo or "").strip()
        )
        res = self.db.execute_query(query, params, commit=True)
        return res if isinstance(res, int) else 1

    def get_period_entries(self, start_date: str, end_date: str) -> List[Movimiento]:
        query = """
            SELECT m.id, m.tipo, m.fecha, m.id_usuario, m.id_medicamento, m.id_lote, m.cantidad, m.motivo,
                   med.nombre as nombre_medicamento, u.username as nombre_usuario, l.lote as codigo_lote
            FROM movimientos m
            JOIN medicamentos med ON m.id_medicamento = med.id
            JOIN usuarios u ON m.id_usuario = u.cedula
            LEFT JOIN lotes l ON m.id_lote = l.id
            WHERE m.tipo = 'Entrada' AND DATE(m.fecha) BETWEEN %s AND %s
            ORDER BY m.fecha DESC
        """
        res = cast(List[dict], self.db.execute_query(query, (start_date, end_date), fetch=True))
        return [self._map_row_to_movimiento(r) for r in res] if res else []

    def get_period_exits(self, start_date: str, end_date: str) -> List[Movimiento]:
        query = """
            SELECT m.id, m.tipo, m.fecha, m.id_usuario, m.id_medicamento, m.id_lote, m.cantidad, m.motivo,
                   med.nombre as nombre_medicamento, u.username as nombre_usuario, l.lote as codigo_lote
            FROM movimientos m
            JOIN medicamentos med ON m.id_medicamento = med.id
            JOIN usuarios u ON m.id_usuario = u.cedula
            LEFT JOIN lotes l ON m.id_lote = l.id
            WHERE m.tipo = 'Salida' AND DATE(m.fecha) BETWEEN %s AND %s
            ORDER BY m.fecha DESC
        """
        res = cast(List[dict], self.db.execute_query(query, (start_date, end_date), fetch=True))
        return [self._map_row_to_movimiento(r) for r in res] if res else []

    def get_most_consumed(self, limit: int = 5) -> List[dict]:
        query = f"""
            SELECT med.nombre as medicamento, SUM(m.cantidad) as total_salidas
            FROM movimientos m
            JOIN medicamentos med ON m.id_medicamento = med.id
            WHERE m.tipo = 'Salida'
            GROUP BY m.id_medicamento, med.nombre
            ORDER BY total_salidas DESC
            LIMIT {int(limit)}
        """
        res = cast(List[dict], self.db.execute_query(query, fetch=True))
        return [dict(r) for r in res] if res else []

    def get_monthly_consumption(self) -> List[dict]:
        if getattr(self.db, "is_sqlite", False):
            query = """
                SELECT strftime('%Y-%m', m.fecha) as mes, SUM(m.cantidad) as total
                FROM movimientos m
                WHERE m.tipo = 'Salida'
                GROUP BY mes
                ORDER BY mes DESC
                LIMIT 12
            """
        else:
            query = """
                SELECT DATE_FORMAT(m.fecha, '%Y-%m') as mes, SUM(m.cantidad) as total
                FROM movimientos m
                WHERE m.tipo = 'Salida'
                GROUP BY DATE_FORMAT(m.fecha, '%Y-%m')
                ORDER BY mes DESC
                LIMIT 12
            """
        res = cast(List[dict], self.db.execute_query(query, fetch=True))
        return [dict(r) for r in res] if res else []