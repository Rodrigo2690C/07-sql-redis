"""
Capa de caché — Track DEVELOPER · Sección 7 (Redis).

Una sola interfaz (get / set / borrar) con dos implementaciones:
  - Con REDIS_URL configurado  → usa Redis real (Azure Cache for Redis en la nube).
  - Sin REDIS_URL              → caché en memoria con TTL (para que la demo corra ya).

La app no sabe cuál usa: solo pide get/set. Cambiar de memoria a Redis es cambiar
una variable de entorno, no el código (misma lección que DATABASE_URL en el Ej. 02).
"""
import os
import time

REDIS_URL = os.getenv("REDIS_URL")
USAR_REDIS = bool(REDIS_URL)

if USAR_REDIS:
    import redis
    _r = redis.from_url(REDIS_URL, decode_responses=True)
else:
    _mem: dict[str, tuple[str, float]] = {}  # clave -> (valor, epoch_expiracion)


def get(clave: str) -> str | None:
    if USAR_REDIS:
        return _r.get(clave)
    item = _mem.get(clave)
    if not item:
        return None
    valor, expira = item
    if time.time() > expira:          # TTL vencido → cache miss
        _mem.pop(clave, None)
        return None
    return valor


def set(clave: str, valor: str, ttl: int = 30) -> None:
    """Guarda con TTL. El TTL evita servir datos viejos (regla de oro del manual)."""
    if USAR_REDIS:
        _r.set(clave, valor, ex=ttl)
    else:
        _mem[clave] = (valor, time.time() + ttl)


def borrar(clave: str) -> None:
    """Invalidación explícita: se llama al actualizar el dato en SQL."""
    if USAR_REDIS:
        _r.delete(clave)
    else:
        _mem.pop(clave, None)


def modo() -> str:
    return "redis" if USAR_REDIS else "memoria"


def demo():
    """Self-check del TTL/get/set: `python cache.py`."""
    set("k", "v1", ttl=30)
    assert get("k") == "v1"
    borrar("k")
    assert get("k") is None
    # Prueba de TTL vencido. En memoria controlamos el reloj con ttl=0; con Redis real
    # el ex mínimo es 1s (y su TTL es feature propia ya probada), así que no lo forzamos.
    if not USAR_REDIS:
        set("k", "v2", ttl=0)         # expira de inmediato
        time.sleep(0.01)
        assert get("k") is None, "un TTL vencido debe ser cache miss"
    print(f"OK — caché ({modo()}): get/set/borrar y TTL funcionan.")


if __name__ == "__main__":
    demo()
