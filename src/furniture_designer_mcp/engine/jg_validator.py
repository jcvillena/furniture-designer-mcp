"""Validación estructural y de producto para los tipos JG (jg_*)."""

from __future__ import annotations

from ..knowledge.materials import MATERIALS


def validate_jg(spec: dict) -> dict:
    errors: list[dict] = []
    warnings: list[dict] = []
    parts = spec.get("parts", [])
    meta = spec.get("jg", {})
    ftype = spec.get("furniture_type", "")
    dims = spec.get("dimensions_mm", {})
    W, H, D = dims.get("width", 0), dims.get("height", 0), dims.get("depth", 0)
    roles = {p["role"] for p in parts}

    def err(rule, msg, fix):
        errors.append({"rule": rule, "message": msg, "fix": fix})

    def warn(rule, msg, fix):
        warnings.append({"rule": rule, "message": msg, "fix": fix})

    kind = spec.get("structure_kind", meta.get("structure_kind"))

    if kind == "cabinet":
        if "back" not in roles:
            err("back_panel_required", "Falta la trasera: el cuerpo no queda escuadrado.",
                "Añadir trasera embutida.")
        # Vano de estantes según material de cada estante
        for p in parts:
            if p["role"] != "shelf":
                continue
            mk = p.get("material", spec.get("material"))
            span = MATERIALS.get(mk, {}).get("max_span_no_support_cm")
            if span is None:
                span = 100  # estantes metálicos JG: hasta ancho 100
            if p["width_mm"] / 10 > span:
                err("max_span_check",
                    f"Estante '{p['id']}' de {p['width_mm']/10:.1f} cm supera el vano de {span} cm.",
                    "Añadir división vertical (num_cuerpos) o estante de 30 mm.")
        if H > 1600 and W < 600:
            warn("tall_narrow", f"Armario de {H/10:g} cm de alto y {W/10:g} cm de ancho: riesgo de vuelco.",
                 "Fijar a pared o unir al armario contiguo.")
        if ftype == "jg_cajonera":
            util = meta.get("archivo_altura_util_mm")
            if util is not None and util < 260:
                err("file_drawer_height",
                    f"Archivo con {util:.0f} mm de altura útil: no caben carpetas colgantes (mín. 260).",
                    "Aumentar altura del frente de archivo o quitar un cajón.")
            if meta.get("base") == "ruedas" and H > 650:
                warn("pedestal_under_desk",
                     f"Cajonera con ruedas de {H/10:g} cm: comprobar que pasa bajo la viga de la mesa (≈60 cm libres).",
                     "Usar 59 cm o versión pedestal.")
            if meta.get("guia_mm", 999) < 300:
                warn("short_slides", "Guías de menos de 300 mm: fondo útil de cajón reducido.", "Revisar fondo.")

    if kind == "table":
        legs = [p for p in parts if p["role"] == "metal_leg"]
        beams = [p for p in parts if p["role"] == "metal_beam"]
        tops = [p for p in parts if p["role"] == "top_panel"]
        if not legs:
            err("table_legs", "Mesa sin columnas/patas.", "Añadir estructura.")
        for b in beams:
            if b["width_mm"] > 1950:
                err("beam_span",
                    f"Viga '{b['id']}' de {b['width_mm']:.0f} mm sin apoyo intermedio (máx. ≈1950).",
                    "Añadir pata intermedia (tramo_max_mm).")
        for tp in tops:
            if tp["thickness_mm"] < 25 and max(tp["width_mm"], tp["height_mm"]) > 2000:
                warn("top_thickness",
                     f"Sobre '{tp['id']}' de 19 mm y {max(tp['width_mm'], tp['height_mm']):.0f} mm de largo: riesgo de flecha.",
                     "Usar sobre de 30 mm o partir el sobre.")
            if tp["width_mm"] > 2800 or tp["height_mm"] > 2070:
                warn("top_board_size",
                     f"Sobre '{tp['id']}' {tp['width_mm']:.0f}×{tp['height_mm']:.0f} mm: comprobar formato de tablero disponible.",
                     "Partir el sobre o confirmar tablero de gran formato.")
        hs = meta.get("altura_estructura_mm")
        if hs is not None and ftype in ("jg_mesa", "jg_bench"):
            if hs - 25 < 620:
                err("leg_clearance", f"Altura libre bajo viga {hs - 25:.0f} mm < 620 mm (EN 527-1).",
                    "Aumentar altura de estructura.")
        vol = meta.get("voladizo_max_mm")
        if vol is not None and vol > 500:
            warn("overhang", f"Voladizo de {vol:.0f} mm desde la base de la columna.",
                 "Añadir columna o reducir largo.")

    if not meta.get("estandar", True):
        warn("especial", "Fuera de serie: " + "; ".join(meta.get("motivos_especial", [])),
             "Cotizar como especial en Oficina Técnica.")
    for s in meta.get("supuestos", []):
        warn("supuesto", s, "Validar con Oficina Técnica.")

    return {
        "status": "fail" if errors else "pass",
        "errors": errors,
        "warnings": warnings,
        "rules_checked": "reglas JG",
        "summary": (f"{'✗' if errors else '✓'} {len(errors)} errores, {len(warnings)} advertencias. "
                    f"{'Corregir errores antes de fabricar.' if errors else 'Estructura correcta.'}"),
    }
