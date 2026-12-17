from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

__all__ = [
    "Usuario",
    "Medicamento",
    "Lote",
    "Movimiento"
]

@dataclass
class Usuario:
    cedula: str = ""
    username: str = ""
    password_hash: str = ""
    rol: str = ""
    telefono: str = ""
    email: str = ""

@dataclass
class Medicamento:
    id: Optional[int] = None
    nombre: str = ""
    categoria: str = ""
    unidad: str = ""
    stock_actual: int = 0
    stock_minimo: int = 5
    descripcion: str = ""
    imagen: str = ""

@dataclass
class Lote:
    id: Optional[int] = None
    id_medicamento: int = 0
    lote: str = ""
    fecha_vencimiento: str = ""
    cantidad: int = 0

@dataclass
class Movimiento:
    id: Optional[int] = None
    tipo: str = ""
    fecha: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    id_usuario: str = ""
    id_medicamento: int = 0
    id_lote: Optional[int] = None
    cantidad: int = 0
    motivo: str = ""
    nombre_medicamento: Optional[str] = None
    nombre_usuario: Optional[str] = None
    codigo_lote: Optional[str] = None