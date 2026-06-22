"""
API con cache-aside — Track DEVELOPER · Sección 7 (Azure SQL + Redis).

Patrón cache-aside (el más usado, del manual):
  1) La app busca en Redis (caché).
  2) Si NO está (cache miss) → va a SQL, guarda el resultado en Redis y lo devuelve.
  3) Si SÍ está (cache hit) → lo devuelve directo, sin tocar SQL.

Cada respuesta dice de dónde vino (`origen`) y cuánto tardó (`ms`), para que en la
demo se VEA el ahorro: la primera lectura es lenta (SQL), las siguientes son instantáneas.

Arrancar:  uvicorn main:app --reload   →   http://localhost:8000/docs
"""
import json
import time

from fastapi import FastAPI, HTTPException

import db
import cache

db.init()
app = FastAPI(title="API cache-aside (SQL + Redis) — Capacitación", version="1.0.0")

TTL_SEGUNDOS = 30


@app.get("/health")
def health():
    return {"status": "ok", "cache": cache.modo()}


@app.get("/productos/{pid}", tags=["cache-aside"])
def obtener_producto(pid: int):
    t0 = time.perf_counter()
    clave = f"producto:{pid}"

    cacheado = cache.get(clave)
    if cacheado is not None:                       # CACHE HIT
        ms = round((time.perf_counter() - t0) * 1000, 1)
        return {"origen": "cache", "ms": ms, "producto": json.loads(cacheado)}

    producto = db.leer_producto(pid)               # CACHE MISS → SQL (lento)
    if not producto:
        raise HTTPException(404, "Producto no encontrado")
    cache.set(clave, json.dumps(producto), ttl=TTL_SEGUNDOS)
    ms = round((time.perf_counter() - t0) * 1000, 1)
    return {"origen": "db", "ms": ms, "producto": producto}


@app.put("/productos/{pid}", tags=["cache-aside"])
def actualizar_producto(pid: int, precio: float):
    """Actualiza el precio en SQL e INVALIDA la caché (si no, serviría el dato viejo)."""
    if not db.actualizar_precio(pid, precio):
        raise HTTPException(404, "Producto no encontrado")
    cache.borrar(f"producto:{pid}")
    return {"mensaje": f"Precio actualizado a {precio}. Caché invalidada.", "id": pid}
