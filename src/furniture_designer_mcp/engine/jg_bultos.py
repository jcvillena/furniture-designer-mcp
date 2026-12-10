"""Agrupa las piezas de un diseño JG en bultos de expedición."""

from __future__ import annotations

from ..knowledge.jg_catalog import BULTOS, BULTOS_CONFIRMADOS, BULTO_MODO, BULTO_MODO_POR_BULTO, DENSIDAD_KG_M3, JG_MATERIALS


def _peso_kg(p: dict, default_mat: str) -> float:
    mat = p.get("material", default_mat)
    if p["role"].startswith("metal_"):
        # Tubo/chapa: aproximación por perímetro × espesor nominal
        prof = p.get("profile", "")
        try:
            a, b, e = (float(x.replace(",", ".")) for x in prof.split()[0].split("x"))
        except ValueError:
            return 0.0
        L = p.get("length_mm", max(p["width_mm"], p["height_mm"]))
        if "chapa" in prof:  # placa: a×b×espesor de chapa
            e2 = float(prof.split("chapa")[1].strip().replace(",", "."))
            return a * b * e2 * 7.85e-6
        return 2 * (a + b) * e * L * 7.85e-6
    dens = JG_MATERIALS.get(mat, {}).get("density_kg_m3") or DENSIDAD_KG_M3.get(mat)
    if dens is None:
        return 0.0
    if mat == "jg_chapa_08":
        dens = 7850
    return p["width_mm"] * p["height_mm"] * p["thickness_mm"] * dens * 1e-9


def _unidades(piezas: list[dict], bid: str) -> list[list[dict]]:
    """Separa las piezas de un bulto 'unidad' en elementos físicos.

    Patas: columnas + horizontales + base de una misma pata (mismo prefijo
    'pata_izq', 'columna_1'…) forman un conjunto soldado = 1 bulto.
    """
    if bid != "patas":
        return [[p] for p in piezas]
    grupos: dict[str, list[dict]] = {}
    for p in piezas:
        pref = p["id"]
        for sep in ("_columna", "_horizontal", "_base", "_soporte"):
            if sep in pref:
                pref = pref.split(sep)[0]
                break
        grupos.setdefault(pref, []).append(p)
    return list(grupos.values())


def _es_intermedia(unidad: list[dict]) -> bool:
    return any("intermedia" in p["id"] or "_int_" in p["id"] for p in unidad)


def _firma(unidad: list[dict]) -> tuple:
    return tuple(sorted((p["role"], p["width_mm"], p["height_mm"], p["thickness_mm"], p.get("profile", ""))
                        for p in unidad))


def agrupar_bultos(spec: dict) -> list[dict]:
    """Bultos de expedición.

    Armarios/cajoneras ("juego"): un bulto agrupa varias piezas y en JDE tiene
    tercer nivel (F3002). Mesas ("unidad"): cada sobre, pata o viga es un
    bulto; las unidades iguales se suman en 'cantidad'. Un bulto de una sola
    pieza nunca tiene tercer nivel: el bulto es la pieza.
    """
    kind = spec.get("structure_kind", "cabinet")
    reglas = BULTOS.get(kind, [])
    modo = BULTO_MODO.get(kind, "juego")
    parts = spec.get("parts", [])
    default_mat = spec.get("material")
    usados: set[str] = set()
    bultos = []
    for bid, nombre, roles in reglas:
        piezas = [p for p in parts if p["role"] in roles]
        if not piezas:
            continue
        usados.update(p["id"] for p in piezas)
        modo_b = BULTO_MODO_POR_BULTO.get(bid, modo) if kind == "cabinet" else modo
        if modo_b == "juego":
            bultos.append({
                "bulto": bid, "nombre": nombre, "modo": "juego", "cantidad": 1,
                "piezas": [p["id"] for p in piezas], "num_piezas": len(piezas),
                "tercer_nivel": len(piezas) > 1,
                "peso_estimado_kg": round(sum(_peso_kg(p, default_mat) for p in piezas), 1),
                "confirmado": bid in BULTOS_CONFIRMADOS,
            })
            continue
        unidades = _unidades(piezas, bid)
        if bid == "patas" and len(unidades) >= 2:
            # Las 2 patas de extremo van cerradas en un único bulto (código de
            # stock); las intermedias, si las hay, como bultos aparte.
            ext = [u for u in unidades if not _es_intermedia(u)][:2] or unidades[:2]
            ids = [p["id"] for u in ext for p in u]
            bultos.append({
                "bulto": "patas", "nombre": "Juego de patas (2 patas cerradas)", "modo": "juego",
                "cantidad": 1, "piezas": ids, "num_piezas": len(ids), "patas": len(ext),
                "tercer_nivel": False,
                "peso_estimado_kg": round(sum(_peso_kg(p, default_mat) for u in ext for p in u), 1),
                "confirmado": True,
            })
            unidades = [u for u in unidades if u not in ext]
            if not unidades:
                continue
            bid, nombre = "patas_intermedias", "Pata intermedia"
        # modo unidad: agrupar unidades idénticas
        por_firma: dict[tuple, list[list[dict]]] = {}
        for u in unidades:
            por_firma.setdefault(_firma(u), []).append(u)
        variantes = list(por_firma.values())
        for k, us in enumerate(variantes):
            u0 = us[0]
            suf = f" ({k+1})" if len(variantes) > 1 else ""
            bultos.append({
                "bulto": bid, "nombre": nombre + suf, "modo": "unidad", "cantidad": len(us),
                "piezas": [p["id"] for u in us for p in u], "num_piezas": sum(len(u) for u in us),
                "piezas_por_unidad": len(u0),
                "tercer_nivel": False,
                "medidas_mm": {"ancho": u0[0]["width_mm"], "alto": u0[0]["height_mm"],
                               "espesor": u0[0]["thickness_mm"]} if len(u0) == 1 else None,
                "peso_estimado_kg": round(sum(_peso_kg(p, default_mat) for p in u0), 1),
                "peso_unitario": True,
                "confirmado": bid in BULTOS_CONFIRMADOS,
            })
    resto = [p for p in parts if p["id"] not in usados]
    if resto:
        bultos.append({"bulto": "otros", "nombre": "Otras piezas", "modo": modo, "cantidad": 1,
                       "piezas": [p["id"] for p in resto], "num_piezas": len(resto),
                       "tercer_nivel": len(resto) > 1,
                       "peso_estimado_kg": round(sum(_peso_kg(p, default_mat) for p in resto), 1),
                       "confirmado": False})
    if spec.get("hardware"):
        bultos.append({"bulto": "herrajes", "nombre": "Bolsa de herrajes", "modo": "juego", "cantidad": 1,
                       "piezas": [], "num_piezas": 0, "tercer_nivel": False,
                       "herrajes": sum(h.get("qty", h.get("estimated_qty", 0)) for h in spec["hardware"]),
                       "peso_estimado_kg": None, "confirmado": False})
    for i, b in enumerate(bultos, 1):
        b["numero"] = i
    return bultos
