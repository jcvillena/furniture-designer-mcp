"""Builders de mobiliario de oficina JG Open Systems.

Cada builder recibe medidas en mm y devuelve (parts, hardware, notes, meta).

Sistema de coordenadas (igual que el resto del motor):
  X = ancho (izquierda → derecha), Y = fondo (frente y=0 → trasera),
  Z = alto (suelo z=0 → arriba). ``position_mm`` es la esquina mínima.

Roles nuevos para estructura metálica de mesas:
  metal_leg       tubo vertical:          width=sección X, thickness=sección Y, height=largo Z
  metal_beam      tubo horizontal en X:   width=largo X,  thickness=sección Y, height=sección Z
  metal_crossbar  tubo horizontal en Y:   width=largo Y,  thickness=sección X, height=sección Z
  metal_plate     chapa horizontal:       width=X, height=Y, thickness=Z
  modesty_panel   delantal / separador:   width=X, height=Z, thickness=Y

Lo que no está en la documentación pública de JG se marca en ``notes`` con
"(confirmar)" y se puede sobrescribir con ``options``.
"""

from __future__ import annotations

import math

from ..knowledge.jg_catalog import SERIES

GAP_PUERTA = 3          # holgura entre puertas / frentes (mm)
NIVEL_ARCHIVO = 380     # alto de un nivel de archivo (mm)
TOL_MM = 10             # tolerancia para considerar una medida "de serie"


# ---------------------------------------------------------------------------
# Helpers de piezas
# ---------------------------------------------------------------------------

def _p(id: str, role: str, width: float, height: float, thickness: float,
       pos: list, material: str | None = None, edges: list | None = None,
       edges_thin: list | None = None, adjustable: bool = False, **extra) -> dict:
    """Pieza de tablero / chapa. Dimensiones en mm."""
    p = {
        "id": id,
        "role": role,
        "width_mm": round(width, 1),
        "height_mm": round(height, 1),
        "thickness_mm": round(thickness, 1),
        "position_mm": {"x": round(pos[0], 1), "y": round(pos[1], 1), "z": round(pos[2], 1)},
    }
    if material:
        p["material"] = material
    if edges:
        p["edge_banding"] = list(edges)          # canto 2 mm
    if edges_thin:
        p["edge_banding_thin"] = list(edges_thin)  # canto 0,4 mm
    if adjustable:
        p["adjustable"] = True
    p.update(extra)
    return p


def _tube(id: str, role: str, length: float, sec: tuple, pos: list,
          material: str = "jg_tubo_acero", label: str | None = None) -> dict:
    """Tubo de acero. ``sec`` = (a, b, espesor) tal como lo da la ficha."""
    a, b, e = sec
    if role == "metal_leg":
        w, t, h = a, b, length
    elif role == "metal_beam":
        w, t, h = length, a, b
    elif role == "metal_crossbar":
        w, t, h = length, a, b
    else:
        raise ValueError(role)
    return {
        "id": id,
        "role": role,
        "width_mm": round(w, 1),
        "height_mm": round(h, 1),
        "thickness_mm": round(t, 1),
        "position_mm": {"x": round(pos[0], 1), "y": round(pos[1], 1), "z": round(pos[2], 1)},
        "material": material,
        "profile": label or f"{_fmt(a)}x{_fmt(b)}x{_fmt(e)}",
        "length_mm": round(length, 1),
    }


def _fmt(v: float) -> str:
    return str(int(v)) if float(v).is_integer() else str(v).replace(".", ",")


def _hinge_qty(door_h: float) -> int:
    if door_h <= 600:
        return 2
    if door_h <= 1200:
        return 3
    if door_h <= 1800:
        return 4
    return 5


def _nearest(value_mm: float, series_cm: list) -> float | None:
    for s in series_cm:
        if abs(value_mm - s * 10) <= TOL_MM:
            return s
    return None


def _check_serie(meta: dict, label: str, value_mm: float, series_cm: list | None) -> None:
    if not series_cm:
        return
    if _nearest(value_mm, series_cm) is None:
        meta["estandar"] = False
        meta["motivos_especial"].append(
            f"{label} {value_mm/10:g} cm fuera de serie ({', '.join(f'{s:g}' for s in series_cm)})"
        )


def _new_meta(serie: str, familia: str, kind: str) -> dict:
    return {
        "serie": serie,
        "serie_nombre": SERIES.get(serie, {}).get("nombre", serie),
        "familia": familia,
        "structure_kind": kind,
        "estandar": True,
        "motivos_especial": [],
        "supuestos": [],
    }


def _levels(usable_h: float, requested: int | None) -> int:
    if requested is not None:
        return max(1, int(requested))
    return max(1, round(usable_h / NIVEL_ARCHIVO))


# ---------------------------------------------------------------------------
# Armario de melamina (LP / 60-40)
# ---------------------------------------------------------------------------

