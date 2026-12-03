"""Adaptador del modelo left (vision_left.py, v4) al contrato de algoritmos/__init__.py.

v4: además de la distancia, el color de cada pesa (azul, amarilla o roja) y con él su peso. Peso × distancia
(kg·cm) por varilla y total: es lo que define cuánto arroz entra en la máquina.
"""
import os
import numpy as np
from . import vision_left as V

VERSION = "left-v4"
VARIABLES = {"momento": {"unidad": "kg·cm", "nombre": "Peso × distancia total (A + B)", "rango": (0, 200), "salto_max": 10, "aislado": 5},
             "momento_a": {"unidad": "kg·cm", "nombre": "Peso × distancia A", "rango": (0, 200), "salto_max": 10, "aislado": 5},
             "momento_b": {"unidad": "kg·cm", "nombre": "Peso × distancia B", "rango": (0, 200), "salto_max": 10, "aislado": 5},
             "distancia_a": {"unidad": "mm", "nombre": "Distancia pesa A", "rango": (0, 200), "salto_max": 20, "aislado": 30},
             "distancia_b": {"unidad": "mm", "nombre": "Distancia pesa B", "rango": (0, 200), "salto_max": 20, "aislado": 30},
             "angulo": {"unidad": "°", "nombre": "Ángulo palanca", "rango": (0, 180), "salto_max": 10}}

_lector = None


def momento(m):
    """(kg·cm, estado, detalle) de una varilla: suma de peso × distancia de sus pesas."""
    if m["estado"] == "varilla_sin_pesa":
        return 0.0, "medida", "varilla sin pesa"
    if m["estado"] != "medida":
        return None, m["estado"], ""
    pesas = m.get("pesas") or []
    if not pesas or any(p["peso_g"] is None for p in pesas):
        colores = ", ".join(p["color"] for p in pesas) or "sin color"
        return None, "peso_desconocido", f"no se reconoce el color de la pesa ({colores})"
    total = sum(p["peso_g"] / 1000 * p["distancia_mm"] / 10 for p in pesas)
    detalle = " + ".join(f"{p['color']} {p['peso_g'] / 1000:.3f} kg × {p['distancia_mm'] / 10:.1f} cm" for p in pesas)
    return round(total, 2), "medida", detalle


def leer(rutas):
    global _lector
    if _lector is None:
        aqui = os.path.dirname(__file__)
        _lector = V.LectorLeft(os.path.join(aqui, "referencia_left.jpg"), np.load(os.path.join(aqui, "fondo_fijo.npy")))
    filas = []
    for ruta in map(str, rutas):
        archivo, s = os.path.basename(ruta), _lector.leer(ruta)
        if "error" in s:
            filas += [dict(archivo=archivo, variable=v, valor=None, estado="imagen_ilegible", detalle=s["error"])
                      for v in VARIABLES]
            continue
        por_barra = {}
        for barra in ("a", "b"):
            m = s["varillas"][barra]
            estado = {"varilla_sin_pesa": "sin_pesa"}.get(m["estado"], m["estado"])
            filas.append(dict(archivo=archivo, variable=f"distancia_{barra}", valor=m["distancia_mm"],
                              estado=estado, detalle=" | ".join(m["notas"])))
            por_barra[barra] = momento(m)
            filas.append(dict(archivo=archivo, variable=f"momento_{barra}", valor=por_barra[barra][0],
                              estado=por_barra[barra][1], detalle=por_barra[barra][2]))
        if all(v is not None for v, _, _ in por_barra.values()):
            filas.append(dict(archivo=archivo, variable="momento", valor=round(sum(v for v, _, _ in por_barra.values()), 2),
                              estado="medida", detalle=" | ".join(f"{b.upper()}: {d}" for b, (_, _, d) in por_barra.items())))
        else:
            malo = next(e for v, e, _ in por_barra.values() if v is None)
            filas.append(dict(archivo=archivo, variable="momento", valor=None, estado=malo,
                              detalle="falta el peso × distancia de una varilla"))
        a = s["angulo"]
        filas.append(dict(archivo=archivo, variable="angulo", valor=a["angulo_grados"],
                          estado="medida" if a["angulo_grados"] is not None else "angulo_no_medido",
                          detalle=" | ".join(a["notas"])))
    return filas
