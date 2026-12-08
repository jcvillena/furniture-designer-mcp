"""Bill of Materials (BOM) generator for furniture specs."""

from __future__ import annotations


def generate_bom(spec: dict) -> dict:
    """Generate a Bill of Materials from a furniture spec.

    Returns:
        Dict with: panels (cut list), hardware, edge_banding, summary.
    """
    parts = spec.get("parts", [])
    hardware_list = spec.get("hardware", [])
    material = spec.get("material", "melamine_16")
    t = spec.get("material_thickness_mm", 16)

    # --- Panels ---
    panels = []
    back_panels = []

    if str(spec.get("furniture_type", "")).startswith("jg_"):
        return _generate_jg_bom(spec)

    for p in parts:
        entry = {
            "id": p["id"],
            "role": p["role"],
            "width_mm": p["width_mm"],
            "height_mm": p["height_mm"],
            "thickness_mm": p["thickness_mm"],
            "material": "mdf_3" if p["role"] in ("back", "drawer_bottom") else material,
            "edge_banding": p.get("edge_banding", []),
            "qty": 1,
        }
        if p["role"] in ("back", "drawer_bottom"):
            back_panels.append(entry)
        else:
            panels.append(entry)

    # Group identical panels
    grouped_panels = _group_identical(panels)
    grouped_backs = _group_identical(back_panels)

    # --- Edge banding ---
    total_edge_m = 0
    edge_details = []
    for p in panels:
        edges = p.get("edge_banding", [])
        for edge in edges:
            if edge in ("top", "bottom", "front", "back_edge"):
                length = p["width_mm"]
            else:  # left, right
                length = p["height_mm"]
            total_edge_m += length / 1000
            edge_details.append({
                "panel": p["id"],
                "edge": edge,
                "length_mm": length,
            })

    # --- Summary ---
    total_panels = sum(g["qty"] for g in grouped_panels)
    total_back_panels = sum(g["qty"] for g in grouped_backs)

    summary = {
        "total_structural_panels": total_panels,
        "total_back_panels": total_back_panels,
        "total_pieces": total_panels + total_back_panels,
        "structural_material": material,
        "structural_thickness_mm": t,
        "edge_banding_total_meters": round(total_edge_m, 2),
        "hardware_items": len(hardware_list),
    }

    return {
        "panels": grouped_panels,
        "back_panels": grouped_backs,
        "hardware": hardware_list,
        "edge_banding": {
            "total_meters": round(total_edge_m, 2),
            "details": edge_details,
        },
        "summary": summary,
    }


def _group_identical(panels: list[dict]) -> list[dict]:
    """Group panels with identical dimensions."""
    groups: dict[str, dict] = {}
    for p in panels:
        key = f"{p['width_mm']}x{p['height_mm']}x{p['thickness_mm']}"
        if key in groups:
            groups[key]["qty"] += 1
            groups[key]["ids"].append(p["id"])
        else:
            groups[key] = {
                **p,
                "qty": 1,
                "ids": [p["id"]],
            }
    return list(groups.values())


def _edge_len(p: dict, edge: str) -> float:
    if edge in ("top", "bottom", "front", "back_edge"):
        return p["width_mm"]
    return p["height_mm"]


def _edge_len_jg(p: dict, edge: str) -> float:
    from .jg_cantos import edge_length_mm
    return edge_length_mm(p, edge)


