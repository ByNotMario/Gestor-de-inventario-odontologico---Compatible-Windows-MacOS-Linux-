from typing import Optional, List, Dict, Any
from datetime import datetime
from typing import Optional

from db.medicamentos_repo import MedicamentoRepository
from db.lotes_repo import LoteRepository
from utils.config import Config


class AlertService:
    def __init__(self):
        self.med_repo = MedicamentoRepository()
        self.lote_repo = LoteRepository()

    def get_low_stock_alerts(self) -> List[Dict[str, Any]]:
        """Retorna medicamentos con stock actual igual o menor al mínimo."""
        meds = self.med_repo.get_all()
        alerts = []
        for m in meds:
            if m.stock_actual <= m.stock_minimo:
                nivel = "Crítico" if m.stock_actual == 0 else "Advertencia"
                alerts.append({
                    "tipo": "Stock Bajo",
                    "id_medicamento": m.id,
                    "nombre": m.nombre,
                    "categoria": m.categoria,
                    "detalle": f"Stock actual: {m.stock_actual} (Mínimo: {m.stock_minimo})",
                    "nivel": nivel,
                    "valor": m.stock_actual
                })
        return alerts

    def get_expiration_alerts(self, dias_umbral: Optional[int] = None) -> list:
        """
        Retorna lotes vencidos o próximos a vencer dentro del umbral de días.
        dias_umbral por defecto se toma de Config.DIAS_VENCIMIENTO_ALERTA.
        Optimizado para evitar el problema de consultas N+1 en bases de datos.
        """
        if dias_umbral is None:
            dias_umbral = Config.DIAS_VENCIMIENTO_ALERTA

        lotes = self.lote_repo.get_all()
        alerts = []
        hoy = datetime.now().date()
        
        # Mapeo en memoria (O(1)) para evitar sobrecargar la BD con múltiples SELECTs
        meds_dict = {m.id: m.nombre for m in self.med_repo.get_all()}

        for l in lotes:
            if l.cantidad <= 0:
                continue # No alertar por lotes vacíos
                
            nombre_med = meds_dict.get(l.id_medicamento, f"Med ID: {l.id_medicamento}")

            try:
                # Conversión universal y segura (Soporta tanto SQLite str como MySQL datetime.date)
                fecha_str = str(l.fecha_vencimiento).strip().split(" ")[0]
                fecha_venc = datetime.strptime(fecha_str, "%Y-%m-%d").date()
            except ValueError:
                alerts.append({
                    "tipo": "Fecha Inválida",
                    "id_medicamento": l.id_medicamento,
                    "nombre": nombre_med,
                    "lote": l.lote,
                    "fecha": str(l.fecha_vencimiento),
                    "detalle": "Formato de fecha de vencimiento corrupto o inválido.",
                    "nivel": "Crítico",
                    "dias_restantes": -999
                })
                continue

            diferencia = (fecha_venc - hoy).days

            if diferencia < 0:
                alerts.append({
                    "tipo": "Vencido",
                    "id_medicamento": l.id_medicamento,
                    "nombre": nombre_med,
                    "lote": l.lote,
                    "fecha": fecha_str,
                    "detalle": f"Caducó hace {-diferencia} días ({l.cantidad} uds). No aplicar en consulta.",
                    "nivel": "Crítico",
                    "dias_restantes": diferencia,
                    "cantidad": l.cantidad
                })
            elif diferencia == 0:
                alerts.append({
                    "tipo": "Vence Hoy",
                    "id_medicamento": l.id_medicamento,
                    "nombre": nombre_med,
                    "lote": l.lote,
                    "fecha": fecha_str,
                    "detalle": f"¡VENCE HOY! Descartar o separar de consulta ({l.cantidad} uds).",
                    "nivel": "Crítico",
                    "dias_restantes": 0,
                    "cantidad": l.cantidad
                })
            elif 0 < diferencia <= dias_umbral:
                alerts.append({
                    "tipo": "Próximo a Vencer",
                    "id_medicamento": l.id_medicamento,
                    "nombre": nombre_med,
                    "lote": l.lote,
                    "fecha": fecha_str,
                    "detalle": f"Margen de uso: {diferencia} días ({l.cantidad} uds disponibles).",
                    "nivel": "Advertencia",
                    "dias_restantes": diferencia,
                    "cantidad": l.cantidad
                })
        return alerts

    def get_compiled_alerts(self, dias_umbral: Optional[int] = None) -> list:
        """Retorna una lista consolidada de todas las alertas activas."""
        return self.get_low_stock_alerts() + self.get_expiration_alerts(dias_umbral)