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
    """Medida de corte de la pieza.

    En JG la medida de corte es la medida real (acabada): la canteadora
    fresa el ancho del canto antes de aplicarlo, así que la pieza no se
    corta más pequeña para compensar los cantos.
    """
    return {"ancho": p["width_mm"], "alto": p["height_mm"], "espesor": p["thickness_mm"]}