def _generate_jg_bom(spec: dict) -> dict:
    """BOM para tipos JG: material por pieza, perfiles metálicos y cantos 2 / 0,4 mm."""
    from ..knowledge.jg_catalog import is_board_material, JG_PART_MATERIALS
    from ..knowledge.materials import MATERIALS

    parts = spec.get("parts", [])
    default_mat = spec.get("material")
    boards, others, tubes = [], [], []
    edge2 = edge04 = 0.0
    edge_details = []

    for p in parts:
        mat = p.get("material", default_mat)
        if p["role"].startswith("metal_"):
            tubes.append(p)
            continue
        entry = {
            "id": p["id"], "role": p["role"],
            "width_mm": p["width_mm"], "height_mm": p["height_mm"], "thickness_mm": p["thickness_mm"],
            "material": mat,
            "material_name": (MATERIALS.get(mat) or JG_PART_MATERIALS.get(mat) or {}).get("name", mat),
            "edge_banding": p.get("edge_banding", []),
            "edge_banding_thin": p.get("edge_banding_thin", []),
            "qty": 1,
        }
        if p.get("edge_banding") or p.get("edge_banding_thin"):
            from .jg_cantos import medida_corte
            entry["medida_corte_mm"] = medida_corte(p)
        if is_board_material(mat, MATERIALS):
            boards.append(entry)
            for e in entry["edge_banding"]:
                L = _edge_len_jg(p, e)
                edge2 += L / 1000
                edge_details.append({"panel": p["id"], "edge": e, "length_mm": L, "canto_mm": 2})
            for e in entry["edge_banding_thin"]:
                L = _edge_len_jg(p, e)
                edge04 += L / 1000
                edge_details.append({"panel": p["id"], "edge": e, "length_mm": L, "canto_mm": 0.4})
        else:
            others.append(entry)

    grouped_boards = _group_identical_jg(boards)
    grouped_others = _group_identical_jg(others)

    profiles: dict[str, dict] = {}
    for tb in tubes:
        key = f"{tb.get('profile', '?')}|{tb.get('material', '')}"
        g = profiles.setdefault(key, {"profile": tb.get("profile"), "material": tb.get("material"),
                                      "pieces": [], "total_length_m": 0.0})
        L = tb.get("length_mm", max(tb["width_mm"], tb["height_mm"]))
        g["pieces"].append({"id": tb["id"], "length_mm": L})
        g["total_length_m"] = round(g["total_length_m"] + L / 1000, 3)

    by_material: dict[str, int] = {}
    for b in boards:
        k = f"{b['material']} {b['thickness_mm']:g} mm"
        by_material[k] = by_material.get(k, 0) + 1

    summary = {
        "total_structural_panels": len(boards),
        "total_back_panels": 0,
        "total_other_parts": len(others),
        "total_metal_pieces": len(tubes),
        "total_pieces": len(boards) + len(others) + len(tubes),
        "structural_material": spec.get("material"),
        "structural_thickness_mm": spec.get("material_thickness_mm"),
        "boards_by_material": by_material,
        "edge_banding_total_meters": round(edge2 + edge04, 2),
        "edge_banding_2mm_meters": round(edge2, 2),
        "edge_banding_04mm_meters": round(edge04, 2),
        "hardware_items": len(spec.get("hardware", [])),
        "estandar": spec.get("jg", {}).get("estandar"),
    }
    return {
        "panels": grouped_boards,
        "back_panels": [],
        "other_parts": grouped_others,
        "metal_profiles": list(profiles.values()),
        "hardware": spec.get("hardware", []),
        "edge_banding": {"total_meters": summary["edge_banding_total_meters"],
                         "canto_2mm_m": summary["edge_banding_2mm_meters"],
                         "canto_04mm_m": summary["edge_banding_04mm_meters"],
                         "details": edge_details},
        "summary": summary,
        "bultos": spec.get("bultos"),
        "jde": spec.get("jde"),
    }


def _group_identical_jg(panels: list[dict]) -> list[dict]:
    groups: dict[str, dict] = {}
    for p in panels:
        key = f"{p['width_mm']}x{p['height_mm']}x{p['thickness_mm']}|{p['material']}|{p['role']}"
        if key in groups:
            groups[key]["qty"] += 1
            groups[key]["ids"].append(p["id"])
        else:
            groups[key] = {**p, "qty": 1, "ids": [p["id"]]}
    return list(groups.values())
