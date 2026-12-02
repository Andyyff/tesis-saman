"""Adaptador del modelo amp (amp_v11.py, V11) al contrato de algoritmos/__init__.py.

V11 = V10 sin reentrenar + regla física del punto decimal (Latitud): si el primer dígito no es 1, el formato es
XX.XX; si es 1, el detector visual elige entre XX.XX y XXX.X. La V10 del entregable sigue en modelos/3-modelo-amp/.
"""
import math
import os
import warnings
from .amp_v11 import AMPV11

# El bundle de V11 dispara un aviso de scikit-learn en cada foto (inofensivo): no llenar el registro del flujo.
warnings.filterwarnings("ignore", message=".*sklearn.utils.parallel.delayed.*")

VERSION = "amp-v11"
VARIABLES = {f"f{i}": {"unidad": "A", "nombre": f"Amperaje F{i}", "rango": (0, 200),
                       "salto_max": 30, "nexlab": f"amp_f{i}"} for i in (1, 2, 3)}

_modelo = None


def leer(rutas):
    global _modelo
    if _modelo is None:
        _modelo = AMPV11()
    filas = []
    for ruta in map(str, rutas):
        for r in _modelo.predict_image(ruta):
            medida = not math.isnan(r["value"])
            detalle = r["rule"] or ""
            if medida and r.get("decimal_rule_applied"):
                detalle = (detalle + " | " if detalle else "") + "punto decimal corregido por la regla del display"
            filas.append({"archivo": os.path.basename(ruta), "variable": r["phase"].lower(),
                          "valor": r["value"] if medida else None,
                          "estado": "medida" if medida else r["status"].lower(), "detalle": detalle})
    return filas
