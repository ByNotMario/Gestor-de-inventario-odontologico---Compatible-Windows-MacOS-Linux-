# Gestor de Inventario Odontológico

  → Aplicación de escritorio multiplataforma (Windows, Linux y macOS) desarrollada en **Python** y **PySide6 (Qt 6)** para la gestión integral de insumos y medicamentos odontológicos, con control de lotes bajo el algoritmo **FEFO** (*First Expired, First Out*), trazabilidad de movimientos (Kardex), alertas de vencimiento/desabastecimiento y generación de reportes.

---

## Características Principales

- **Inventario de Insumos (`Inventario`)**:
  - Panel de métricas KPI (catálogo activo, alertas de stock bajo/agotado y categorías registradas).
  - Búsqueda en tiempo real, filtrado por categoría, visualización de ficha/imagen del insumo y CRUD completo según permisos de rol.
  - Importación y exportación masiva de inventario en formato **Excel (`.xlsx`)**.
  
- **Control de Lotes y Algoritmo FEFO (`Lotes`)**:
  - Registro de lotes por código y fecha de vencimiento.
  - Las salidas de inventario descuentan automáticamente de los lotes activos con fecha de caducidad más próxima (`StockService.register_salida_fefo`).
  
- **Kardex y Auditoría de Movimientos (`Movimientos`)**:
  - Registro de **Entradas**, **Salidas** (FEFO) y **Ajustes** físicos con sincronización automática de stock global y por lote.
  - Regla de control para egresos superiores a 500 unidades.
  
- **Sistema de Alertas (`Alertas`)**:
  - Detección de stock bajo o agotado (`stock_actual <= stock_minimo`).
  - Detección de lotes vencidos, que vencen hoy o próximos a vencer según el umbral configurado (`DIAS_VENCIMIENTO_ALERTA`, por defecto `30` días en `config.json`).
  
- **Reportes y Exportación (`Reportes`)**:
  - Reportes disponibles: *Consumo Mensual*, *Entradas por Período*, *Top 10 Medicamentos más Consumidos*, *Lotes Vencidos / Próximos a Vencer* y *Usuarios del Sistema*.
  - Exportación a **Excel (`.xlsx`)**, **PDF**, **CSV (UTF-8 con BOM)** y vista previa de impresión.
  
- **Control de Acceso, Roles y Seguridad (`Usuarios / Claves`)**:
  - Inicio de sesión con bloqueo temporal tras intentos fallidos, registro de cuentas y restablecimiento de contraseña mediante **Clave Especial de Registro** dinámica (código de 6 dígitos visible para `Auditor` y `Programador`).
  - Validación de cédula, correo electrónico, teléfono, nombre de usuario y contraseña (almacenada con hash SHA-256).
  - Roles soportados: `Programador`, `Auditor`, `Secretaria` y `Odontólogo`.
  
- **Persistencia Dual (MySQL + SQLite) y Respaldos**:
  - Conecta a **MySQL** (`PyMySQL`) por defecto y conmuta automáticamente a **SQLite** (`data/inventario_clinica.db`) si el servidor MySQL no está disponible.
  - En modo SQLite, genera copias de seguridad automáticas al cerrar la aplicación en `backups/` (conservando las 15 más recientes).
  
- **Interfaz Multiplataforma y Temas**:
  - Modos de apariencia **Claro**, **Oscuro** y **Auto** (detección del tema del sistema con `darkdetect`).
  - Estilo `Fusion`, soporte Wayland/X11 en Linux, escalado High-DPI y atajos de teclado.

---

## Roles y Permisos

| Rol | Inventario | Lotes | Movimientos | Alertas | Reportes | Usuarios / Claves |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Programador** | Ver / Crear / Editar / Eliminar / Excel | Ver / Crear / Editar / Eliminar | Entrada / Salida / Ajuste | Ver | Ver / Exportar | Ver clave y gestionar |
| **Auditor** | Ver / Exportar Excel | — | Solo lectura | Ver | Ver / Exportar | Solo lectura y clave |
| **Secretaria** | Ver / Crear / Editar / Excel | Ver / Crear / Editar | Entrada / Salida | Ver | — | — |
| **Odontólogo** | Ver / Exportar Excel | — | Salida | Ver | — | — |

---

## Requisitos Previos

- **Python 3.10+** (recomendado)
- Opcional: **MySQL Server** (si se desea persistencia en servidor; de lo contrario el sistema operará con SQLite local).

Dependencias listadas en `requirements.txt`:

