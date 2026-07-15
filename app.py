"""
API del Sistema Contable (Libro Mayor & Diario)
------------------------------------------------
Expone endpoints REST para que el frontend (index.html) guarde y lea
compras, ventas y asientos de apertura desde una base de datos PostgreSQL.

Ejecutar:
    uvicorn app:app --reload --port 8000
"""
import os
import uuid
from datetime import date
from typing import List, Optional

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

load_dotenv()

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "contable_db"),
    "user": os.getenv("DB_USER", "contable_user"),
    "password": os.getenv("DB_PASSWORD", "cambia_esta_clave"),
}


def get_conn():
    try:
        return psycopg2.connect(cursor_factory=psycopg2.extras.RealDictCursor, **DB_CONFIG)
    except psycopg2.OperationalError as e:
        raise HTTPException(status_code=500, detail=f"No se pudo conectar a PostgreSQL: {e}")


app = FastAPI(title="API Sistema Contable", version="1.0.0")

# Permite que el frontend (abierto como archivo local o en otro puerto) llame a la API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Modelos
# ---------------------------------------------------------------------------
class Compra(BaseModel):
    id: Optional[str] = None
    fecha: date
    comprobante: str
    proveedor: str
    ruc: Optional[str] = ""
    descripcion: Optional[str] = ""
    base: float = Field(gt=0)
    igv: float
    total: float


class Venta(BaseModel):
    id: Optional[str] = None
    fecha: date
    tipo_comprobante: str = "Factura"
    comprobante: str
    cliente: str
    ruc: Optional[str] = ""
    descripcion: Optional[str] = ""
    base: float = Field(gt=0)
    igv: float
    total: float
    costo: float = 0
    retencion: float = 0

    def validar_retencion(self):
        if self.retencion > 0 and self.tipo_comprobante != "Factura":
            raise HTTPException(
                status_code=400,
                detail="La retención del 12% solo puede aplicarse a comprobantes tipo Factura.",
            )
        esperado = round(self.total * 0.12, 2)
        if self.retencion not in (0, esperado):
            raise HTTPException(
                status_code=400,
                detail=f"La retención debe ser 0 o el 12% del total ({esperado}).",
            )


class LineaAsiento(BaseModel):
    cuenta: str
    nombre: str
    naturaleza: str  # 'D' o 'H'
    debe: float = 0
    haber: float = 0


class AsientoInicial(BaseModel):
    id: Optional[str] = None
    fecha: date
    glosa: str
    lineas: List[LineaAsiento]

    def validar_cuadre(self):
        total_debe = round(sum(l.debe for l in self.lineas), 2)
        total_haber = round(sum(l.haber for l in self.lineas), 2)
        if len(self.lineas) < 2:
            raise HTTPException(status_code=400, detail="El asiento debe tener al menos dos líneas.")
        if abs(total_debe - total_haber) >= 0.01:
            raise HTTPException(
                status_code=400,
                detail=f"El asiento no cuadra: Debe={total_debe} Haber={total_haber}",
            )


# ---------------------------------------------------------------------------
# Compras
# ---------------------------------------------------------------------------
@app.get("/api/compras")
def listar_compras():
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM compras ORDER BY fecha, creado_en")
        return cur.fetchall()


@app.post("/api/compras")
def crear_compra(c: Compra):
    nuevo_id = c.id or str(uuid.uuid4())
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            """INSERT INTO compras (id, fecha, comprobante, proveedor, ruc, descripcion, base, igv, total)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
            (nuevo_id, c.fecha, c.comprobante, c.proveedor, c.ruc, c.descripcion, c.base, c.igv, c.total),
        )
        conn.commit()
        return cur.fetchone()


@app.delete("/api/compras/{compra_id}")
def eliminar_compra(compra_id: str):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM compras WHERE id = %s", (compra_id,))
        conn.commit()
        return {"eliminado": cur.rowcount > 0}


# ---------------------------------------------------------------------------
# Ventas
# ---------------------------------------------------------------------------
@app.get("/api/ventas")
def listar_ventas():
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM ventas ORDER BY fecha, creado_en")
        return cur.fetchall()


@app.post("/api/ventas")
def crear_venta(v: Venta):
    v.validar_retencion()
    nuevo_id = v.id or str(uuid.uuid4())
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            """INSERT INTO ventas (id, fecha, tipo_comprobante, comprobante, cliente, ruc,
                                    descripcion, base, igv, total, costo, retencion)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
            (nuevo_id, v.fecha, v.tipo_comprobante, v.comprobante, v.cliente, v.ruc,
             v.descripcion, v.base, v.igv, v.total, v.costo, v.retencion),
        )
        conn.commit()
        return cur.fetchone()


@app.delete("/api/ventas/{venta_id}")
def eliminar_venta(venta_id: str):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM ventas WHERE id = %s", (venta_id,))
        conn.commit()
        return {"eliminado": cur.rowcount > 0}


# ---------------------------------------------------------------------------
# Asientos de apertura
# ---------------------------------------------------------------------------
@app.get("/api/asientos-iniciales")
def listar_asientos_iniciales():
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM asientos_iniciales ORDER BY fecha, creado_en")
        asientos = cur.fetchall()
        for a in asientos:
            cur.execute("SELECT cuenta, nombre, naturaleza, debe, haber FROM asientos_iniciales_lineas WHERE asiento_id = %s ORDER BY id", (a["id"],))
            a["lineas"] = cur.fetchall()
        return asientos


@app.post("/api/asientos-iniciales")
def crear_asiento_inicial(a: AsientoInicial):
    a.validar_cuadre()
    nuevo_id = a.id or str(uuid.uuid4())
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO asientos_iniciales (id, fecha, glosa) VALUES (%s,%s,%s)",
            (nuevo_id, a.fecha, a.glosa),
        )
        for linea in a.lineas:
            cur.execute(
                """INSERT INTO asientos_iniciales_lineas (asiento_id, cuenta, nombre, naturaleza, debe, haber)
                   VALUES (%s,%s,%s,%s,%s,%s)""",
                (nuevo_id, linea.cuenta, linea.nombre, linea.naturaleza, linea.debe, linea.haber),
            )
        conn.commit()
        return {"id": nuevo_id, "fecha": a.fecha, "glosa": a.glosa, "lineas": [l.dict() for l in a.lineas]}


@app.delete("/api/asientos-iniciales/{asiento_id}")
def eliminar_asiento_inicial(asiento_id: str):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM asientos_iniciales WHERE id = %s", (asiento_id,))
        conn.commit()
        return {"eliminado": cur.rowcount > 0}


# ---------------------------------------------------------------------------
# Salud de la API
# ---------------------------------------------------------------------------
@app.get("/api/salud")
def salud():
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT 1")
        return {"estado": "ok", "base_de_datos": "conectada"}
