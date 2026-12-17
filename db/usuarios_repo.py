"""
===============================================================================
REPOSITORIO DE USUARIOS (DB / USUARIOS_REPO.PY) - REVISIÓN DE TIPOS
===============================================================================
Maneja el acceso a datos y operaciones CRUD sobre la tabla 'usuarios'.
Utiliza la abstracción de DatabaseConnection para soporte híbrido SQLite/MySQL.
===============================================================================
"""

from db.connection import DatabaseConnection
from models.entities import Usuario
from typing import Optional, List, cast  # Importación de 'cast' para sanear el linter

class UsuarioRepository:
    """
    Repositorio para gestionar las operaciones CRUD de la tabla usuarios.
    Maneja la autenticación y registro de nuevos usuarios usando Cédula como PK.
    """
    def __init__(self):
        self.db = DatabaseConnection()

    def get_by_username(self, username: str) -> Optional[Usuario]:
        """Obtiene un usuario de forma tolerante a mayúsculas/minúsculas en ambos motores."""
        clean_user = str(username).strip().lower()
        query = "SELECT * FROM usuarios WHERE LOWER(username) = LOWER(%s)"
        res = cast(List[dict], self.db.execute_query(query, (clean_user,), fetch=True))
        if res:
            r = res[0]
            return Usuario(
                cedula=r["cedula"],
                username=r["username"],
                password_hash=r["password_hash"],
                rol=r["rol"],
                telefono=r["telefono"],
                email=r.get("email", "")
            )
        return None

    def get_by_cedula(self, cedula: str) -> Optional[Usuario]:
        """Obtiene un usuario por su Cédula de Identidad (PK)."""
        query = "SELECT * FROM usuarios WHERE cedula = %s"
        res = cast(List[dict], self.db.execute_query(query, (cedula,), fetch=True))
        if res:
            r = res[0]
            return Usuario(
                cedula=r["cedula"],
                username=r["username"],
                password_hash=r["password_hash"],
                rol=r["rol"],
                telefono=r["telefono"],
                email=r.get("email", "")
            )
        return None

    def create(self, usuario: Usuario) -> None:
        """Inserta un nuevo usuario en la base de datos."""
        query = "INSERT INTO usuarios (cedula, username, password_hash, rol, telefono, email) VALUES (%s, %s, %s, %s, %s, %s)"
        self.db.execute_query(
            query,
            (usuario.cedula, usuario.username, usuario.password_hash, usuario.rol, usuario.telefono, usuario.email),
            commit=True
        )

    def update_password(self, cedula: str, new_hash: str) -> None:
        """Actualiza la contraseña encriptada de un usuario."""
        query = "UPDATE usuarios SET password_hash = %s WHERE cedula = %s"
        self.db.execute_query(query, (new_hash, cedula), commit=True)

    def get_all(self) -> List[Usuario]:
        """Obtiene el listado completo de usuarios registrados."""
        query = "SELECT * FROM usuarios ORDER BY username"
        res = cast(List[dict], self.db.execute_query(query, fetch=True))
        if not res:
            return []
        return [
            Usuario(
                cedula=r["cedula"],
                username=r["username"],
                password_hash=r["password_hash"],
                rol=r["rol"],
                telefono=r["telefono"],
                email=r.get("email", "")
            )
            for r in res
        ]
        
    def delete(self, cedula: str):
        """Elimina un usuario por su cédula."""
        query = "DELETE FROM usuarios WHERE cedula = %s"
        self.db.execute_query(query, (cedula,), commit=True)
