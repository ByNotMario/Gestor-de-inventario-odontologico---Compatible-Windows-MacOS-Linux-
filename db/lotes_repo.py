from db.connection import DatabaseConnection
from models.entities import Lote
from typing import List, Optional, cast

class LoteRepository:
    def __init__(self):
        self.db = DatabaseConnection()

    def _map_row(self, r: dict) -> Lote:
        return Lote(
            id=r["id"],
            id_medicamento=r["id_medicamento"],
            lote=r["lote"],
            fecha_vencimiento=str(r["fecha_vencimiento"]),
            cantidad=r["cantidad"]
        )

    def get_all(self) -> List[Lote]:
        query = "SELECT * FROM lotes ORDER BY fecha_vencimiento ASC"
        res = cast(List[dict], self.db.execute_query(query, fetch=True))
        return [self._map_row(r) for r in res] if res else []

    def get_by_id(self, lote_id: int) -> Optional[Lote]:
        query = "SELECT * FROM lotes WHERE id = %s"
        res = cast(List[dict], self.db.execute_query(query, (lote_id,), fetch=True))
        return self._map_row(res[0]) if res else None

    def get_by_medicamento(self, med_id: int) -> List[Lote]:
        query = "SELECT * FROM lotes WHERE id_medicamento = %s ORDER BY fecha_vencimiento ASC"
        res = cast(List[dict], self.db.execute_query(query, (med_id,), fetch=True))
        return [self._map_row(r) for r in res] if res else []

    def get_active_by_medicamento(self, med_id: int) -> List[Lote]:
        query = "SELECT * FROM lotes WHERE id_medicamento = %s AND cantidad > 0 ORDER BY fecha_vencimiento ASC"
        res = cast(List[dict], self.db.execute_query(query, (med_id,), fetch=True))
        return [self._map_row(r) for r in res] if res else []

    def create(self, l: Lote) -> int:
        query = "INSERT INTO lotes (id_medicamento, lote, fecha_vencimiento, cantidad) VALUES (%s, %s, %s, %s)"
        res = self.db.execute_query(query, (l.id_medicamento, l.lote, str(l.fecha_vencimiento), l.cantidad), commit=True)
        return res if isinstance(res, int) else 1

    def update(self, l: Lote):
        query = "UPDATE lotes SET lote = %s, fecha_vencimiento = %s, cantidad = %s WHERE id = %s"
        self.db.execute_query(query, (l.lote, str(l.fecha_vencimiento), l.cantidad, l.id), commit=True)

    def delete(self, lote_id: int):
        query = "DELETE FROM lotes WHERE id = %s"
        self.db.execute_query(query, (lote_id,), commit=True)

    def update_cantidad(self, lote_id: int, cantidad: int):
        query = "UPDATE lotes SET cantidad = %s WHERE id = %s"
        self.db.execute_query(query, (cantidad, lote_id), commit=True)
        
    def find_by_code(self, med_id: int, code: str) -> Optional[Lote]:
        query = "SELECT * FROM lotes WHERE id_medicamento = %s AND lote = %s"
        res = cast(List[dict], self.db.execute_query(query, (med_id, code), fetch=True))
        return self._map_row(res[0]) if res else None