- `PySide6>=6.5.0`
- `shiboken6>=6.5.0`
- `python-dotenv>=1.0.0`
- `PyMySQL>=1.1.0`
- `openpyxl>=3.1.2`
- `darkdetect>=0.8.0`
- `pywinstyles>=1.8`
- `cryptography>=41.0.0`

---

## Instalación y Ejecución

1. **Clonar o descargar el proyecto** y ubicarse en su directorio raíz:

   ```bash
   cd "Gestor de Inventario odontologico"
   ```

2. **Crear y activar un entorno virtual**:

   - En **Linux / macOS**:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```
   - En **Windows (PowerShell / CMD)**:
     ```bash
     python -m venv .venv
     .venv\Scripts\activate
     ```

3. **Instalar las dependencias**:

   ```bash
   pip install -r requirements.txt
   ```

4. **Ejecutar la aplicación**:

   ```bash
   python app.py
   ```

> **Nota:** `app.py` detecta automáticamente entornos virtuales llamados `.venv`, `venv` o `env` en la raíz del proyecto o en su directorio padre.

---

## Configuración

### Variables de Entorno (`.env`)

Puedes crear un archivo `.env` en la raíz del proyecto para personalizar la conexión a MySQL o la ruta de SQLite:

```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=tu_contraseña
DB_NAME=clinica_ipsfanb

SQLITE_PATH=data/inventario_clinica.db
DIAS_VENCIMIENTO_ALERTA=30
```

- Si deseas inicializar manualmente el esquema en MySQL, utiliza el archivo [`db/schema.sql`](db/schema.sql).
- Si MySQL no responde al iniciar, el sistema utiliza automáticamente la base de datos SQLite indicada en `SQLITE_PATH` y crea las tablas si no existen.

### Archivo `config.json`

Almacena configuraciones persistentes como los días de anticipación para las alertas de vencimiento:

```json
{
  "DIAS_VENCIMIENTO_ALERTA": 30
}
```

---

## Credenciales Iniciales

Cuando la tabla `usuarios` se encuentra vacía al inicializar la base de datos, el sistema crea automáticamente una cuenta administradora inicial:

- **Usuario:** `admin`
- **Contraseña:** `12345678`
- **Rol:** `Programador`
- **Cédula:** `00000000`

> te recomiendo cambiar esta contraseña tras el primer inicio de sesión.

---

## Atajos de Teclado

- `F1`: Abrir Guía de Uso
- `F5`: Actualizar todas las pestañas
- `Ctrl+F`: Enfocar búsqueda en la pestaña activa
- `Ctrl+1` … `Ctrl+6`: Navegar entre pestañas visibles
- `Ctrl+Q`: Salir del sistema
- En **Inventario / Lotes**: `Ctrl+N` (nuevo), `Enter` (editar), `Supr` (eliminar), `Espacio` (ver imagen del insumo), `Ctrl+S` (exportar Excel), `Ctrl+O` (importar Excel)
- En **Movimientos**: `Alt+E` (entrada), `Alt+S` (salida), `Alt+A` (ajuste)
- En **Reportes**: `Ctrl+G` (generar), `Ctrl+S` (Excel), `Ctrl+P` (PDF), `Ctrl+I` (vista de impresión)

---

## Estructura del Proyecto

```text
.
├── app.py                  # Punto de entrada y configuración multiplataforma Qt
├── config.json             # Parámetros persistentes (días de alerta de vencimiento)
├── requirements.txt        # Dependencias Python
├── logo.png / logo.ico     # Recursos gráficos institucionales
├── data/
│   └── inventario_clinica.db   # Base de datos SQLite local (respaldo automático)
├── backups/                # Copias de seguridad automáticas de SQLite
├── db/
│   ├── connection.py       # Gestor de conexión MySQL / SQLite y migración inicial
│   ├── schema.sql          # Esquema SQL oficial para MySQL (InnoDB / UTF8MB4)
│   ├── medicamentos_repo.py
│   ├── lotes_repo.py
│   ├── movimientos_repo.py
│   └── usuarios_repo.py
├── models/
│   └── entities.py         # Dataclasses: Usuario, Medicamento, Lote, Movimiento
├── services/
│   ├── stock_service.py    # Lógica transaccional de entradas, salidas FEFO y ajustes
│   ├── alert_service.py    # Evaluación de stock mínimo y fechas de vencimiento
│   ├── excel_service.py    # Importación y exportación de catálogo en Excel
│   └── report_service.py   # Generación de reportes y exportación a Excel, PDF y CSV
├── ui/
│   ├── login.py            # Autenticación, registro y cambio de contraseña
│   ├── main_window.py      # Ventana principal, menú, reloj, temas y backups
│   ├── dialogs.py          # Diálogos modales y guía de uso
│   ├── theme.py            # Hojas de estilo QSS (modo claro y oscuro)
│   └── tabs/
│       ├── inventario_tab.py
│       ├── lotes_tab.py
│       ├── movimientos_tab.py
│       ├── alertas_tab.py
│       ├── reportes_tab.py
│       └── usuarios_tab.py
└── utils/
    ├── config.py           # Carga de .env y config.json
    └── validators.py       # Validaciones de cédula, correo, teléfono, usuario y rol