def build_jg_armario(W, H, D, t, opts, mat_key):
    serie = opts.get("serie", "lp")
    meta = _new_meta(serie, "armario", "cabinet")
    s = SERIES.get(serie, SERIES["lp"])
    parts, hw, notes = [], [], []

    tipo = opts.get("tipo", "puertas")
    if tipo not in ("estantes", "puertas", "archivador", "mixto", "cristal"):
        raise ValueError("tipo debe ser: estantes, puertas, archivador, mixto o cristal")
    meta["tipo"] = tipo

    tt = opts.get("espesor_tapa", 19)
    tb = opts.get("espesor_trasera", 19)
    if "espesor_trasera" not in opts:
        meta["supuestos"].append("Trasera de 19 mm embutida (la ficha LP no da su espesor) (confirmar)")

    has_doors = tipo != "estantes"
    if tipo == "cristal":
        td, door_mat = 5, "jg_cristal_securizado"
        meta["supuestos"].append("Puerta de cristal securizado de 5 mm (confirmar)")
    else:
        td, door_mat = t, mat_key
    Dc = D - (td + 2) if has_doors else D      # fondo de cuerpo
    y0 = D - Dc
    inner_w = W - 2 * t

    # --- Estructura ---
    parts.append(_p("lateral_izq", "side", Dc, H, t, [0, y0, 0], mat_key,
                    edges=["front"], edges_thin=["top", "bottom"]))
    parts.append(_p("lateral_der", "side", Dc, H, t, [W - t, y0, 0], mat_key,
                    edges=["front"], edges_thin=["top", "bottom"]))
    parts.append(_p("bajo", "bottom", inner_w, Dc, t, [t, y0, 0], mat_key,
                    edges=["top"], edges_thin=["bottom"]))
    top_mat = "jg_melamina_30" if tt >= 30 else mat_key
    parts.append(_p("sobre", "top_panel", inner_w, Dc, tt, [t, y0, H - tt], top_mat,
                    edges=["top"], edges_thin=["bottom"]))
    inner_h = H - t - tt
    parts.append(_p("trasera", "back", inner_w, inner_h, tb, [t, D - tb, t],
                    "jg_melamina_30" if tb >= 30 else mat_key))

    # --- Divisiones (cuerpos) ---
    from ..knowledge.materials import MATERIALS
    span_mm = MATERIALS[mat_key]["max_span_no_support_cm"] * 10
    n_bays = max(1, opts.get("num_cuerpos") or math.ceil(inner_w / span_mm))
    bay_w = (inner_w - (n_bays - 1) * t) / n_bays
    bays_x = []
    x = t
    for i in range(n_bays):
        bays_x.append(x)
        x += bay_w
        if i < n_bays - 1:
            parts.append(_p(f"division_{i+1}", "divider", Dc - tb, inner_h, t, [x, y0, t], mat_key,
                            edges=["front"]))
            x += t
    if n_bays > 1:
        notes.append(f"{n_bays - 1} división(es) vertical(es): cuerpos de {bay_w/10:.1f} cm interior.")

    # --- Estantes ---
    levels = _levels(H, opts.get("num_niveles"))
    shelf_kind = opts.get("estantes", "metalico_32" if tipo == "archivador" else "melamina_19")
    shelf_mat, shelf_t = {
        "melamina_19": (mat_key, t),
        "melamina_30": ("jg_melamina_30", 30),
        "metalico_32": ("jg_estante_metalico_32", 32),
    }[shelf_kind]
    shelf_d = Dc - tb - 10
    n_shelves = levels - 1
    if opts.get("num_estantes") is not None:
        n_shelves = int(opts["num_estantes"])
        levels = n_shelves + 1

    door_levels = levels
    if tipo == "mixto":
        door_levels = int(opts.get("niveles_con_puerta", math.ceil(levels / 2)))
        door_levels = min(max(1, door_levels), levels - 1) if levels > 1 else 1

    n_metal = 0
    for b, bx in enumerate(bays_x):
        for i in range(n_shelves):
            z = t + inner_h * (i + 1) / levels - shelf_t / 2
            fixed = tipo == "mixto" and (i + 1) == door_levels
            sid = f"estante_C{b+1}_{i+1}" if n_bays > 1 else f"estante_{i+1}"
            parts.append(_p(sid, "shelf", bay_w - 2, shelf_d, shelf_t, [bx + 1, y0, z],
                            shelf_mat, edges=["front"] if shelf_mat != "jg_estante_metalico_32" else None,
                            adjustable=not fixed))
            if shelf_mat == "jg_estante_metalico_32":
                n_metal += 1
    if n_shelves:
        hw.append({"type": "jg_portaestantes", "qty": 4 * n_shelves * n_bays,
                   "usage": "estantes regulables"})
    if n_metal and tipo == "archivador":
        hw.append({"type": "jg_guia_carpetas_colgantes", "qty": n_metal,
                   "usage": "estantes metálicos con guía de colgar"})
    notes.append(f"{levels} niveles de archivo ({n_shelves} estante(s) por cuerpo, {shelf_kind}).")

    # --- Puertas ---
    if has_doors:
        door_top = H - 2 if tipo != "mixto" else t + inner_h * door_levels / levels + shelf_t / 2
        door_h = door_top - 2
        if serie == "lp":
            # JDE: las puertas LP son hojas de 45 cm (3LP-P?.45)
            n_leaves = max(1, round(W / 450))
        else:
            leaves_per_bay = 2 if bay_w > 600 else 1
            n_leaves = n_bays * leaves_per_bay
        door_w = (W - GAP_PUERTA * (n_leaves - 1)) / n_leaves
        for i in range(n_leaves):
            dx = i * (door_w + GAP_PUERTA)
            parts.append(_p(f"puerta_{i+1}", "door", door_w, door_h, td, [dx, 0, 2], door_mat,
                            edges=["top", "bottom", "left", "right"] if tipo != "cristal" else None))
            hw.append({"type": "jg_bisagra_cazoleta_35", "door": f"puerta_{i+1}",
                       "qty": _hinge_qty(door_h), "placement": "100 mm desde los extremos"})
            hw.append({"type": "jg_tirador", "door": f"puerta_{i+1}", "qty": 1})
        if door_h > 1000:
            hw.append({"type": "jg_falleba_3p", "qty": n_bays, "usage": "cierre puertas"})
        else:
            hw.append({"type": "jg_cerradura_1p", "qty": n_bays, "usage": "cierre puertas"})
            meta["supuestos"].append("Puerta baja (<100 cm): cerradura de 1 punto en lugar de falleba (confirmar)")
        if tipo == "mixto":
            notes.append(f"Mixto: puertas en los {door_levels} niveles inferiores, resto abierto.")
        meta["puerta_alto_mm"] = round(door_h, 1)

    hw.append({"type": "jg_nivelador_interior", "qty": 4 + 2 * (n_bays - 1)})
    hw.append({"type": "jg_herrajes_union_melamina", "estimated_qty": 4 * (4 + 2 * (n_bays - 1))})

    # --- Serie / especial ---
    if serie in ("lp", "6040"):
        _check_serie(meta, "Ancho", W, s.get("anchos_cm"))
        _check_serie(meta, "Alto", H, s.get("alturas_cm"))
        _check_serie(meta, "Fondo", D, [s.get("profundidad_cm", 45)])
        if serie == "lp" and tipo not in s.get("tipologias", []):
            meta["estandar"] = False
            meta["motivos_especial"].append(f"Tipología '{tipo}' no existe en LP de serie")
    if H > 1600:
        notes.append("Armario alto: unir a armarios contiguos o fijar a pared en zonas de paso.")
    notes.append(f"Serie {meta['serie_nombre']}. Estructura {t} mm, canto 2 mm vistos / 0,4 mm ocultos.")
    return parts, hw, notes, meta


