"""Agrupa las piezas de un diseño JG en bultos de expedición."""

from __future__ import annotations

from ..knowledge.jg_catalog import BULTOS, BULTOS_CONFIRMADOS, DENSIDAD_KG_M3, JG_MATERIALS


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


def agrupar_bultos(spec: dict) -> list[dict]:
    kind = spec.get("structure_kind", "cabinet")
    reglas = BULTOS.get(kind, [])
    parts = spec.get("parts", [])
    default_mat = spec.get("material")
    usados: set[str] = set()
    bultos = []
    for bid, nombre, roles in reglas:
        piezas = [p for p in parts if p["role"] in roles]
        if not piezas:
            continue
        usados.update(p["id"] for p in piezas)
        peso = sum(_peso_kg(p, default_mat) for p in piezas)
        bultos.append({
            "bulto": bid,
            "nombre": nombre,
            "piezas": [p["id"] for p in piezas],
            "num_piezas": len(piezas),
            "peso_estimado_kg": round(peso, 1),
            "confirmado": bid in BULTOS_CONFIRMADOS,
        })
    resto = [p for p in parts if p["id"] not in usados]
    if resto:
        bultos.append({"bulto": "otros", "nombre": "Otras piezas", "piezas": [p["id"] for p in resto],
                       "num_piezas": len(resto),
                       "peso_estimado_kg": round(sum(_peso_kg(p, default_mat) for p in resto), 1),
                       "confirmado": False})
    if spec.get("hardware"):
        bultos.append({"bulto": "herrajes", "nombre": "Bolsa de herrajes",
                       "piezas": [], "num_piezas": 0,
                       "herrajes": sum(h.get("qty", h.get("estimated_qty", 0)) for h in spec["hardware"]),
                       "peso_estimado_kg": None, "confirmado": False})
    for i, b in enumerate(bultos, 1):
        b["numero"] = i
    return bultos
