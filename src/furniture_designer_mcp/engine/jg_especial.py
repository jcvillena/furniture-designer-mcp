"""Especiales: comparación con el producto origen (de serie).

Reproduce lo que hace la aplicación de especiales: se parte del despiece de un
producto origen (plantilla), se cambian bultos y piezas, se crea un código
nuevo y se ponen medidas de corte y cantos. Este módulo calcula el origen más
cercano y el delta bulto a bulto y pieza a pieza.
"""

from __future__ import annotations

from ..knowledge.jg_catalog import SERIES
from .jg_cantos import cantos, medida_corte


def _closest(value: float, options: list[float]) -> float:
    return min(options, key=lambda o: (abs(o - value), -o))


def origen_mas_cercano(spec: dict) -> dict | None:
    """Medidas (cm) del producto de serie más parecido, o None si no hay gama."""
    t = spec["furniture_type"]
    d = spec["dimensions_cm"]
    meta = spec.get("jg", {})
    W, H, D = d["width"], d["height"], d["depth"]
    if t == "jg_armario":
        s = SERIES.get(meta.get("serie"), SERIES["lp"])
        anchos = [a for a in s["anchos_cm"] if a != 45 or meta.get("tipo") in ("estantes", "puertas")]
        h = _closest(H, s["alturas_cm"])
        return {"width": _closest(W, anchos), "height": h, "depth": s.get("profundidad_cm", 45)}
    if t == "jg_armario_metalico":
        s = SERIES.get(meta.get("serie"), SERIES["steelo"])
        if not s.get("anchos_cm"):
            s = SERIES["steelo"]
        return {"width": _closest(W, s["anchos_cm"]), "height": _closest(H, s["alturas_cm"]),
                "depth": s.get("profundidad_cm", 45.4)}
    if t == "jg_cajonera":
        s = SERIES["cp"]
        h = _closest(H, s["alturas_cm"]) if meta.get("base") == "ruedas" else H
        return {"width": _closest(W, s["anchos_cm"]), "height": h, "depth": _closest(D, s["profundidades_cm"])}
    if t == "jg_mesa":
        s = SERIES["adapta_plus"]
        return {"width": _closest(W, s["anchos_cm"]), "height": _closest(H, [74, 75]),
                "depth": _closest(D, s["profundidades_cm"])}
    return None


def _firma(p: dict) -> tuple:
    return (p["role"], p["width_mm"], p["height_mm"], p["thickness_mm"], p.get("material"),
            tuple(sorted(p.get("edge_banding") or [])), tuple(sorted(p.get("edge_banding_thin") or [])),
            p.get("profile"))


def _pieza(p: dict, estado: str, origen: dict | None = None) -> dict:
    out = {
        "id": p["id"], "rol": p["role"], "estado": estado,
        "medida_acabada_mm": {"ancho": p["width_mm"], "alto": p["height_mm"], "espesor": p["thickness_mm"]},
        "material": p.get("material"),
    }
    if p.get("profile"):
        out["perfil"] = p["profile"]
        out["largo_mm"] = p.get("length_mm")
    else:
        out["medida_corte_mm"] = medida_corte(p)
        out["cantos"] = cantos(p)
    if origen is not None:
        out["origen"] = {"id": origen["id"],
                         "medida_acabada_mm": {"ancho": origen["width_mm"], "alto": origen["height_mm"],
                                               "espesor": origen["thickness_mm"]}}
        if not origen.get("profile"):
            out["origen"]["medida_corte_mm"] = medida_corte(origen)
    return out


def _diff_piezas(nuevas: list[dict], viejas: list[dict]) -> list[dict]:
    pend = list(viejas)
    res = []
    sin_par = []
    for p in nuevas:
        f = _firma(p)
        m = next((o for o in pend if _firma(o) == f), None)
        if m is not None:
            pend.remove(m)
            res.append(_pieza(p, "igual", m))
        else:
            sin_par.append(p)
    for p in sin_par:
        m = next((o for o in pend if o["role"] == p["role"]), None)
        if m is not None:
            pend.remove(m)
            res.append(_pieza(p, "modificada", m))
        else:
            res.append(_pieza(p, "nueva"))
    for o in pend:
        x = _pieza(o, "eliminada")
        res.append(x)
    return res


def comparar(especial: dict, origen: dict) -> dict:
    """Delta del especial respecto al origen, por bultos y piezas."""
    pe = {p["id"]: p for p in especial["parts"]}
    po = {p["id"]: p for p in origen["parts"]}
    bo = {b["bulto"]: b for b in origen.get("bultos", []) if b["bulto"] != "herrajes"}
    bultos = []
    vistos = set()
    for b in especial.get("bultos", []):
        if b["bulto"] == "herrajes":
            continue
        ob = bo.get(b["bulto"])
        vistos.add(b["bulto"])
        nuevas = [pe[i] for i in b["piezas"]]
        viejas = [po[i] for i in ob["piezas"]] if ob else []
        piezas = _diff_piezas(nuevas, viejas)
        cambia = any(x["estado"] != "igual" for x in piezas) or (ob and ob.get("cantidad") != b.get("cantidad"))
        if ob is None:
            estado, accion = "nuevo", "Crear bulto nuevo (no existe en el origen)"
        elif not cambia:
            estado, accion = "igual", "Reutilizar el bulto del origen (mismo código)"
        else:
            estado, accion = "modificado", "Nuevo código de bulto: cambiar las piezas marcadas"
        bultos.append({
            "bulto": b["bulto"], "nombre": b["nombre"], "estado": estado, "accion": accion,
            "cantidad": b.get("cantidad", 1),
            "cantidad_origen": ob.get("cantidad") if ob else None,
            "tercer_nivel": b.get("tercer_nivel", False),
            "piezas": piezas,
        })
    for bid, ob in bo.items():
        if bid not in vistos:
            bultos.append({"bulto": bid, "nombre": ob["nombre"], "estado": "eliminado",
                           "accion": "Quitar el bulto del despiece copiado",
                           "piezas": [_pieza(po[i], "eliminada") for i in ob["piezas"]]})

    def hw(spec):
        acc: dict[str, float] = {}
        for h in spec.get("hardware", []):
            acc[h["type"]] = acc.get(h["type"], 0) + h.get("qty", h.get("estimated_qty", 0))
        return acc
    he, ho = hw(especial), hw(origen)
    herrajes = [{"tipo": k, "origen": ho.get(k, 0), "especial": he.get(k, 0),
                 "diferencia": he.get(k, 0) - ho.get(k, 0)}
                for k in sorted(set(he) | set(ho)) if he.get(k, 0) != ho.get(k, 0)]

    resumen = {e: sum(1 for b in bultos if b["estado"] == e)
               for e in ("igual", "modificado", "nuevo", "eliminado")}
    return {
        "origen": {"furniture_type": origen["furniture_type"], "dimensions_cm": origen["dimensions_cm"],
                   "clave_jde": (origen.get("jde") or {}).get("producto", {}).get("clave"),
                   "codigo_jde": (origen.get("jde") or {}).get("producto", {}).get("codigo")},
        "especial": {"dimensions_cm": especial["dimensions_cm"],
                     "motivos": especial.get("jg", {}).get("motivos_especial", [])},
        "resumen_bultos": resumen,
        "bultos": bultos,
        "herrajes_cambian": herrajes,
        "nota_corte": "Medida de corte = acabada − cantos (2 / 0,4 mm). Sin sobremedida de canteadora (confirmar).",
    }
