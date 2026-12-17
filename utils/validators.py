"""=============================================================================
MÓDULO DE VALIDACIONES CENTRALIZADAS DEL SISTEMA (UTILS / VALIDATORS.PY)
==============================================================================="""

import re
import math
from datetime import datetime
from typing import Any, Union


def validate_required(text: Any, field_name: str) -> str:
    """Verifica que un campo no sea nulo, vacío ni contenga solo espacios."""
    if text is None:
        raise ValueError(f"El campo '{field_name}' es obligatorio y no puede estar vacío.")
    text_str = str(text).strip()
    if not text_str:
        raise ValueError(f"El campo '{field_name}' es obligatorio y no puede estar vacío.")
    return text_str


def validate_positive_int(value: Any, field_name: str) -> int:
    """Verifica que el valor sea un entero >= 0 sin aceptar decimales no exactos."""
    if isinstance(value, float) and not value.is_integer():
        raise ValueError(f"El campo '{field_name}' debe ser un número entero exacto, sin decimales.")
    try:
        val = int(value)
        if val < 0:
            raise ValueError()
        return val
    except (ValueError, TypeError):
        raise ValueError(f"El campo '{field_name}' debe ser un número entero mayor o igual a 0.")


def validate_positive_float(value: Any, field_name: str) -> float:
    """Verifica que el valor sea un decimal válido >= 0.00, protegiendo contra NaN e Infinitos."""
    try:
        val = float(value)
        if math.isnan(val) or math.isinf(val) or val < 0.0:
            raise ValueError()
        return round(val, 2)
    except (ValueError, TypeError):
        raise ValueError(f"El campo '{field_name}' debe ser un número decimal válido mayor o igual a 0.00.")


