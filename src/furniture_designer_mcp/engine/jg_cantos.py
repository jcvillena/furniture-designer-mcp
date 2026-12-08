"""Cantos y medidas de corte de piezas JG.

Convención de cantos de cada pieza (sobre su dibujo width × height):
  top / bottom  → cantos que recorren el ancho (width); restan al alto (height)
  left / right  → cantos que recorren el alto (height); restan al ancho (width)
  front         → canto delantero: en piezas verticales con width = fondo
                  (lateral, división) recorre el alto; en horizontales
                  (estante, sobre, bajo) recorre el ancho.
"""

from __future__ import annotations

_VERTICAL_FRONT = {"side", "divider"}
CANTO_MM = {"edge_banding": 2.0, "edge_banding_thin": 0.4}


def edge_runs_along_width(p: dict, edge: str) -> bool:
    if edge in ("top", "bottom", "back_edge"):
        return True
    if edge in ("left", "right"):
        return False
    if edge == "front":
        return p.get("role") not in _VERTICAL_FRONT
    return True


def edge_length_mm(p: dict, edge: str) -> float:
    return p["width_mm"] if edge_runs_along_width(p, edge) else p["height_mm"]


def cantos(p: dict) -> list[dict]:
    out = []
    for field, mm in CANTO_MM.items():
        for e in p.get(field) or []:
            out.append({"lado": e, "espesor_mm": mm, "largo_mm": round(edge_length_mm(p, e), 1)})
    return out


def medida_corte(p: dict) -> dict:
    """Medida de corte = medida acabada − espesor de los cantos que la cruzan.

    No incluye sobremedida de canteadora ni de escuadrado (confirmar con
    Oficina Técnica si se aplica en la base de datos técnica).
    """
    w, h = p["width_mm"], p["height_mm"]
    for field, mm in CANTO_MM.items():
        for e in p.get(field) or []:
            if edge_runs_along_width(p, e):
                h -= mm
            else:
                w -= mm
    return {"ancho": round(w, 1), "alto": round(h, 1), "espesor": p["thickness_mm"]}
