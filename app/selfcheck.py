"""
Demuestra el cache-aside SIN servidor: `python selfcheck.py`.
Mide el miss (lento, va a SQL) vs. el hit (rápido, va a caché) y la invalidación.
"""
import json
import time

import db
import cache

db.init()


def leer(pid: int):
    t0 = time.perf_counter()
    clave = f"producto:{pid}"
    valor = cache.get(clave)
    if valor is None:
        prod = db.leer_producto(pid)
        cache.set(clave, json.dumps(prod), ttl=30)
        origen = "db"
    else:
        origen = "cache"
    return origen, (time.perf_counter() - t0) * 1000


o1, ms1 = leer(1)          # primera vez: miss → SQL (lento)
o2, ms2 = leer(1)          # segunda vez: hit → caché (rápido)
assert o1 == "db" and o2 == "cache", (o1, o2)
assert ms2 < ms1, "el hit de caché debe ser más rápido que el miss"

db.actualizar_precio(1, 9999.0)
cache.borrar("producto:1")   # invalidación al actualizar
o3, _ = leer(1)
assert o3 == "db", "tras invalidar, debe volver a leer de SQL"

print(f"OK - cache-aside ({cache.modo()}): "
      f"miss {ms1:.0f}ms (SQL) -> hit {ms2:.1f}ms (cache) -> tras update: {o3}")
