# Sistema Contable — Libro Mayor & Diario (con PostgreSQL)

Este paquete tiene 3 partes:

```
contable-app/
├── backend/          → API en Python (FastAPI) que habla con PostgreSQL
│   ├── app.py
│   ├── schema.sql
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   └── index.html    → la app web, conectada al backend (usa la base de datos real)
└── README.md          → esta guía
```

También puedes usar `index.html` (en la raíz, fuera de `frontend/`) directamente como
artefacto dentro de Claude.ai — esa versión guarda los datos con el almacenamiento propio
del chat, sin necesidad de backend. La versión de `frontend/index.html` es para cuando
quieras correr la app en tu propia computadora con una base de datos PostgreSQL real.

---

## Paso a paso

### 1. Instalar PostgreSQL

**Windows:** descarga el instalador desde https://www.postgresql.org/download/windows/
y sigue el asistente (anota la contraseña que le pongas al usuario `postgres`).

**Mac (con Homebrew):**
```bash
brew install postgresql@16
brew services start postgresql@16
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
sudo systemctl start postgresql
```

### 2. Crear la base de datos y el usuario

Abre una terminal y entra a PostgreSQL como el usuario administrador:

```bash
sudo -u postgres psql        # en Linux
# o simplemente: psql -U postgres     (Windows/Mac)
```

Dentro de `psql`, ejecuta:

```sql
CREATE DATABASE contable_db;
CREATE USER contable_user WITH PASSWORD 'cambia_esta_clave';
GRANT ALL PRIVILEGES ON DATABASE contable_db TO contable_user;
\q
```

### 3. Crear las tablas

Desde la carpeta `backend/`, carga el esquema:

```bash
psql -U contable_user -d contable_db -h localhost -f schema.sql
```

Te pedirá la contraseña que pusiste en el paso 2. Esto crea las tablas `compras`,
`ventas`, `asientos_iniciales` y `asientos_iniciales_lineas`.

### 4. Configurar el backend (Python)

Necesitas Python 3.10 o superior. Desde la carpeta `backend/`:

```bash
python3 -m venv venv
source venv/bin/activate        # en Windows: venv\Scripts\activate

pip install -r requirements.txt
```

Copia el archivo de variables de entorno y ajusta la contraseña si la cambiaste:

```bash
cp .env.example .env
```

Edita `.env` con tus datos reales:

```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=contable_db
DB_USER=contable_user
DB_PASSWORD=cambia_esta_clave
```

### 5. Levantar la API

Todavía dentro de `backend/` (con el entorno virtual activado):

```bash
uvicorn app:app --reload --port 8000
```

Si todo está bien, verás algo como `Uvicorn running on http://127.0.0.1:8000`.
Puedes probarlo abriendo en el navegador: http://localhost:8000/api/salud
Debe responder `{"estado":"ok","base_de_datos":"conectada"}`.

### 6. Abrir el frontend

Abre el archivo `frontend/index.html` directamente en tu navegador (doble clic,
o arrástralo a una pestaña). La app se conecta automáticamente a
`http://localhost:8000/api`.

> Si vas a servir el backend desde otra dirección (otro puerto, otra máquina en tu red,
> un servidor en la nube, etc.), abre `frontend/index.html` con un editor de texto y
> busca la línea:
> ```js
> const API_BASE = (window.CONTABLE_API_BASE) || 'http://localhost:8000/api';
> ```
> y cambia `http://localhost:8000/api` por la URL correspondiente.

A partir de aquí, cada compra, venta o asiento de apertura que registres se guarda
directamente en PostgreSQL. Si cierras el navegador o apagas la computadora, los datos
siguen ahí: al volver a abrir `index.html` (con el backend corriendo) se recargan solos.

### 7. Uso diario

Cada vez que quieras usar el sistema:
1. Activa el entorno virtual: `source backend/venv/bin/activate`
2. Levanta la API: `uvicorn app:app --reload --port 8000` (desde `backend/`)
3. Abre `frontend/index.html` en el navegador

---

## Funcionalidades incluidas

- **Registro de compras y ventas** con cálculo automático de IGV (18%) y generación
  de asientos contables (principal + destino a existencias / costo de ventas).
- **Retención del 12%**, aplicable únicamente a comprobantes tipo **Factura** (no a
  boletas). Al marcar la casilla, se calcula automáticamente y se registra en la
  cuenta *"1219 - Retenciones por Aplicar"*, separando el neto a cobrar.
- **Asientos de apertura**: en la pestaña "Libro Diario" puedes registrar los saldos
  iniciales del periodo con tantas líneas como necesites; el sistema valida que
  Debe = Haber antes de guardarlos, y las cuentas que uses (aunque no estén en el
  plan contable base) se incorporan automáticamente al Libro Mayor y la Hoja de
  Trabajo.
- **Libro Diario, Libro Mayor, Hoja de Trabajo y Estados Financieros**, generados
  automáticamente a partir de todos los movimientos.
- **Exportar/Importar respaldo en JSON**: sigue disponible como copia de seguridad
  adicional a la base de datos.

## Notas sobre la retención del 12%

Se calculó como el 12% del **total del comprobante** (base + IGV), tal como se pidió.
Si en tu caso la retención debe calcularse solo sobre la base imponible (sin IGV), o
usas una tasa distinta según el régimen aplicable, dímelo y ajusto la fórmula tanto en
el frontend (`calcVenta()`) como en el backend (`Venta.validar_retencion`).

## Problemas comunes

- **"No se pudo conectar a PostgreSQL"** → revisa que el servicio de PostgreSQL esté
  corriendo (`sudo systemctl status postgresql` en Linux) y que los datos en `.env`
  sean correctos.
- **La página no carga datos / aparece "Sin conexión al backend"** → confirma que
  `uvicorn` esté corriendo y que no haya un firewall bloqueando el puerto 8000.
- **Error de CORS en la consola del navegador** → el backend ya permite todos los
  orígenes (`allow_origins=["*"]`); si lo restringes en `app.py`, agrega el origen
  desde el que abres `index.html`.
