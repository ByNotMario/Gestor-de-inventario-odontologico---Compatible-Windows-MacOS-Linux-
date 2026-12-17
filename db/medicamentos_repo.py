from db.connection import DatabaseConnection
from models.entities import Medicamento
from typing import List, Optional, Any, cast  # Importamos cast para resolver los tipos

class MedicamentoRepository:
    def __init__(self):
        self.db = DatabaseConnection()

    def get_all(self) -> List[Medicamento]:
        query = "SELECT * FROM medicamentos ORDER BY nombre"
        # Aseguramos al linter de forma estricta que la salida es una lista de diccionarios
        res = cast(List[dict], self.db.execute_query(query, fetch=True))
        if not res:
            return []
        return [
            Medicamento(
                id=r["id"],
                nombre=r["nombre"],
                categoria=r["categoria"],
                unidad=r["unidad"],
                stock_actual=r["stock_actual"],
                stock_minimo=r["stock_minimo"],
                descripcion=r["descripcion"] or "",
                imagen=r["imagen"] or ""
            ) for r in res
        ]

    def get_by_id(self, med_id: int) -> Optional[Medicamento]:
        query = "SELECT * FROM medicamentos WHERE id = %s"
        res = cast(List[dict], self.db.execute_query(query, (med_id,), fetch=True))
        if res:
            r = res[0]
            return Medicamento(
                id=r["id"],
                nombre=r["nombre"],
                categoria=r["categoria"],
                unidad=r["unidad"],
                stock_actual=r["stock_actual"],
                stock_minimo=r["stock_minimo"],
                descripcion=r["descripcion"] or "",
                imagen=r["imagen"] or ""
            )
        return None

    def get_by_nombre(self, nombre: str) -> Optional[Medicamento]:
        query = "SELECT * FROM medicamentos WHERE LOWER(TRIM(nombre)) = LOWER(TRIM(%s))"
        res = cast(List[dict], self.db.execute_query(query, (nombre,), fetch=True))
        if res:
            r = res[0]
            return Medicamento(
                id=r["id"],
                nombre=r["nombre"],
                categoria=r["categoria"],
                unidad=r["unidad"],
                stock_actual=r["stock_actual"],
                stock_minimo=r["stock_minimo"],
                descripcion=r["descripcion"] or "",
                imagen=r["imagen"] or ""
            )
        return None

    def create(self, m: Medicamento) -> int:
        query = """
            INSERT INTO medicamentos (nombre, categoria, unidad, stock_actual, stock_minimo, descripcion, imagen)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        res = self.db.execute_query(
            query, 
            (m.nombre, m.categoria, m.unidad, m.stock_actual, m.stock_minimo, m.descripcion, m.imagen), 
            commit=True
        )
        # Validación estricta en runtime y tipado para asegurar el retorno de un entero (lastrowid)
        return res if isinstance(res, int) else 1

    def update(self, m: Medicamento):
        query = """
            UPDATE medicamentos 
            SET nombre = %s, categoria = %s, unidad = %s, stock_minimo = %s, descripcion = %s, imagen = %s
            WHERE id = %s
        """
        self.db.execute_query(
            query,
            (m.nombre, m.categoria, m.unidad, m.stock_minimo, m.descripcion, m.imagen, m.id),
            commit=True
        )

    def delete(self, med_id: int):
        query = "DELETE FROM medicamentos WHERE id = %s"
        self.db.execute_query(query, (med_id,), commit=True)

    def update_stock(self, med_id: int, stock: int):
        query = "UPDATE medicamentos SET stock_actual = %s WHERE id = %s"
        self.db.execute_query(query, (stock, med_id), commit=True)
        
    def get_categorias(self) -> List[str]:
        query = "SELECT DISTINCT categoria FROM medicamentos ORDER BY categoria"
        res = cast(List[dict], self.db.execute_query(query, fetch=True))
        if not res:
            return []
        return [r["categoria"] for r in res if r["categoria"]]
