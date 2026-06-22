"""
"Fuente de verdad" del ejercicio SQL + Redis — Track DEVELOPER · Sección 7.

Aquí usamos SQLite (stdlib) como BD para que la demo corra sin instalar nada.
La conexión a Azure SQL real ya se demostró en el Ejercicio 02 (DATABASE_URL).
Lo que importa en ESTE ejercicio es el patrón cache-aside, no el motor de BD.

`leer_producto` incluye un sleep que SIMULA una query costosa (joins, agregaciones).
Ese costo es justo lo que la caché Redis nos va a ahorrar.
"""
import os
import sqlite3
import time

DB_PATH = os.path.join(os.path.dirname(__file__), "tienda.db")
LATENCIA_QUERY_S = 0.5  # simula una consulta cara a la BD


def _conn():
    return sqlite3.connect(DB_PATH)


def init():
    c = _conn()
    c.execute("CREATE TABLE IF NOT EXISTS productos (id INTEGER PRIMARY KEY, nombre TEXT, precio REAL)")
    if not c.execute("SELECT 1 FROM productos LIMIT 1").fetchone():
        c.executemany(
            "INSERT INTO productos (id, nombre, precio) VALUES (?, ?, ?)",
            [(1, "Laptop", 3500.0), (2, "Mouse", 80.0), (3, "Teclado", 150.0)],
        )
        c.commit()
    c.close()


def leer_producto(pid: int, lento: bool = True) -> dict | None:
    """Lee un producto. `lento=True` simula el costo real de ir a la BD."""
    if lento:
        time.sleep(LATENCIA_QUERY_S)
    c = _conn()
    row = c.execute("SELECT id, nombre, precio FROM productos WHERE id = ?", (pid,)).fetchone()
    c.close()
    return {"id": row[0], "nombre": row[1], "precio": row[2]} if row else None


def actualizar_precio(pid: int, precio: float) -> bool:
    c = _conn()
    cur = c.execute("UPDATE productos SET precio = ? WHERE id = ?", (precio, pid))
    c.commit()
    ok = cur.rowcount > 0
    c.close()
    return ok
