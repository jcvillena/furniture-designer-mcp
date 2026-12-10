"""Asignación de códigos de artículo JDE a un diseño JG.

Los códigos se leen de ``data/jde_codes.json`` o del fichero que indique la
variable de entorno ``JG_JDE_CODES_FILE``. Lo que no esté en la tabla queda
como pendiente; el diseño no se inventa ningún código.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from ..knowledge.jg_catalog import JG_HARDWARE, JG_MATERIALS, JG_PART_MATERIALS, is_board_material
from ..knowledge.materials import MATERIALS
from .jg_cantos import edge_length_mm

_DEFAULT_FILE = Path(__file__).resolve().parent.parent / "data" / "jde_codes.json"


def codes_file() -> Path:
    env = os.environ.get("JG_JDE_CODES_FILE")
    return Path(env) if env else _DEFAULT_FILE


def load_codes() -> dict:
    path = codes_file()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        data = {}
    for k in ("productos", "bultos", "materiales", "perfiles", "herrajes"):
        data.setdefault(k, {})
    data["_fichero"] = str(path)
    return data


def _n(v: float) -> str:
    v = round(v, 1)
    return str(int(v)) if float(v).is_integer() else str(v)


def product_key(spec: dict) -> str | None:
    t = spec.get("furniture_type", "")
    m = spec.get("jg", {})
    d = spec.get("dimensions_cm", {})
    W, H, D = _n(d.get("width", 0)), _n(d.get("height", 0)), _n(d.get("depth", 0))
    if 72 <= d.get("height", 0) <= 75 and t == "jg_armario":
        H = "75"
    s = m.get("serie", "")
    ts = _n(spec.get("material_thickness_mm", 0))
    if t == "jg_armario":
        return f"ARM|{s}|{m.get('tipo')}|W{W}|H{H}|D{D}"
    if t == "jg_armario_metalico":
        return f"ARMMET|{s}|{m.get('tipo')}|W{W}|H{H}|D{D}"
    if t == "jg_cajonera":
        return f"CAJ|{s}|{m.get('base')}|{m.get('configuracion')}|W{W}|H{H}|D{D}"
    if t == "jg_mesa":
        return f"MESA|{s}|W{W}|D{D}|S{ts}"
    if t == "jg_bench":
        return f"BENCH|{s}|W{W}|D{D}|S{ts}"
    if t == "jg_mesa_reunion":
        return f"REUNION|{s}|W{W}|D{D}|H{H}|S{ts}"
    return None


def _resolve(entry, acab_e, acab_f):
    if not entry:
        return None
    code = entry.get("codigo") if isinstance(entry, dict) else entry
    if not code:
        return None
    if "{ACABADO_ESTRUCTURA}" in code:
        if not acab_e:
            return None
        code = code.replace("{ACABADO_ESTRUCTURA}", acab_e)
    if "{ACABADO_FRENTES}" in code:
        if not (acab_f or acab_e):
            return None
        code = code.replace("{ACABADO_FRENTES}", acab_f or acab_e)
    return code


def assign_codes(spec: dict, acabado_estructura: str | None = None,
                 acabado_frentes: str | None = None) -> dict:
    """Devuelve el bloque ``jde`` para el spec (no lo modifica)."""
    codes = load_codes()
    meta = spec.get("jg", {})
    pending: list[str] = []
    result: dict = {"fichero_codigos": codes["_fichero"],
                    "acabado_estructura": acabado_estructura, "acabado_frentes": acabado_frentes}

    # Producto completo
    pk = product_key(spec)
    prod = {"clave": pk, "estandar": meta.get("estandar", False), "codigo": None,
            # En JDE la medida va en el código de artículo; acabados y opciones
            # son segmentos del configurador.
            "segmentos": {k: v for k, v in (("acabado_estructura", acabado_estructura),
                                             ("acabado_frentes", acabado_frentes)) if v}}
    if meta.get("estandar"):
        prod["codigo"] = (_resolve(codes["productos"].get(pk), acabado_estructura, acabado_frentes)
                          or lp_codigo_producto(spec))
        if prod["codigo"] is None:
            pending.append(pk)
    else:
        prod["nota"] = ("Especial: el artículo lo genera la aplicación de especiales (tablas Z). "
                        "Se listan materiales, perfiles y herrajes para el escandallo.")
    result["producto"] = prod

    # Materiales de tablero / chapa (por material y espesor, en m²)
    mats: dict[str, dict] = {}
    for p in spec.get("parts", []):
        if p["role"].startswith("metal_"):
            continue
        mk = p.get("material", spec.get("material"))
        key = f"{mk}"
        area = p["width_mm"] * p["height_mm"] / 1e6
        g = mats.setdefault(key, {"clave": key, "nombre": (MATERIALS.get(mk) or JG_PART_MATERIALS.get(mk) or {}).get("name", mk),
                                  "piezas": 0, "m2": 0.0, "es_tablero": is_board_material(mk, MATERIALS)})
        g["piezas"] += 1
        g["m2"] = round(g["m2"] + area, 3)
    # Materiales, cantos y perfiles no forman parte de la estructura de
    # artículo: informativos para el escandallo, no cuentan como pendientes.
    for g in mats.values():
        g["codigo"] = _resolve(codes["materiales"].get(g["clave"]), acabado_estructura, acabado_frentes)
    # Cantos
    e2 = e04 = 0.0
    for p in spec.get("parts", []):
        for e in p.get("edge_banding", []) or []:
            e2 += edge_length_mm(p, e) / 1000
        for e in p.get("edge_banding_thin", []) or []:
            e04 += edge_length_mm(p, e) / 1000
    for key, m in (("canto_2mm", e2), ("canto_04mm", e04)):
        if m > 0:
            c = _resolve(codes["materiales"].get(key), acabado_estructura, acabado_frentes)
            mats[key] = {"clave": key, "nombre": key.replace("_", " "), "metros": round(m, 2), "codigo": c}
    result["materiales"] = list(mats.values())

    # Perfiles metálicos
    profs: dict[str, dict] = {}
    for p in spec.get("parts", []):
        if not p["role"].startswith("metal_"):
            continue
        key = f"{p.get('profile', '?')}"
        g = profs.setdefault(key, {"clave": key, "piezas": 0, "metros": 0.0})
        g["piezas"] += 1
        g["metros"] = round(g["metros"] + p.get("length_mm", max(p["width_mm"], p["height_mm"])) / 1000, 3)
    for g in profs.values():
        g["codigo"] = _resolve(codes["perfiles"].get(g["clave"]), acabado_estructura, None)
    result["perfiles"] = list(profs.values())

    # Herrajes
    hws: dict[str, dict] = {}
    for h in spec.get("hardware", []):
        k = h.get("type")
        q = h.get("qty", h.get("estimated_qty", 1))
        g = hws.setdefault(k, {"clave": k, "descripcion": JG_HARDWARE.get(k, k), "cantidad": 0})
        g["cantidad"] += q
    # Los herrajes no están en la estructura de artículo de JDE: no se
    # reclaman códigos; solo se usan si la tabla los trae.
    for g in hws.values():
        g["codigo"] = _resolve(codes["herrajes"].get(g["clave"]), acabado_estructura, acabado_frentes)
        g["en_jde"] = g["codigo"] is not None
    result["herrajes"] = list(hws.values())
    result["bultos"] = _bultos(spec, codes, acabado_estructura, acabado_frentes,
                               (spec.get("options") or {}).get("variantes_bultos") or {}, pending)

    result["pendientes"] = sorted(set(pending))
    # Formato de códigos JDE de bultos: <código base>/<acabado>[/<variante>]
    result["completo"] = not result["pendientes"]
    return result


def template() -> dict:
    """Plantilla con todas las claves conocidas para rellenar códigos."""
    from ..knowledge.jg_catalog import SERIES
    prods = {}
    for s in ("lp", "6040"):
        se = SERIES[s]
        for tipo in ("estantes", "puertas", "archivador", "mixto", "cristal"):
            for w in se["anchos_cm"]:
                if w == 45 and tipo not in ("estantes", "puertas"):
                    continue
                for h in se["alturas_cm"]:
                    prods[f"ARM|{s}|{tipo}|W{_n(w)}|H{_n(h)}|D45"] = {"codigo": "", "descripcion": ""}
    st = SERIES["steelo"]
    for tipo in ("estantes", "puertas", "mixto", "cajones"):
        for w in st["anchos_cm"]:
            for h in st["alturas_cm"]:
                prods[f"ARMMET|steelo|{tipo}|W{_n(w)}|H{_n(h)}|D45.4"] = {"codigo": "", "descripcion": ""}
    for conf in ("3C", "C+A", "2C+A", "4C", "1C"):
        prods[f"CAJ|cp|ruedas|{conf}|W42|H59|D56"] = {"codigo": "", "descripcion": ""}
    ap = SERIES["adapta_plus"]
    for serie in ("adapta_plus", "adapta_2_plus"):
        for w in ap["anchos_cm"]:
            for d in ap["profundidades_cm"]:
                for ts in (19, 30):
                    prods[f"MESA|{serie}|W{w}|D{d}|S{ts}"] = {"codigo": "", "descripcion": ""}
    mats = {k: {"codigo": "", "descripcion": v["name"]} for k, v in {**JG_MATERIALS, **JG_PART_MATERIALS}.items()}
    mats["canto_2mm"] = {"codigo": "", "descripcion": "Canto PVC/ABS 2 mm (por metro)"}
    mats["canto_04mm"] = {"codigo": "", "descripcion": "Canto PVC 0,4 mm (por metro)"}
    perfiles = {k: {"codigo": "", "descripcion": ""} for k in
                ("60x30x2", "45x45x2", "35x25x1,5", "45x10x1,2", "80x80x2", "80x60x2", "50x30x1,5", "600x600x10 chapa 2")}
    herrajes = {k: {"codigo": "", "descripcion": v} for k, v in JG_HARDWARE.items()}
    bultos = {}
    from ..knowledge.jg_catalog import BULTOS
    for k in list(prods):
        if not k.startswith("ARM|lp|"):
            continue
        _, serie, tipo, w, h, d = k.split("|")
        fake = {"furniture_type": "jg_armario", "jg": {"serie": serie},
                "dimensions_cm": {"width": float(w[1:]), "height": float(h[1:]), "depth": float(d[1:])}}
        roles = {"estantes": True, "puertas": tipo != "estantes"}
        for bid, _n2, _r in BULTOS["cabinet"]:
            if bid in ("divisiones", "frentes") or (bid == "puertas" and not roles["puertas"]):
                continue
            bultos[bulto_key(fake, bid)] = {"codigo": "", "descripcion": ""}
    return {"_formato_bultos": "codigo base sin acabado; el código final es <base>/<acabado>[/<variante>]",
            "productos": prods, "bultos": bultos, "materiales": mats, "perfiles": perfiles, "herrajes": herrajes}


def bulto_key(spec: dict, bulto: str) -> str:
    from ..knowledge.jg_catalog import BULTO_DIMS
    d = spec.get("dimensions_cm", {})
    vals = {"W": d.get("width", 0), "H": d.get("height", 0), "D": d.get("depth", 0)}
    if spec.get("furniture_type") == "jg_armario" and 72 <= vals["H"] <= 75:
        vals["H"] = 75
    serie = spec.get("jg", {}).get("serie", "")
    dims = "|".join(f"{k}{_n(vals[k])}" for k in BULTO_DIMS.get(bulto, ("W", "H", "D")))
    return f"BULTO|{serie}|{bulto}|{dims}"


def _codigo_bulto(base: str, acabado: str | None, variante: str | None) -> str:
    code = base
    if acabado:
        code += f"/{acabado.upper()}"
    if variante:
        code += f"/{variante.upper()}"
    return code


def _bultos(spec, codes, acab_e, acab_f, variantes, pending) -> list[dict]:
    """Bultos = artículos directos JDE: <código base>/<acabado>[/<variante>].

    p. ej. 3LP-JC200/B3, 3LP-PA.45/B3/ADB3 (como en JDE, en mayúsculas).
    """
    from ..knowledge.jg_catalog import BULTOS_ACABADO_FRENTES
    out = []
    for b in spec.get("bultos", []):
        if b["bulto"] == "herrajes":
            continue
        key = bulto_key(spec, b["bulto"])
        if b.get("modo") == "unidad" and b.get("medidas_mm"):
            m = b["medidas_mm"]
            serie = spec.get("jg", {}).get("serie", "")
            if b["bulto"] == "sobre":
                key = f"BULTO|{serie}|sobre|W{_n(m['ancho']/10)}|D{_n(m['alto']/10)}|S{_n(m['espesor'])}"
            elif b["bulto"] == "vigas":
                key = f"BULTO|{serie}|viga|L{_n(m['ancho']/10)}"
        entry = codes["bultos"].get(key)
        base = entry.get("codigo") if isinstance(entry, dict) else entry
        if not base:
            base = lp_codigo_base_bulto(spec, b)
        acab = (acab_f or acab_e) if b["bulto"] in BULTOS_ACABADO_FRENTES else acab_e
        var = variantes.get(b["bulto"]) or (entry.get("variante") if isinstance(entry, dict) else None)
        if b["bulto"] == "puertas" and not var:
            var = (spec.get("options") or {}).get("tirador")
        item = {"numero": b["numero"], "bulto": b["bulto"], "nombre": b["nombre"], "clave": key,
                "cantidad": b.get("cantidad", 1), "tercer_nivel": b.get("tercer_nivel", False),
                "codigo_base": base or None, "acabado": acab, "variante": var, "codigo": None}
        if base and acab:
            item["codigo"] = _codigo_bulto(base, acab, var)
        elif not base:
            pending.append(key)
            if not spec.get("jg", {}).get("estandar", True):
                item["nota"] = "Posible bulto especial (medida fuera de serie)"
        else:
            item["nota"] = "Falta el acabado"
        out.append(item)
    return out


# ---------------------------------------------------------------------------
# Códigos LP generados a partir de la nomenclatura de JDE (serie LMP).
# Fuente: JDE vía MCP jg-jde-pedidos (dic 2026). La letra del configurado
# (A/B/C/D) está deducida de los códigos existentes.
# ---------------------------------------------------------------------------
LP_ALTOS_COSTADO = {72, 145, 160, 200}
LP_LETRA_PUERTA = {200: "A", 160: "B", 145: "C"}


def _lp_h(spec) -> int:
    return int(round(spec["dimensions_cm"]["height"]))


def _lp_w45(spec) -> bool:
    return abs(spec["dimensions_cm"]["width"] - 45) < 1


def lp_codigo_producto(spec) -> str | None:
    meta = spec.get("jg", {})
    if meta.get("serie") != "lp" or not meta.get("estandar"):
        return None
    h = _lp_h(spec)
    tipo = meta.get("tipo")
    suf = ""
    if tipo == "puertas":
        suf = LP_LETRA_PUERTA.get(h, "D")
    elif tipo == "mixto":
        suf = "D"
    return f"LP-{h:03d}{'.45' if _lp_w45(spec) else ''}{suf}"


def lp_codigo_base_bulto(spec, bulto: dict) -> str | None:
    if spec.get("jg", {}).get("serie") != "lp":
        return None
    h, w45 = _lp_h(spec), _lp_w45(spec)
    b = bulto["bulto"]
    if b == "laterales":
        return f"3LP-JC{h:03d}" if h in LP_ALTOS_COSTADO else None
    if b == "sobre_bajo":
        return "3LP-JSB45" if w45 else ("3LP-JSB90" if abs(spec["dimensions_cm"]["width"] - 90) < 1 else None)
    if b == "trasera":
        return f"3LP-T{h:03d}{'.45' if w45 else ''}" if h in LP_ALTOS_COSTADO else None
    if b == "puertas":
        tipo = spec.get("jg", {}).get("tipo")
        letra = "D" if tipo == "mixto" or h < 100 else LP_LETRA_PUERTA.get(h)
        return f"3LP-P{letra}.45" if letra else None
    if b == "estantes":
        m = bulto.get("medidas_mm") or {}
        esp = m.get("espesor")
        if esp == 30:
            return "LP-E45.30.ML" if w45 else "LP-E90.30.ML"
        if esp == 19 and not w45:
            return "LP-EM"
    return None