def validate_future_date(date_str: str, field_name: str, allow_today: bool = True) -> str:
    """Verifica que la fecha cumpla con el formato ISO AAAA-MM-DD y sea válida."""
    date_clean = validate_required(date_str, field_name)
    try:
        fecha = datetime.strptime(date_clean, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(f"El campo '{field_name}' debe tener un formato de fecha real válido (AAAA-MM-DD).")

    hoy = datetime.now().date()
    if allow_today:
        if fecha < hoy:
            raise ValueError(f"La fecha de vencimiento en '{field_name}' no puede ser anterior al día de hoy.")
    else:
        if fecha <= hoy:
            raise ValueError(f"La fecha en '{field_name}' debe ser estrictamente posterior al día de hoy.")

    return date_clean


def validate_clinical_email(email: str) -> str:
    """XD
    """
    email_clean = validate_required(email, "Correo Electrónico").lower()

    email_regex = r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$'
    if not re.match(email_regex, email_clean) or ".." in email_clean:
        raise ValueError("Por favor, ingrese un formato de correo electrónico válido (ej: usuario@EMAIL.COM).")

    dominio = email_clean.split('@')[-1]

    # Dominios autorizados institucionalmente
    dominios_permitidos = {
        "gmail.com", "hotmail.com", "yahoo.com", "outlook.com",
        "cantv.net", "WAZA.COM"
    }

    # Se permite si está explícitamente en la lista o si pertenece al dominio salud gubernamental venezolano
    es_valido = (
        dominio in dominios_permitidos or
        dominio.endswith((".mil.ve", ".gob.ve", ".edu.ve"))
    )

    if not es_valido:
        raise ValueError(f"El dominio '@{dominio}' no está autorizado para el registro en el sistema clínico.")

    return email_clean


def validate_username_format(username: str) -> str:
    """
    Nombre de usuario: 4 a 20 caracteres.
    Debe comenzar con letra o número (no símbolos iniciales sueltos como '....').
    """
    user_clean = validate_required(username, "Nombre de Usuario").lower()
    if not re.match(r'^[a-z0-9][a-z0-9._]{2,18}[a-z0-9]$', user_clean) or ".." in user_clean:
        raise ValueError(
            "El nombre de usuario debe tener entre 4 y 20 caracteres,\n"
            "comenzar y terminar con letra o número (puede contener puntos y guiones bajos intermedios)."
        )
    return user_clean


def validate_password_security(password: str, bypass_default: bool = False) -> str:
    """
    Valida seguridad de contraseñas: mínimo 8 caracteres, alfanumérica, sin espacios en blanco.
    """
    if not password:
        raise ValueError("La contraseña no puede estar vacía.")

    if len(password) < 8 or len(password) > 128:
        raise ValueError("La contraseña debe tener entre 8 y 128 caracteres de longitud.")

    if re.search(r'\s', password):
        raise ValueError("La contraseña no debe contener espacios en blanco ni saltos de línea.")

    # La contraseña por defecto del sembrado '12345678' se acepta si se solicita expresamente
    if bypass_default and password == "12345678":
        return password

    if not re.search(r'[A-Za-z]', password) or not re.search(r'[0-9]', password):
        raise ValueError("La contraseña es débil. Debe incluir obligatoriamente letras y números.")

    return password


def validate_venezuelan_cedula(cedula: str) -> str:
    """
    Valida y formatea Cédulas de Identidad venezolanas (ej: V-12345678 o E-81234567).
    Admite y respeta la cuenta raíz de control del sistema (00000000).
    """
    cedula_clean = validate_required(cedula, "Cédula de Identidad").upper()

    # Excepción autorizada: Usuario 'admin' raíz predefinido por el sistema
    if cedula_clean in ("00000000", "V-00000000"):
        return "00000000"

    prefix = "V"
    if cedula_clean.startswith(("V-", "E-")):
        prefix = cedula_clean[0]
        digits_only = cedula_clean[2:]
    elif cedula_clean.startswith(("V", "E")) and len(cedula_clean) > 1 and cedula_clean[1].isdigit():
        prefix = cedula_clean[0]
        digits_only = cedula_clean[1:]
    else:
        digits_only = cedula_clean

    digits_only = re.sub(r"[^\d]", "", digits_only)

    if not digits_only or len(digits_only) < 6 or len(digits_only) > 8:
        raise ValueError("Formato de Cédula incorrecto. Debe contener entre 6 y 8 dígitos numéricos reales.")

    num_val = int(digits_only)
    if num_val < 100000 or num_val > 99999999:
        raise ValueError("El número de Cédula ingresado se encuentra fuera del rango válido de emisión nacional.")

    if len(set(digits_only)) == 1:
        raise ValueError("El número de Cédula ingresado es inválido (todos los dígitos son idénticos).")

    invalid_dummies = {"123456", "1234567", "12345678", "87654321"}
    if digits_only in invalid_dummies:
        raise ValueError("El número de Cédula ingresado corresponde a un patrón ficticio no permitido.")

    return f"{prefix}-{digits_only}"


def validate_phone(phone: str) -> str:
    """
    Valida números telefónicos venezolanos:
    - Móviles: 0414, 0424, 0412, 0416, 0426
    - Fijos Nacionales: 0212 (), 0276 (), 0241 (),
      0261 (), 0251 (), 0243 (), 0281 (), 0274 (), etc.
    - Soporta prefijo internacional '+58'.
    """
    phone_clean = validate_required(phone, "Teléfono")

    # Caso administrativo especial para el usuario semilla inicial
    if phone_clean in ("0000-0000000", "00000000000"):
        return "0000-0000000"

    # Eliminar símbolos, espacios y formato internacional +58
    tel = re.sub(r'[\s\-()+.]', '', phone_clean)
    if tel.startswith("58"):
        tel = "0" + tel[2:]

    # Prefijos autorizados en toda la República Bolivariana de Venezuela
    regex_venezuela = r'^(0414|0424|0412|0416|0426|0212|0276|0241|0261|0251|0243|0281|0286|0274|0273|0275|0293|0295)\d{7}$'

    if not re.match(regex_venezuela, tel):
        raise ValueError(
            "Ingrese un número de contacto válido de Venezuela con código de área o móvil\n"
            "."
        )

    return f"{tel[:4]}-{tel[4:]}"


def validate_role_security(role: str) -> str:
    """Verifica el rol normalizando mayúsculas y acentos de forma tolerante."""
    role_clean = validate_required(role, "Rol de Usuario").strip()

    mapping = {
        "programador": "Programador",
        "auditor": "Auditor",
        "secretaria": "Secretaria",
        "odontologo": "Odontólogo",
        "odontólogo": "Odontólogo"
    }

    normalized = mapping.get(role_clean.lower())
    if not normalized:
        raise ValueError("El rol seleccionado no es válido dentro de la jerarquía clínica.")

    if normalized == "Programador":
        raise ValueError("No se permite registrar cuentas con el rol 'Programador' mediante este formulario.")

    return normalized