# ---------------------------------------------------------------------------
# Armario metálico (Steelo / AMT)
# ---------------------------------------------------------------------------

def build_jg_armario_metalico(W, H, D, t, opts, mat_key):
    serie = opts.get("serie", "steelo")
    meta = _new_meta(serie, "armario_metalico", "cabinet")
    s = SERIES.get(serie, SERIES["steelo"])
    parts, hw, notes = [], [], []
    ch = 0.8
    chapa = "jg_chapa_08"

    tipo = opts.get("tipo", "puertas")
    if tipo not in ("estantes", "puertas", "mixto", "cajones"):
        raise ValueError("tipo debe ser: estantes, puertas, mixto o cajones")
    meta["tipo"] = tipo
    frentes = opts.get("frentes", "metal")
    if frentes == "melamina":
        td, fmat = 19, "jg_melamina_19"
    else:
        td, fmat = 20, chapa
        meta["supuestos"].append("Puerta/frente metálico modelado con 20 mm de canto plegado (confirmar)")

    has_front = tipo != "estantes"
    Dc = D - (td + 2) if has_front else D
    y0 = D - Dc
    base_h = 0
    ruedas = opts.get("ruedas", False)
    if ruedas:
        base_h = 55
        meta["supuestos"].append("Ruedas Ø65: cuerpo elevado 55 mm (confirmar)")
        if not (abs(W - 800) <= TOL_MM and abs(H - 500) <= TOL_MM):
            meta["estandar"] = False
            meta["motivos_especial"].append("Ruedas solo disponibles en ancho 80 y alto 50")

    body_h = H - base_h
    parts += [
        _p("lateral_izq", "side", Dc, body_h, ch, [0, y0, base_h], chapa),
        _p("lateral_der", "side", Dc, body_h, ch, [W - ch, y0, base_h], chapa),
        _p("bajo", "bottom", W - 2 * ch, Dc, ch, [ch, y0, base_h], chapa),
        _p("sobre", "top_panel", W - 2 * ch, Dc, ch, [ch, y0, H - ch], chapa),
        _p("trasera", "back", W - 2 * ch, body_h - 2 * ch, ch, [ch, D - ch, base_h + ch], chapa),
    ]
    inner_h = body_h - 2 * ch
    levels = _levels(body_h, opts.get("num_niveles"))

    if tipo == "cajones":
        n = int(opts.get("num_cajones", levels))
        fh = (body_h - GAP_PUERTA * (n - 1)) / n
        for i in range(n):
            z = base_h + i * (fh + GAP_PUERTA)
            parts.append(_p(f"frente_cajon_{i+1}", "drawer_front", W, fh, td, [0, 0, z], fmat,
                            edges=["top", "bottom", "left", "right"] if fmat != chapa else None))
            hw.append({"type": "jg_guia_stop_control", "drawer": f"cajon_{i+1}", "qty": 1})
            hw.append({"type": "jg_tirador", "drawer": f"cajon_{i+1}", "qty": 1})
        hw.append({"type": "jg_cerradura_1p", "qty": 1, "usage": "bloqueo de cajones"})
        notes.append(f"{n} cajones con guías Stop Control.")
    else:
        shelf_kind = opts.get("estantes", "carpetero_30")
        smat, st = {"carpetero_30": ("jg_estante_metalico_30", 30),
                    "fino_18": ("jg_estante_metalico_18", 18)}[shelf_kind]
        n_shelves = int(opts.get("num_estantes", levels - 1))
        levels = n_shelves + 1
        door_levels = levels
        if tipo == "mixto":
            door_levels = min(max(1, int(opts.get("niveles_con_puerta", math.ceil(levels / 2)))), max(1, levels - 1))
        for i in range(n_shelves):
            z = base_h + ch + inner_h * (i + 1) / levels - st / 2
            parts.append(_p(f"estante_{i+1}", "shelf", W - 2 * ch - 4, Dc - ch - 10, st,
                            [ch + 2, y0, z], smat, adjustable=True))
        if n_shelves:
            hw.append({"type": "jg_portaestantes", "qty": 4 * n_shelves})
        notes.append(f"{n_shelves} estante(s) {shelf_kind}, posicionables cada 25 mm.")
        if has_front:
            top = H - 2 if tipo != "mixto" else base_h + ch + inner_h * door_levels / levels
            door_h = top - base_h - 2
            leaves = 2 if W > 600 else 1
            dw = (W - GAP_PUERTA * (leaves - 1)) / leaves
            for i in range(leaves):
                parts.append(_p(f"puerta_{i+1}", "door", dw, door_h, td, [i * (dw + GAP_PUERTA), 0, base_h + 2],
                                fmat, edges=["top", "bottom", "left", "right"] if fmat != chapa else None))
                hw.append({"type": "jg_bisagra_amortiguada", "door": f"puerta_{i+1}", "qty": _hinge_qty(door_h)})
            hw.append({"type": "jg_cerradura_2p" if serie == "amt" else "jg_cerradura_1p", "qty": 1})
            hw.append({"type": "jg_tirador", "qty": 1, "usage": "tirador/pomo"})

    if ruedas:
        hw.append({"type": "jg_rueda_steelo_65", "qty": 4})
    else:
        hw.append({"type": "jg_nivelador_steelo_55", "qty": 4, "usage": "70 kg por nivelador"})

    if serie == "steelo":
        _check_serie(meta, "Ancho", W, s.get("anchos_cm"))
        _check_serie(meta, "Alto", H, s.get("alturas_cm"))
        _check_serie(meta, "Fondo", D, [s.get("profundidad_cm", 45.4)])
    notes.append(f"Serie {meta['serie_nombre']}: chapa 0,8 mm epoxi. Piezas de chapa fuera de la optimización de tablero.")
    return parts, hw, notes, meta


