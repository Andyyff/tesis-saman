"""Dibuja una foto left con números y flechas que explican qué usa el modelo para medir (para el monitoreo).

    python -m algoritmos.left.explicar_foto_left FOTO.jpg salida.png

Solo OpenCV: sobre la foto alineada marca los puntos fijos, la rosca con sus hendiduras contadas, el tapón,
la pesa y el ángulo; a la derecha, la explicación de cada número.
"""
import os, sys
import cv2, numpy as np
from . import vision_left as V

RECORTE = (250, 700, 380, 1010)          # y0, y1, x0, x1: la zona de las varillas
ESCALA = 1.7
COL = {"a": (0, 140, 255), "b": (255, 120, 0)}   # BGR: naranja (A) y azul (B)
AMARILLO, BLANCO, NEGRO, VERDE = (0, 220, 255), (255, 255, 255), (30, 30, 30), (60, 170, 60)
PASOS = [
    ("1", "Puntos fijos de la maquina", "alinean la foto si la camara se movio"),
    ("2", "La rosca de la varilla", "se busca su patron repetido: una hendidura cada 10 mm"),
    ("3", "Tapon verde", "donde empieza la medicion"),
    ("4", "Pesa", "donde termina: se reconoce por color y porque tapa la barra"),
    ("5", "Distancia", "hendiduras contadas entre tapon y pesa x 10 mm"),
    ("6", "Angulo de la palanca", "en la perilla roja, entre la varilla y la ficha fija"),
]


def _p(x, y):
    y0, _, x0, _ = RECORTE
    return int((x - x0) * ESCALA), int((y - y0) * ESCALA)


def _numero(img, n, x, y, col):
    cv2.circle(img, (x, y), 15, col, -1); cv2.circle(img, (x, y), 15, BLANCO, 2)
    cv2.putText(img, n, (x - 7, y + 7), cv2.FONT_HERSHEY_SIMPLEX, 0.65, BLANCO, 2)


def explicar(ruta_foto, ruta_salida):
    aqui = os.path.dirname(os.path.abspath(__file__))
    lector = V.LectorLeft(os.path.join(aqui, "referencia_left.jpg"), np.load(os.path.join(aqui, "fondo_fijo.npy")))
    res = lector.leer(ruta_foto)
    img = cv2.imread(ruta_foto)
    alineada, diag = lector.reg.alinear(img)
    wb = V.balance_de_blancos(alineada)
    y0, y1, x0, x1 = RECORTE
    vis = cv2.resize(wb[y0:y1, x0:x1], None, fx=ESCALA, fy=ESCALA, interpolation=cv2.INTER_CUBIC)

    for b in V.detectar_anclas(wb):                                   # 1: puntos fijos
        if x0 <= b["x"] < x1 and y0 <= b["y"] < y1:
            c = _p(b["x"], b["y"]); cv2.circle(vis, c, 16, AMARILLO, 3); _numero(vis, "1", c[0] + 24, c[1] - 20, (0, 150, 190))

    for nombre in ("a", "b"):
        v = res["varillas"][nombre]
        if not (v["origen"] and v["pesa"] and v["paso_rosca_px"]):
            continue
        o, q = np.array(v["origen"]), np.array(v["pesa"]["centro"])
        u = (q - o) / np.linalg.norm(q - o)
        n = int(np.linalg.norm(q - o) / v["paso_rosca_px"])
        for k in range(n + 1):                                         # 2: hendiduras contadas
            t = o + u * k * v["paso_rosca_px"]
            perp = np.array([-u[1], u[0]]) * 7
            cv2.line(vis, _p(*(t - perp)), _p(*(t + perp)), BLANCO, 2)
        cv2.line(vis, _p(*o), _p(*q), COL[nombre], 2)
        cv2.drawMarker(vis, _p(*o), VERDE, cv2.MARKER_TILTED_CROSS, 34, 4)   # 3: tapón
        cv2.circle(vis, _p(*q), 28, COL[nombre], 4)                          # 4: pesa
        po, pq = _p(*o), _p(*q)
        _numero(vis, "3", po[0] - 10, po[1] - 34, VERDE)
        _numero(vis, "4", pq[0] + 10, pq[1] - 44, COL[nombre])
        medio = _p(*(o + (q - o) * 0.45))
        _numero(vis, "2", medio[0], medio[1] + 34, (90, 90, 90))
        etiqueta = f"{nombre.upper()}: {v['distancia_mm']:.0f} mm = {v['distancia_pasos']:.1f} hendiduras"
        cv2.putText(vis, etiqueta, (po[0] - 40, po[1] + 58), cv2.FONT_HERSHEY_SIMPLEX, 0.7, NEGRO, 5)
        cv2.putText(vis, etiqueta, (po[0] - 40, po[1] + 58), cv2.FONT_HERSHEY_SIMPLEX, 0.7, COL[nombre], 2)
        _numero(vis, "5", po[0] - 62, po[1] + 52, COL[nombre])

    a, H = res["angulo"], diag.get("H")                               # 6: ángulo
    if a.get("angulo_grados") is not None and H is not None:
        al = lambda p: cv2.perspectiveTransform(np.array([[p]], np.float64), np.array(H))[0, 0]
        per, tap, fic = al(a["perilla"]), al(a["tapon"]), al(a["ficha"])
        for extremo in (tap, fic):
            cv2.line(vis, _p(*per), _p(*extremo), (60, 200, 60), 2)
        cv2.circle(vis, _p(*per), 10, (40, 40, 230), -1)
        cv2.circle(vis, _p(*fic), 10, (200, 60, 200), -1)
        pp = _p(*per)
        cv2.putText(vis, f"{a['angulo_grados']:.1f} grados", (pp[0] - 150, pp[1] + 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, NEGRO, 5)
        cv2.putText(vis, f"{a['angulo_grados']:.1f} grados", (pp[0] - 150, pp[1] + 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (60, 200, 60), 2)
        _numero(vis, "6", pp[0] + 24, pp[1] + 26, (60, 160, 60))

    alto = vis.shape[0]
    panel = np.full((alto, 470, 3), 255, np.uint8)
    cv2.putText(panel, "Como mide el modelo left", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.85, NEGRO, 2)
    for k, (n, titulo, texto) in enumerate(PASOS):
        y = 95 + k * 105
        _numero(panel, n, 36, y, (90, 90, 90))
        cv2.putText(panel, titulo, (64, y + 6), cv2.FONT_HERSHEY_SIMPLEX, 0.7, NEGRO, 2)
        palabras, linea, yy = texto.split(), "", y + 36
        for w in palabras:                                             # corta el texto en renglones
            if len(linea + " " + w) > 38:
                cv2.putText(panel, linea, (64, yy), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (90, 90, 90), 1); linea, yy = w, yy + 24
            else:
                linea = (linea + " " + w).strip()
        cv2.putText(panel, linea, (64, yy), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (90, 90, 90), 1)
    cv2.putText(panel, os.path.basename(ruta_foto)[:36], (20, alto - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (120, 120, 120), 1)
    cv2.imwrite(ruta_salida, np.hstack([vis, panel]))
    return res


if __name__ == "__main__":
    explicar(sys.argv[1], sys.argv[2])
