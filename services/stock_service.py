"""
===============================================================================
SERVICIO DE GESTIÓN DE STOCK (SERVICES / STOCK_SERVICE.PY) - EDICIÓN ULTRA-SEGURA
===============================================================================
Centraliza las reglas de negocio críticas para el control físico del almacén.
Garantiza la ejecución del algoritmo FEFO y paridad de tipos en Linux y Windows.
===============================================================================
"""

from db.medicamentos_repo import MedicamentoRepository
from db.lotes_repo import LoteRepository
from db.movimientos_repo import MovimientoRepository
from models.entities import Movimiento, Lote, Medicamento
from typing import List, Optional, Any, Tuple


class StockService:
    """
    Servicio encargado de la lógica transaccional de inventario.
    Coordina operaciones atómicas entre medicamentos, lotes y el registro Kardex.
    """
    def __init__(self) -> None:
        self.med_repo = MedicamentoRepository()
        self.lote_repo = LoteRepository()
        self.mov_repo = MovimientoRepository()

    def check_movement_requires_auth(self, tipo: str, med_id: int, cantidad: int, user_role: str) -> bool:
        """Determina si un egreso excede las políticas clínicas estándar de la consulta."""
        if tipo == "Salida" and user_role not in ["Programador", "Auditor"] and cantidad > 500:
            return True
        return False

    def check_low_stock_alert(self, med: Medicamento) -> None:
        """
        Espacio reservado para el disparador automático de eventos de desabastecimiento.
        Mantiene la firma tipada de forma compatible.
        """
        pass

    def register_entrada(self, med_id: int, lote_codigo: str, fecha_venc: str, cantidad: int, user_id: str, motivo: str = "Ingreso normal") -> int:
        """
        Registra el ingreso de existencias asociándolas a un código de lote específico.
        Si el lote ya existe para el insumo, incrementa su cantidad.
        """
        if cantidad <= 0:
            raise ValueError("La cantidad a ingresar debe ser mayor que cero.")

        med = self.med_repo.get_by_id(med_id)
        if not med or med.id is None:
            raise ValueError("El medicamento especificado no existe o es inválido.")

        lote = self.lote_repo.find_by_code(med_id, lote_codigo)
        if lote and lote.id is not None:
            lote_id = int(lote.id)
            nueva_cant = lote.cantidad + cantidad
            self.lote_repo.update_cantidad(lote_id, nueva_cant)
        else:
            nuevo_lote = Lote(id_medicamento=med_id, lote=lote_codigo, fecha_vencimiento=fecha_venc, cantidad=cantidad)
            lote_id = int(self.lote_repo.create(nuevo_lote))

        nuevo_stock_med = med.stock_actual + cantidad
        self.med_repo.update_stock(med_id, nuevo_stock_med)

        mov = Movimiento(tipo="Entrada", id_usuario=user_id, id_medicamento=med_id, id_lote=lote_id, cantidad=cantidad, motivo=motivo)
        self.mov_repo.create(mov)

        return lote_id

    def register_salida_fefo(self, med_id: int, cantidad: int, user_id: str, user_role: str, motivo: str = "Egreso normal") -> List[Tuple[str, int]]:
        """
        Despacha inventario basándose estrictamente en la fecha de caducidad más cercana.
        Aplica de forma transparente el algoritmo FEFO mitigando pérdidas por merma médica.
        """
        if cantidad <= 0:
            raise ValueError("La cantidad a egresar debe ser mayor que cero.")

        med = self.med_repo.get_by_id(med_id)
        if not med or med.id is None:
            raise ValueError("El medicamento especificado no existe o es inválido.")

        if self.check_movement_requires_auth("Salida", med_id, cantidad, user_role):
            raise PermissionError("Esta salida requiere una autorización debido a la cantidad excesiva.")

        if med.stock_actual < cantidad:
            raise ValueError(f"Stock insuficiente. Disponible global: {med.stock_actual} unidades. Solicitado: {cantidad}.")

        lotes_activos = self.lote_repo.get_active_by_medicamento(med_id)
        total_lotes_stock = sum(l.cantidad for l in lotes_activos)
        
        if total_lotes_stock < cantidad:
            raise ValueError(f"Stock insuficiente en lotes activos. Disponible en lotes: {total_lotes_stock}. Solicitado: {cantidad}.")

        cantidad_restante = cantidad
        lotes_afectados: List[Tuple[str, int]] = []

        for lote in lotes_activos:
            if cantidad_restante <= 0:
                break
            if lote.id is None:
                continue

            lote_id_valid = int(lote.id)
            descuento = min(lote.cantidad, cantidad_restante)
            nueva_cant_lote = lote.cantidad - descuento
            self.lote_repo.update_cantidad(lote_id_valid, nueva_cant_lote)

            mov = Movimiento(tipo="Salida", id_usuario=user_id, id_medicamento=med_id, id_lote=lote_id_valid, cantidad=descuento, motivo=motivo)
            self.mov_repo.create(mov)

            cantidad_restante -= descuento
            lotes_afectados.append((lote.lote, descuento))

        nuevo_stock_med = med.stock_actual - cantidad
        self.med_repo.update_stock(med_id, nuevo_stock_med)

        med.stock_actual = nuevo_stock_med
        self.check_low_stock_alert(med)

        return lotes_afectados

    def register_ajuste(self, med_id: int, lote_id: Optional[int], cantidad_nueva: int, user_id: str, motivo: str) -> int:
        """Registra un ajuste físico garantizando sincronización matemática exacta entre lotes y catálogo."""
        med = self.med_repo.get_by_id(med_id)
        if not med:
            raise ValueError("El insumo o medicamento especificado no existe.")

        if cantidad_nueva < 0:
            raise ValueError("La cantidad física contada no puede ser menor a cero.")

        diferencia = 0

        # CASO 1: Ajuste de un lote específico
        if lote_id and int(lote_id) > 0:
            lote = self.lote_repo.get_by_id(int(lote_id))
            if not lote:
                raise ValueError("El lote especificado para el ajuste no fue encontrado.")

            diferencia = cantidad_nueva - lote.cantidad
            self.lote_repo.update_cantidad(int(lote.id or 0), cantidad_nueva)

            # Recalcular stock global sumando los lotes reales
            nuevo_stock_med = self.recalculate_and_sync_stock(med_id)

            mov = Movimiento(
                tipo="Ajuste",
                id_usuario=user_id,
                id_medicamento=med_id,
                id_lote=lote.id,
                cantidad=diferencia,
                motivo=motivo
            )
            self.mov_repo.create(mov)

        # CASO 2: Ajuste Global (Sincronización en cascada)
        else:
            diferencia = cantidad_nueva - med.stock_actual
            if diferencia == 0:
                return 0  # No hay nada que ajustar

            lotes_activos = self.lote_repo.get_active_by_medicamento(med_id)
            
            # Si el ajuste es NEGATIVO (pérdida/merma), descontar en cascada (FEFO inverso)
            if diferencia < 0:
                cantidad_a_restar = abs(diferencia)
                for lote in lotes_activos:
                    if cantidad_a_restar <= 0:
                        break
                    descuento = min(lote.cantidad, cantidad_a_restar)
                    self.lote_repo.update_cantidad(int(lote.id or 0), lote.cantidad - descuento)
                    
                    mov = Movimiento(tipo="Ajuste", id_usuario=user_id, id_medicamento=med_id, id_lote=lote.id, cantidad=-descuento, motivo=motivo)
                    self.mov_repo.create(mov)
                    
                    cantidad_a_restar -= descuento
            
            # Si el ajuste es POSITIVO (sobrante encontrado), sumar al lote más reciente o crear uno
            else:
                if lotes_activos:
                    # Sumar al lote con fecha de vencimiento más lejana (el último de la lista)
                    lote_destino = lotes_activos[-1]
                    self.lote_repo.update_cantidad(int(lote_destino.id or 0), lote_destino.cantidad + diferencia)
                    id_lote_mov = lote_destino.id
                else:
                    # Si no hay lotes, crear un lote virtual de ajuste a un año
                    from datetime import datetime, timedelta
                    fecha_venc_default = (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d")
                    nuevo_lote = Lote(id_medicamento=med_id, lote="AJUSTE-SISTEMA", fecha_vencimiento=fecha_venc_default, cantidad=diferencia)
                    id_lote_mov = self.lote_repo.create(nuevo_lote)

                mov = Movimiento(tipo="Ajuste", id_usuario=user_id, id_medicamento=med_id, id_lote=id_lote_mov, cantidad=diferencia, motivo=motivo)
                self.mov_repo.create(mov)

            # Sincronizar el stock maestro final
            self.recalculate_and_sync_stock(med_id)
            med.stock_actual = cantidad_nueva

        self.check_low_stock_alert(med)
        return diferencia

    def recalculate_and_sync_stock(self, med_id: int) -> int:
        """Audita y unifica de forma automatizada las existencias totales de un insumo."""
        lotes = self.lote_repo.get_by_medicamento(med_id)
        stock_calculado = sum(l.cantidad for l in lotes)
        self.med_repo.update_stock(med_id, stock_calculado)
        return stock_calculado