# ---------------------------------------------------------------------------
# Cajonera (CP)
# ---------------------------------------------------------------------------

_CONFIGS = {
    "1C": ["cajon"],
    "3C": ["cajon", "cajon", "cajon"],
    "4C": ["cajon", "cajon", "cajon", "cajon"],
    "C+A": ["cajon", "archivo"],
    "2C+A": ["cajon", "cajon", "archivo"],
}


def build_jg_cajonera(W, H, D, t, opts, mat_key):
    serie = opts.get("serie", "cp")
    meta = _new_meta(serie, "cajonera", "cabinet")
    s = SERIES.get(serie, SERIES["cp"])
    parts, hw, notes = [], [], []

    base = opts.get("base", "ruedas")
    if base not in ("ruedas", "pedestal"):
        raise ValueError("base debe ser 'ruedas' o 'pedestal'")
    meta["base"] = base
    conf = opts.get("configuracion", "3C" if base == "ruedas" else "2C+A")
    meta["configuracion"] = conf
    if isinstance(conf, list):
        layout = conf
    else:
        layout = _CONFIGS.get(conf)
        if layout is None:
            raise ValueError(f"configuracion debe ser una de {list(_CONFIGS)} o una lista")

    tt = opts.get("espesor_tapa", 19)
    tb = opts.get("espesor_trasera", 19)
    if "espesor_trasera" not in opts:
        meta["supuestos"].append("Trasera de 19 mm (la ficha CP no da su espesor) (confirmar)")
    r = opts.get("altura_ruedas_mm", 45 if base == "ruedas" else 15)
    if "altura_ruedas_mm" not in opts:
        meta["supuestos"].append(
            f"{'Ruedas' if base == 'ruedas' else 'Niveladores'}: cuerpo elevado {r} mm (confirmar)")

    tf = t                       # frente
    Dc = D - tf - 2
    y0 = D - Dc
    body_h = H - r - tt
    inner_w = W - 2 * t

    parts += [
        _p("lateral_izq", "side", Dc, body_h, t, [0, y0, r], mat_key, edges=["front"], edges_thin=["bottom"]),
        _p("lateral_der", "side", Dc, body_h, t, [W - t, y0, r], mat_key, edges=["front"], edges_thin=["bottom"]),
        _p("bajo", "bottom", inner_w, Dc, t, [t, y0, r], mat_key, edges_thin=["top"]),
        _p("trasera", "back", inner_w, body_h - t, tb, [t, D - tb, r + t], mat_key),
        _p("sobre", "top_panel", W, D, tt, [0, 0, H - tt], "jg_melamina_30" if tt >= 30 else mat_key,
           edges=["top", "bottom", "left", "right"]),
    ]

    # --- Frentes ---
    zone = body_h - 2
    n = len(layout)
    n_arch = layout.count("archivo")
    arch_h = float(opts.get("altura_archivo_mm", 0)) or (max(300.0, zone * 0.55) if n_arch else 0)
    rest = zone - n_arch * arch_h - GAP_PUERTA * (n - 1)
    n_caj = n - n_arch
    caj_h = rest / n_caj if n_caj else 0
    if n_caj and caj_h < 100:
        raise ValueError("No caben los cajones: altura de frente < 100 mm")

    slide_len = max(250, int((Dc - tb - 20) // 50) * 50)
    z = r + 1
    # De abajo arriba: el archivo va abajo
    order = sorted(range(n), key=lambda i: 0 if layout[i] == "archivo" else 1)
    for k, i in enumerate(order):
        kind = layout[i]
        fh = arch_h if kind == "archivo" else caj_h
        fid = f"frente_{'archivo' if kind == 'archivo' else 'cajon'}_{k+1}"
        parts.append(_p(fid, "drawer_front", W, fh, tf, [0, 0, z], mat_key,
                        edges=["top", "bottom", "left", "right"]))
        box_h = fh - 45
        hw.append({"type": "jg_cajon_metalico", "drawer": fid, "qty": 1,
                   "medidas_mm": {"ancho": round(inner_w - 26, 1), "fondo": slide_len, "alto": round(box_h, 1)}})
        hw.append({"type": "jg_guia_telescopica_80", "drawer": fid, "qty": 1, "length_mm": slide_len})
        hw.append({"type": "jg_tirador", "drawer": fid, "qty": 1})
        if kind == "archivo":
            hw.append({"type": "jg_guia_carpetas_colgantes", "drawer": fid, "qty": 1})
            meta["archivo_altura_util_mm"] = round(box_h, 1)
        z += fh + GAP_PUERTA
    hw.append({"type": "jg_cierre_centralizado", "qty": 1})
    if base == "ruedas":
        hw.append({"type": "jg_rueda_cajonera", "qty": 4, "usage": "2 con freno (confirmar)"})
    else:
        hw.append({"type": "jg_nivelador_interior", "qty": 4})
    hw.append({"type": "jg_herrajes_union_melamina", "estimated_qty": 16})
    meta["guia_mm"] = slide_len

    notes.append(f"Cajonera {base}, configuración {conf}: {n_caj} cajón(es) + {n_arch} archivo(s); "
                 f"cajón interior metálico, guías {slide_len} mm extracción 80 %.")
    if serie == "cp":
        _check_serie(meta, "Ancho", W, s.get("anchos_cm"))
        if base == "ruedas":
            _check_serie(meta, "Alto", H, s.get("alturas_cm"))
        if _nearest(D, s.get("profundidades_cm", [])) is None:
            meta["supuestos"].append(
                f"Fondo {D/10:g} cm: CP tiene 3 fondos pero solo se publica 56 (confirmar si es de serie)")
    return parts, hw, notes, meta


# ---------------------------------------------------------------------------
# Mesas (Adapta Plus / Adapta 2 Plus) y bench
# ---------------------------------------------------------------------------

def _leg_u(prefix: str, x: float, y_front: float, y_back: float, hs: float, serie: str,
           col=(30, 60, 2), top_bar=(45, 45, 2)) -> list[dict]:
    """Pata en U invertida (o perimetral en Adapta 2 Plus) en el plano YZ."""
    cx, cy, _ = col
    parts = []
    bar_h = top_bar[1]
    bottom_h = 10 if serie == "adapta_2_plus" else 0
    col_len = hs - bar_h - bottom_h
    x0 = x - cx / 2
    lbl = f"{_fmt(max(cx, cy))}x{_fmt(min(cx, cy))}x{_fmt(col[2])}"
    parts.append(_tube(f"{prefix}_columna_del", "metal_leg", col_len, (cx, cy, col[2]),
                       [x0, y_front, bottom_h], label=lbl))
    parts.append(_tube(f"{prefix}_columna_tra", "metal_leg", col_len, (cx, cy, col[2]),
                       [x0, y_back - cy, bottom_h], label=lbl))
    parts.append(_tube(f"{prefix}_horizontal_sup", "metal_crossbar", y_back - y_front,
                       (top_bar[0], top_bar[1], top_bar[2]), [x - top_bar[0] / 2, y_front, hs - bar_h]))
    if serie == "adapta_2_plus":
        parts.append(_tube(f"{prefix}_base_perimetral", "metal_crossbar", y_back - y_front,
                           (top_bar[0], 10, 1.2), [x - top_bar[0] / 2, y_front, 0], material="jg_chapa_acero"))
    return parts


def _desk_frame(W, D, hs, ts, opts, meta, serie, y_off=0.0, side="", legs_x=None):
    """Vigas de una fila de mesa (entre patas). Devuelve piezas."""
    parts = []
    b = (35, 25, 1.5)
    retr = opts.get("retranqueo_vigas_mm", 120)
    ys = [y_off + retr, y_off + D - retr - b[0]]
    for s_i in range(len(legs_x) - 1):
        x1 = legs_x[s_i] + 15
        x2 = legs_x[s_i + 1] - 15
        for k, y in enumerate(ys):
            parts.append(_tube(f"viga{side}_{s_i+1}_{'del' if k == 0 else 'tra'}", "metal_beam",
                               x2 - x1, b, [x1, y, hs - b[1]]))
    return parts


def _legs_positions(W, n_spans, retr_x):
    xs = [retr_x]
    for i in range(1, n_spans):
        xs.append(W * i / n_spans)
    xs.append(W - retr_x)
    return xs


def build_jg_mesa(W, H, D, t, opts, mat_key):
    serie = opts.get("serie", "adapta_plus")
    if serie not in ("adapta_plus", "adapta_2_plus"):
        raise ValueError("serie de mesa operativa: adapta_plus o adapta_2_plus")
    meta = _new_meta(serie, "mesa", "table")
    s = SERIES["adapta_plus"]
    parts, hw, notes = [], [], []

    ts = t
    hs = opts.get("altura_estructura_mm", 720 if abs(H - ts - 720) <= 3 else H - ts)
    if abs(hs - 720) > 2:
        meta["estandar"] = False
        meta["motivos_especial"].append(
            f"Altura total {H/10:g} cm: estructura de {hs:.0f} mm (serie 720 → {720+ts:.0f} mm con sobre {ts:g})")
    max_span = opts.get("tramo_max_mm", 2000)
    n_spans = max(1, math.ceil(W / max_span))
    retr_x = opts.get("retranqueo_pata_x_mm", 40)
    retr_y = opts.get("retranqueo_pata_y_mm", 50)
    meta["supuestos"].append(
        f"Pata retranqueada {retr_x} mm del canto lateral y {retr_y} mm del frente/trasera (confirmar)")
    meta["supuestos"].append("Vigas a 120 mm de los cantos delantero y trasero del sobre (confirmar)")

    legs_x = _legs_positions(W, n_spans, retr_x)
    for i, lx in enumerate(legs_x):
        name = "pata_izq" if i == 0 else ("pata_der" if i == len(legs_x) - 1 else f"pata_intermedia_{i}")
        parts += _leg_u(name, lx, retr_y, D - retr_y, hs, serie)
    parts += _desk_frame(W, D, hs, ts, opts, meta, serie, legs_x=legs_x)

    # Sobre(s)
    n_tops = n_spans if opts.get("sobre_partido", n_spans > 1) else 1
    top_w = W / n_tops
    for i in range(n_tops):
        parts.append(_p(f"sobre_{i+1}" if n_tops > 1 else "sobre", "top_panel", top_w - (1 if n_tops > 1 else 0),
                        D, ts, [i * top_w, 0, hs], mat_key, edges=["top", "bottom", "left", "right"]))
    hw.append({"type": "jg_tornilleria_sobre", "qty": 8 * n_tops})

    if n_spans > 1:
        meta["estandar"] = False
        meta["motivos_especial"].append(f"Largo {W/10:g} cm > {max_span/10:g} cm: {n_spans - 1} pata(s) intermedia(s)")
        notes.append(f"{n_spans - 1} pata(s) intermedia(s); sobre {'partido' if n_tops > 1 else 'de una pieza'}.")

    # Delantal
    if opts.get("delantal", True):
        dh = opts.get("altura_delantal_mm", 300)
        if "altura_delantal_mm" not in opts:
            meta["supuestos"].append("Delantal de melamina 19 × 300 mm de alto (confirmar)")
        for i in range(n_spans):
            x1 = legs_x[i] + 30
            x2 = legs_x[i + 1] - 30
            parts.append(_p(f"delantal_{i+1}" if n_spans > 1 else "delantal", "modesty_panel",
                            x2 - x1, dh, 19, [x1, D - opts.get("retranqueo_vigas_mm", 120), hs - 25 - dh],
                            "jg_melamina_19", edges=["top", "bottom", "left", "right"]))
        hw.append({"type": "jg_soporte_delantal", "qty": 2 * n_spans})

    if opts.get("electrificacion", False):
        hw.append({"type": "jg_top_access_320x100", "qty": n_tops})
    hw.append({"type": "jg_nivelador_m10", "qty": 2 * len(legs_x)})
    hw.append({"type": "jg_tornilleria_estructura", "qty": 4 * len(legs_x) + 4 * n_spans})

    _check_serie(meta, "Ancho", W, s.get("anchos_cm"))
    _check_serie(meta, "Fondo", D, s.get("profundidades_cm"))
    meta["altura_estructura_mm"] = hs
    notes.append(f"{meta['serie_nombre']}: columnas 60×30×2, horizontal 45×45×2, doble viga 35×25×1,5; "
                 f"altura {hs + ts:.0f} mm con sobre de {ts:g} mm.")
    return parts, hw, notes, meta


def build_jg_bench(W, H, D, t, opts, mat_key):
    serie = opts.get("serie", "adapta_plus")
    meta = _new_meta(serie, "bench", "table")
    parts, hw, notes = [], [], []
    ts = t
    hs = opts.get("altura_estructura_mm", 720 if abs(H - ts - 720) <= 3 else H - ts)
    if abs(hs - 720) > 2:
        meta["estandar"] = False
        meta["motivos_especial"].append(f"Altura de estructura {hs:.0f} mm (serie 720)")

    sep = opts.get("separacion_central_mm", 30)
    if "separacion_central_mm" not in opts:
        meta["supuestos"].append("Separación central entre sobres de 30 mm (confirmar)")
    dp = (D - sep) / 2
    n_mod = int(opts.get("modulos", math.ceil(W / 1800)))
    retr_x = opts.get("retranqueo_pata_x_mm", 40)
    retr_y = opts.get("retranqueo_pata_y_mm", 50)
    legs_x = _legs_positions(W, n_mod, retr_x)
    for i, lx in enumerate(legs_x):
        name = "pata_doble_izq" if i == 0 else ("pata_doble_der" if i == len(legs_x) - 1 else f"pata_doble_int_{i}")
        parts += _leg_u(name, lx, retr_y, D - retr_y, hs, serie)
        # columna central de la pata doble
        parts.append(_tube(f"{name}_columna_central", "metal_leg", hs - 45, (30, 60, 2),
                           [lx - 15, D / 2 - 30, 0], label="60x30x2"))
    parts += _desk_frame(W, dp, hs, ts, opts, meta, serie, y_off=0, side="_A", legs_x=legs_x)
    parts += _desk_frame(W, dp, hs, ts, opts, meta, serie, y_off=dp + sep, side="_B", legs_x=legs_x)

    mw = W / n_mod
    for i in range(n_mod):
        for side, y in (("A", 0), ("B", dp + sep)):
            parts.append(_p(f"sobre_{side}{i+1}", "top_panel", mw - 1, dp, ts, [i * mw, y, hs], mat_key,
                            edges=["top", "bottom", "left", "right"]))
    hw.append({"type": "jg_tornilleria_sobre", "qty": 8 * 2 * n_mod})

    if opts.get("panel_separador", False):
        ph = opts.get("altura_panel_mm", 400)
        for i in range(n_mod):
            parts.append(_p(f"panel_separador_{i+1}", "modesty_panel", mw - 10, ph, 19,
                            [i * mw + 5, D / 2 - 9.5, hs + ts], "jg_melamina_19",
                            edges=["top", "bottom", "left", "right"]))
        notes.append(f"Panel separador central de {ph} mm sobre el sobre (melamina 19; acústico DUO/SLIM como alternativa).")
    if opts.get("electrificacion", False):
        hw.append({"type": "jg_top_access_320x100", "qty": 2 * n_mod})
    hw.append({"type": "jg_nivelador_m10", "qty": 3 * len(legs_x)})
    hw.append({"type": "jg_tornilleria_estructura", "qty": 6 * len(legs_x) + 8 * n_mod})

    _check_serie(meta, "Fondo de puesto", dp, SERIES["adapta_plus"].get("profundidades_cm"))
    meta["puestos"] = 2 * n_mod
    meta["modulos"] = n_mod
    meta["altura_estructura_mm"] = hs
    notes.append(f"Bench {n_mod} módulo(s) × 2 puestos de {mw/10:.0f} × {dp/10:.1f} cm; "
                 f"{len(legs_x)} patas dobles.")
    return parts, hw, notes, meta


# ---------------------------------------------------------------------------
# Mesa de reunión (Cuadrat columna / Adapta)
# ---------------------------------------------------------------------------

def build_jg_mesa_reunion(W, H, D, t, opts, mat_key):
    estructura = opts.get("estructura", "cuadrat")
    if estructura == "adapta":
        o = dict(opts)
        o.setdefault("delantal", False)
        o.setdefault("serie", "adapta_plus")
        parts, hw, notes, meta = build_jg_mesa(W, H, D, t, o, mat_key)
        meta["familia"] = "mesa_reunion"
        meta["motivos_especial"] = [m for m in meta["motivos_especial"] if not m.startswith("Fondo")]
        meta["estandar"] = not meta["motivos_especial"]
        meta["personas"] = _personas(W, D)
        notes.append(f"Capacidad orientativa: {meta['personas']} personas.")
        return parts, hw, notes, meta

    meta = _new_meta("cuadrat", "mesa_reunion", "table")
    parts, hw, notes = [], [], []
    ts = t
    hs = H - ts
    base_s, base_t = 600, 10
    sup_h = 60
    n_col = int(opts.get("num_columnas", 1 if (W <= 1400 and D <= 1400) else math.ceil(W / 1400)))
    xs = [W * (2 * i + 1) / (2 * n_col) for i in range(n_col)]
    for i, x in enumerate(xs):
        cid = f"columna_{i+1}"
        parts.append(_p(f"{cid}_base", "metal_plate", base_s, base_s, base_t,
                        [x - base_s / 2, D / 2 - base_s / 2, 0], "jg_chapa_acero", profile="600x600x10 chapa 2"))
        parts.append(_tube(cid, "metal_leg", hs - base_t - sup_h, (80, 80, 2),
                           [x - 40, D / 2 - 40, base_t]))
        parts.append(_tube(f"{cid}_soporte_sobre", "metal_crossbar", 250, (80, sup_h, 2),
                           [x - 40, D / 2 - 125, hs - sup_h], material="jg_chapa_acero"))
    hw.append({"type": "jg_soporte_sobre_cuadrat", "qty": n_col})
    hw.append({"type": "jg_tornilleria_estructura", "qty": 8 * n_col})

    n_tops = 1 if W <= opts.get("largo_max_sobre_mm", 2800) else math.ceil(W / 2800)
    tw = W / n_tops
    for i in range(n_tops):
        parts.append(_p(f"sobre_{i+1}" if n_tops > 1 else "sobre", "top_panel", tw - (1 if n_tops > 1 else 0), D, ts,
                        [i * tw, 0, hs], mat_key, edges=["top", "bottom", "left", "right"]))
    hw.append({"type": "jg_tornilleria_sobre", "qty": 4 * n_col})

    if D < base_s:
        meta["estandar"] = False
        meta["motivos_especial"].append(f"Fondo {D/10:g} cm menor que la base de 60 cm")
    voladizo = max(xs[0], W - xs[-1]) - base_s / 2
    meta["voladizo_max_mm"] = round(voladizo, 1)
    if voladizo > 500:
        notes.append(f"⚠ Voladizo de {voladizo:.0f} mm más allá de la base: revisar estabilidad o añadir columna.")
    if n_tops > 1:
        meta["estandar"] = False
        meta["motivos_especial"].append(f"Sobre partido en {n_tops} piezas (largo {W/10:g} cm)")
    meta["personas"] = _personas(W, D)
    meta["num_columnas"] = n_col
    notes.append(f"Cuadrat: {n_col} columna(s) 80×80×2 con base 600×600; sobre {ts:g} mm. "
                 f"Capacidad orientativa: {meta['personas']} personas.")
    return parts, hw, notes, meta


def _personas(W, D):
    per = 700
    if W <= 1400 and D <= 1400 and abs(W - D) < 200:
        return 4 if W >= 1000 else 2
    return 2 * max(1, int(W // per)) + (2 if D >= 1000 else 0)


BUILDERS = {
    "jg_armario": build_jg_armario,
    "jg_armario_metalico": build_jg_armario_metalico,
    "jg_cajonera": build_jg_cajonera,
    "jg_mesa": build_jg_mesa,
    "jg_bench": build_jg_bench,
    "jg_mesa_reunion": build_jg_mesa_reunion,
}

DEFAULT_MATERIAL = {
    "jg_armario": "jg_melamina_19",
    "jg_armario_metalico": "jg_chapa_08",
    "jg_cajonera": "jg_melamina_19",
    "jg_mesa": None,          # se deduce de la altura (740 → 19, 750 → 30)
    "jg_bench": None,
    "jg_mesa_reunion": "jg_melamina_30",
}