```
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣠⣤⣤⣤⣤⣤⣶⣦⣤⣄⡀⠀⠀⠀⠀⠀⠀⠀⠀ 
⠀⠀⠀⠀⠀⠀⠀⠀⢀⣴⣿⡿⠛⠉⠙⠛⠛⠛⠛⠻⢿⣿⣷⣤⡀⠀⠀⠀⠀⠀ 
⠀⠀⠀⠀⠀⠀⠀⠀⣼⣿⠋⠀⠀⠀⠀⠀⠀⠀⢀⣀⣀⠈⢻⣿⣿⡄⠀⠀⠀⠀ 
⠀⠀⠀⠀⠀⠀⠀⣸⣿⡏⠀⠀⠀⣠⣶⣾⣿⣿⣿⠿⠿⠿⢿⣿⣿⣿⣄⠀⠀⠀ 
⠀⠀⠀⠀⠀⠀⠀⣿⣿⠁⠀⠀⢰⣿⣿⣯⠁⠀⠀⠀⠀⠀⠀⠀⠈⠙⢿⣷⡄⠀ 
⠀⠀⣀⣤⣴⣶⣶⣿⡟⠀⠀⠀⢸⣿⣿⣿⣆⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣿⣷⠀ 
⠀⢰⣿⡟⠋⠉⣹⣿⡇⠀⠀⠀⠘⣿⣿⣿⣿⣷⣦⣤⣤⣤⣶⣶⣶⣶⣿⣿⣿⠀ 
⠀⢸⣿⡇⠀⠀⣿⣿⡇⠀⠀⠀⠀⠹⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⡿⠃⠀ 
⠀⣸⣿⡇⠀⠀⣿⣿⡇⠀⠀⠀⠀⠀⠉⠻⠿⣿⣿⣿⣿⡿⠿⠿⠛⢻⣿⡇⠀⠀ 
⠀⣿⣿⠁⠀⠀⣿⣿⡇⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢸⣿⣧⠀⠀ 
⠀⣿⣿⠀⠀⠀⣿⣿⡇⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢸⣿⣿⠀⠀ 
⠀⣿⣿⠀⠀⠀⣿⣿⡇⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢸⣿⣿⠀⠀ 
⠀⢿⣿⡆⠀⠀⣿⣿⡇⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢸⣿⡇⠀⠀ 
⠀⠸⣿⣧⡀⠀⣿⣿⡇⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣿⣿⠃⠀⠀ 
⠀⠀⠛⢿⣿⣿⣿⣿⣇⠀⠀⠀⠀⠀⣰⣿⣿⣷⣶⣶⣶⣶⠶⠀⢠⣿⣿⠀⠀⠀ 
⠀⠀⠀⠀⠀⠀⠀⣿⣿⠀⠀⠀⠀⠀⣿⣿⡇⠀⣽⣿⡏⠁⠀⠀⢸⣿⡇⠀⠀⠀ 
⠀⠀⠀⠀⠀⠀⠀⣿⣿⠀⠀⠀⠀⠀⣿⣿⡇⠀⢹⣿⡆⠀⠀⠀⣸⣿⠇⠀⠀⠀ 
⠀⠀⠀⠀⠀⠀⠀⢿⣿⣦⣄⣀⣠⣴⣿⣿⠁⠀⠈⠻⣿⣿⣿⣿⡿⠏⠀⠀⠀⠀ 
⠀⠀⠀⠀⠀⠀⠀⠈⠛⠻⠿⠿⠿⠿⠋⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
  ____  _       _    _____   _    ____  ____  _______     ______
 | __ )| |     / \  |__  /  / \  |  _ \|  _ \| ____\ \   / / ___|
 |  _ \| |    / _ \   / /  / _ \ | |_) | | | |  _|  \ \ / /\___ \
 | |_) | |___/ ___ \ / /_ / ___ \|  _ <| |_| | |___  \ V /  ___) |
 |____/|_____/_/   \_\____/_/   \_\_| \_\____/|_____|  \_/  |____/
