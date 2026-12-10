"""Conocimiento de producto JG Open Systems (mobiliario de oficina).

Datos tomados de las fichas técnicas y catálogos públicos de www.jggroup.com
(consultados en diciembre de 2026):

- Ficha técnica LP (armarios de melamina)
- Catálogo 60/40 (almacenaje laminado)
- Fichas técnicas AMT y Steelo (armarios metálicos)
- Ficha técnica y catálogo CP (cajoneras de melamina), Qbuc (cajoneras metálicas)
- Ficha técnica Adapta Plus / Adapta 2 Plus (mesas operativas y bench)
- Ficha técnica Cuadrat y Modul (mesas de reunión y polivalentes)
- Guía de Producto (acabados)

Todo lo marcado con ``"confirmar": True`` NO figura en la documentación
pública y es una suposición razonable que Oficina Técnica debe validar o
corregir. Todas las medidas en mm salvo que la clave diga otra cosa.
"""

from __future__ import annotations

FUENTES = {
    "lp": "https://www.jggroup.com/es/system/files/archivos/ficha_tecnica_lp_es.pdf",
    "6040": "https://www.jggroup.com/es/system/files/archivos/6040_web_1.pdf",
    "amt": "https://www.jggroup.com/es/system/files/archivos/fichatecnica_amt_es.pdf",
    "steelo": "https://www.jggroup.com/es/system/files/archivos/fichatecnica_steelo_es.pdf",
    "cp": "https://www.jggroup.com/es/system/files/archivos/fichatecnica_cp_es.pdf",
    "adapta_plus": "https://www.jggroup.com/es/system/files/archivos/fichatecnica_adapta_plus_es.pdf",
    "cuadrat": "https://www.jggroup.com/es/system/files/archivos/fichatecnica_cuadrat_es.pdf",
    "modul": "https://www.jggroup.com/es/system/files/archivos/fichatecnica_modul_es.pdf",
    "guia_producto": "https://www.jggroup.com/es/system/files/archivos/guia_producto.pdf",
}

# ---------------------------------------------------------------------------
# Materiales JG (se fusionan en MATERIALS)
# ---------------------------------------------------------------------------

JG_MATERIALS: dict = {
    "jg_melamina_19": {
        "name": "JG — Aglomerado melaminado 19 mm (600 kg/m³)",
        "thickness_mm": 19,
        # Los armarios LP / 60-40 de ancho 100 llevan estantes de 19 sin división.
        "max_span_no_support_cm": 100,
        "density_kg_m3": 600,
        "screw_holding": "medium-high",
        "moisture_resistance": "medium",
        "finish": "Melamina por ambas caras",
        "edge_banding": True,
        "edge_banding_visible_mm": 2,
        "edge_banding_hidden_mm": 0.4,
        "is_board": True,
        "sheet_sizes_mm": [{"width": 2440, "height": 1220}],
        "sheet_sizes_confirmar": True,
        "notes": [
            "Estructura de armarios LP, cajoneras CP, puertas y sobres de 19 mm.",
            "Canto PVC/ABS de 2 mm en cantos vistos y 0,4 mm en ocultos.",
            "Tamaño de tablero de corte por defecto 2440×1220: confirmar formato real de fábrica.",
        ],
    },
    "jg_melamina_30": {
        "name": "JG — Aglomerado melaminado 30 mm (600 kg/m³)",
        "thickness_mm": 30,
        "max_span_no_support_cm": 120,
        "density_kg_m3": 600,
        "screw_holding": "high",
        "moisture_resistance": "medium",
        "finish": "Melamina por ambas caras",
        "edge_banding": True,
        "edge_banding_visible_mm": 2,
        "edge_banding_hidden_mm": 0.4,
        "is_board": True,
        "sheet_sizes_mm": [{"width": 2440, "height": 1220}],
        "sheet_sizes_confirmar": True,
        "notes": [
            "Sobres de mesa (Adapta Plus, Modul, Cuadrat) y estantes reforzados de armario.",
            "Con sobre de 30 mm, la mesa Adapta Plus mide 750 mm de alto total.",
        ],
    },
    "jg_chapa_08": {
        "name": "JG — Chapa de acero laminada en frío 0,8 mm, pintura epoxi",
        "thickness_mm": 0.8,
        "max_span_no_support_cm": 100,
        "density_kg_m3": 7850,
        "screw_holding": "n/a",
        "moisture_resistance": "high",
        "finish": "Pintura epoxi en polvo 80 µm previo fosfatado",
        "edge_banding": False,
        "is_board": False,
        "sheet_sizes_mm": [],
        "notes": [
            "Estructura de armarios AMT / Steelo.",
            "No entra en la optimización de corte de tablero (va a plegado de chapa).",
        ],
    },
}

# Materiales auxiliares que pueden aparecer por pieza (part["material"]).
JG_PART_MATERIALS: dict = {
    "jg_estante_metalico_32": {
        "name": "Estante metálico 32 mm con guía para carpetas colgantes (LP)",
        "thickness_mm": 32,
        "is_board": False,
    },
    "jg_estante_metalico_30": {
        "name": "Estante metálico carpetero 30 mm (Steelo)",
        "thickness_mm": 30,
        "is_board": False,
    },
    "jg_estante_metalico_18": {
        "name": "Estante metálico fino 18 mm (Steelo)",
        "thickness_mm": 18,
        "is_board": False,
    },
    "jg_cristal_securizado": {
        "name": "Cristal securizado (puertas LP de cristal)",
        "thickness_mm": 5,
        "thickness_confirmar": True,
        "is_board": False,
    },
    "jg_tubo_acero": {
        "name": "Tubo de acero laminado en frío, pintura epoxi",
        "is_board": False,
    },
    "jg_chapa_acero": {
        "name": "Chapa de acero, pintura epoxi",
        "is_board": False,
    },
}

# ---------------------------------------------------------------------------
# Acabados (Guía de Producto JG)
# ---------------------------------------------------------------------------

ACABADOS: dict = {
    "melamina": {
        "B3": "Blanco", "DP": "Dauphin", "AL": "Aluminio", "NM": "Negro mate",
        "RZ": "Roble Azabache", "AA": "Arce Americano", "RA": "Roble Aurora",
        "R6": "Roble 06", "NS": "Nogal Siena",
    },
    "melamina_ranurada": {"RA": "Roble Aurora", "RZ": "Roble Azabache"},
    "madera": {"MR6": "Roble 06", "MTE": "Teca", "MEB": "Ébano"},
    "metal_g1": {
        "B3": "Blanco", "DP": "Dauphin RAL 7035", "AT": "Aluminio texturado",
        "AL": "Aluminio RAL 9006", "NM": "Negro mate", "NE": "Negro texturado",
    },
    "metal_g2": {
        "GP": "Gris Piedra RAL 7032", "BE": "Beige RAL 1019", "MZ": "Mostaza RAL 1032",
        "SM": "Salmón RAL 3012", "BD": "Burdeos RAL 3005", "VS": "Verde Salvia",
        "VO": "Verde Oliva RAL 6003", "TQ": "Turquesa RAL 5018", "AB": "Azul Nube",
        "AM": "Azul Marino RAL 5011", "TI": "Titanio",
    },
}

# ---------------------------------------------------------------------------
# Series
# ---------------------------------------------------------------------------

SERIES: dict = {
    # ---------------- Almacenaje de melamina ----------------
    "lp": {
        "nombre": "LP / LM PLUS — armarios de melamina (serie JDE LMP)",
        "familia": "armario",
        "builder": "jg_armario",
        "estructura": "Aglomerado 19 mm alta densidad (600 kg/m³), melamina ambas caras, canto PVC 0,4 y 2 mm",
        "puertas": "Aglomerado 19 mm melaminado, canto PVC 2 mm; hojas de 45 cm",
        "estantes": ["melamina 19 mm (LP-EM)", "melamina 30 mm (LP-E45/E90.30.ML)", "estante consulta metálico (LP-EC)"],
        "base": "Niveladores regulables desde el interior",
        "cerradura": "Falleba de 3 puntos de anclaje, llave abisagrada + llave fija",
        "tipologias": ["estantes", "puertas", "mixto"],
        # Datos de JDE (configurados LP-072…LP-200, mm 720/740/1450/1600/2000 × 900/450 × 440)
        "anchos_cm": [45, 90],
        "profundidad_cm": 44,
        "alturas_cm": [72, 74, 145, 160, 200],
        "configurados": "LP-{alto}[.45][A|B|C|D]: sin letra = sin puertas; A/B/C = puertas de 200/160/145; D = puertas bajas",
        "segmentos": ["COLOR LATERALES", "COLOR SOBRE Y BAJO", "COLOR PUERTA", "COLOR TRASERA", "TIRADOR"],
        "tiradores": {"ADB3": "Adapta blanco", "ADPT": "Adapta aluminio", "COAL": "Corporativo aluminio",
                      "COAN": "Corporativo antracita", "COB3": "Corporativo blanco", "COGD": "Corporativo dauphin",
                      "CONE": "Corporativo negro"},
        "acabados": ["A1", "AA", "AL", "B3", "DP", "H5", "NE", "NO", "NS", "R6", "RA", "RC", "RZ", "TI"],
        "fuente": "JDE (MCP jg-jde-pedidos: buscar_articulo / ficha_articulo / piezas_bulto) + ficha técnica LP",
    },
    "6040": {
        "nombre": "60/40 — almacenaje laminado front-office",
        "familia": "armario",
        "builder": "jg_armario",
        "estructura": "Melamina 19 mm",
        "anchos_cm": [80, 100],
        "profundidad_cm": 45,
        "alturas_cm": [60, 75, 117, 156, 194],
        "nota": "Módulos W100×D45×H194/156/117/60 y W80×D45×H194/156/117/72-75; mesa W160×D45×H72-75.",
        "fuente": FUENTES["6040"],
    },
    # ---------------- Almacenaje metálico ----------------
    "steelo": {
        "nombre": "Steelo — almacenaje de chapa metálica (nuevo AMT)",
        "familia": "armario_metalico",
        "builder": "jg_armario_metalico",
        "estructura": "Chapa laminada en frío 0,8 mm, pintura epoxi",
        "frentes": ["metálico (mismo acabado que estructura)", "melamina 19 mm canto 2 mm", "melamina ranurada"],
        "anchos_cm": [80, 100],
        "profundidad_cm": 45.4,
        "alturas_cm": [44.5, 50, 71.7, 106.7, 122.2, 161.7, 199.7],
        "alturas_casillero_cm": [82.6, 122.2, 161.7],
        "niveladores": "Plástico Ø55 mm, regulables desde el interior con llave allen, 70 kg/nivelador, 20 mm de regulación",
        "ruedas": "Ø65 mm con autofreno, 50 kg/rueda — solo ancho 80 y alto 50",
        "bisagras": "Amortiguadas (por defecto)",
        "cerradura": "Un punto de anclaje, llave plegable",
        "estantes": ["metálico carpetero 30 mm", "metálico fino 18 mm"],
        "cajones": "Guías con sistema Stop Control (autocierre)",
        "tipologias": ["estantes", "puertas", "mixto", "cajones"],
        "fuente": FUENTES["steelo"],
    },
    "amt": {
        "nombre": "AMT — armarios metálicos",
        "familia": "armario_metalico",
        "builder": "jg_armario_metalico",
        "estructura": "Chapa laminada en frío 0,8 mm, pintura epoxi",
        "estantes": "Chapa 0,8 mm posicionables cada 25 mm",
        "cerradura": "Dos puntos de anclaje, llave abisagrada + llave normal amaestradas",
        "base": "Niveladores regulables a mano desde el interior, fondo interior enrasado",
        "anchos_nota": "Anchos hasta 120 cm y seis alturas (ficha AMT)",
        "fuente": FUENTES["amt"],
    },
    # ---------------- Cajoneras ----------------
    "cp": {
        "nombre": "CP system — cajoneras de melamina",
        "familia": "cajonera",
        "builder": "jg_cajonera",
        "estructura": "Melamina, canto PVC 0,4 y 2 mm",
        "cajon": "Interior de cajón metálico con pintura epoxi-poliéster",
        "guias": "Telescópicas zincadas negro con bolas, extracción del 80 %",
        "cerradura": "Cierre centralizado, llave abisagrada + llave estándar",
        "bases": ["ruedas", "pedestal (altura de mesa, con niveladores)"],
        "medida_referencia": "CP-3R: 42 × 56 × 59 cm (ancho × fondo × alto)",
        "anchos_cm": [42],
        "profundidades_cm": [56],
        "profundidades_nota": "La ficha indica 2 alturas y 3 profundidades; solo se publica la de 56 cm.",
        "alturas_cm": [59],
        "fuente": FUENTES["cp"],
    },
    "qbuc": {
        "nombre": "Qbuc — cajoneras metálicas",
        "familia": "cajonera",
        "builder": "jg_cajonera",
        "estructura": "Metálica, frentes metálicos o laminados",
        "configuraciones": ["3 cajones", "cajón + archivador", "único cajón personal"],
        "anchos_cm": [42, 30],
        "fuente": "https://www.jggroup.com/es/cajoneras-metalicas-qbuc",
    },
    # ---------------- Mesas ----------------
    "adapta_plus": {
        "nombre": "Adapta Plus — mesas con pata en U invertida",
        "familia": "mesa",
        "builder": "jg_mesa",
        "sobres": "Melamina 19 o 30 mm (600 kg/m³) canto ABS/PVC 2 mm; chapa de madera 19 mm; cristal 8 mm",
        "pata": {
            "columna_mm": [60, 30, 2],
            "horizontal_superior_mm": [45, 45, 2],
            "horizontal_auxiliar_mm": [20, 15, 2],
            "altura_estructura_mm": 720,
            "niveladores": "PP M-10, 15 mm de regulación",
        },
        "vigas": {"tubo_mm": [35, 25, 1.5], "cantidad": 2, "retranqueo_desde_sobre_mm": 120},
        "altura_total_mm": {"19": 740, "30": 750},
        "delantal": ["melamina", "metacrilato", "metálico", "madera"],
        "electrificacion": {
            "top_access_operativo_mm": [320, 100],
            "top_access_juntas_mm": [425, 130],
            "top_access_lateral_ancho_min_mm": 800,
        },
        "normativa": "UNE-EN 527-1/2/3",
        "anchos_cm": [80, 100, 120, 140, 160, 180, 200],
        "profundidades_cm": [60, 80],
        "medidas_confirmar": True,
        "medidas_nota": "La ficha no publica la gama de anchos/fondos; se usan los habituales del sector.",
        "fuente": FUENTES["adapta_plus"],
    },
    "adapta_2_plus": {
        "nombre": "Adapta 2 Plus — mesas con pata perimetral rectangular",
        "familia": "mesa",
        "builder": "jg_mesa",
        "pata": {
            "columna_mm": [60, 30, 2],
            "horizontal_superior_mm": [45, 45, 2],
            "base": "Chapa de acero 1,2 mm con 4 lados de 10 mm + refuerzo interior de chapa 2 mm con 2 lados de 8 mm",
            "altura_estructura_mm": 720,
        },
        "nota": "Resto de especificaciones igual que Adapta Plus.",
        "fuente": FUENTES["adapta_plus"],
    },
    "modul": {
        "nombre": "Modul — mesas polivalentes",
        "familia": "mesa",
        "builder": "jg_mesa",
        "sobres": "Melamina 30 mm (600 kg/m³) canto ABS/PVC 2 mm",
        "pata": {"tubo_mm": [50, 30, 1.5], "rueda_diametro_mm": 60},
        "fuente": FUENTES["modul"],
    },
    "cuadrat": {
        "nombre": "Cuadrat — mesas de reunión polivalentes (columna)",
        "familia": "mesa_reunion",
        "builder": "jg_mesa_reunion",
        "sobres": "Melamina 19 o 30 mm, chapa de madera 19 mm, cristal laminado 4+4",
        "pata": {
            "columna_mm": [80, 80, 2],
            "base_mm": [600, 600, 10],
            "base_chapa_mm": 2,
            "refuerzo_base_mm": [595, 595, 8],
            "soporte_sobre_mm": [250, 80, 60],
        },
        "alturas_nota": "Disponible en 2 alturas",
        "fuente": FUENTES["cuadrat"],
    },
}

# ---------------------------------------------------------------------------
# Herrajes JG (claves usadas en spec["hardware"][i]["type"])
# ---------------------------------------------------------------------------

JG_HARDWARE: dict = {
    "jg_nivelador_interior": "Nivelador regulable desde el interior (armarios melamina LP)",
    "jg_nivelador_steelo_55": "Nivelador plástico Ø55, regulable con llave allen, 70 kg",
    "jg_nivelador_m10": "Nivelador PP M-10, 15 mm de regulación (patas de mesa)",
    "jg_bisagra_cazoleta_35": "Bisagra de cazoleta 35 mm",
    "jg_bisagra_amortiguada": "Bisagra amortiguada (Steelo)",
    "jg_falleba_3p": "Cerradura falleba de 3 puntos (LP)",
    "jg_cerradura_1p": "Cerradura de 1 punto con llave plegable (Steelo)",
    "jg_cerradura_2p": "Cerradura de 2 puntos amaestrada (AMT)",
    "jg_cierre_centralizado": "Cierre centralizado de cajones (CP)",
    "jg_tirador": "Tirador (ABS o metálico según serie)",
    "jg_portaestantes": "Portaestantes",
    "jg_guia_carpetas_colgantes": "Guía / bastidor para carpetas colgantes",
    "jg_cajon_metalico": "Caja de cajón metálica epoxi (CP)",
    "jg_guia_telescopica_80": "Par de guías telescópicas de bolas, extracción 80 % (CP)",
    "jg_guia_stop_control": "Par de guías con autocierre Stop Control (Steelo)",
    "jg_rueda_cajonera": "Rueda de cajonera",
    "jg_rueda_steelo_65": "Rueda Ø65 con autofreno, 50 kg (Steelo H50)",
    "jg_top_access_320x100": "Top access operativo de aluminio 320×100",
    "jg_tornilleria_estructura": "Tornillería de unión estructura metálica",
    "jg_tornilleria_sobre": "Tornillos de fijación del sobre a la estructura",
    "jg_herrajes_union_melamina": "Herrajes de unión de cuerpo (excéntricas / espigas)",
    "jg_soporte_delantal": "Soportes de delantal a viga",
    "jg_soporte_sobre_cuadrat": "Soporte de sobre 250×80×60 chapa 2 mm (Cuadrat)",
}


def series_por_familia(familia: str) -> list[str]:
    return [k for k, v in SERIES.items() if v.get("familia") == familia]


def is_board_material(material_key: str | None, materials: dict | None = None) -> bool:
    """True si el material se corta de tablero (entra en optimización de corte)."""
    if material_key is None:
        return True
    if material_key in JG_MATERIALS:
        return JG_MATERIALS[material_key].get("is_board", True)
    if material_key in JG_PART_MATERIALS:
        return JG_PART_MATERIALS[material_key].get("is_board", False)
    if materials and material_key in materials:
        return materials[material_key].get("is_board", True)
    return True


# ---------------------------------------------------------------------------
# Bultos (agrupación de expedición, como en la regla F3293 del configurador)
# ---------------------------------------------------------------------------
# rol de pieza → (id de bulto, nombre). Orden = orden de los bultos.
# Confirmado por JG: armario → "juego de laterales", "sobre y bajo", ...
# El resto de agrupaciones es provisional (confirmar).

BULTOS: dict = {
    "cabinet": [
        ("laterales", "Juego de costados", ["side"]),
        ("sobre_bajo", "Sobre y bajo", ["top_panel", "bottom"]),
        ("trasera", "Trasera", ["back"]),
        ("divisiones", "División", ["divider"]),
        ("estantes", "Estante", ["shelf"]),
        ("puertas", "Puerta", ["door"]),
        ("frentes", "Frentes de cajón", ["drawer_front"]),
    ],
    "table": [
        ("sobre", "Sobre", ["top_panel"]),
        ("patas", "Pata", ["metal_leg", "metal_crossbar", "metal_plate"]),
        ("vigas", "Viga", ["metal_beam"]),
        ("delantal", "Delantal / panel", ["modesty_panel"]),
    ],
}
# Modo de cada bulto:
#   "juego":  agrupa varias piezas en un bulto (juego de laterales, sobre y
#             bajo…): en JDE tiene tercer nivel (F3002) con las piezas.
#   "unidad": cada elemento es un bulto por sí mismo (sobre, pata, viga de
#             mesa): sin tercer nivel; el bulto ya es la pieza / el conjunto
#             soldado. Se agrupan las unidades iguales con una cantidad.
# En mesas el despiece de bultos lo da directamente la F3293.
BULTO_MODO: dict = {"cabinet": "juego", "table": "unidad"}
# Excepciones por bulto (JDE LP: la trasera, cada puerta y cada estante son
# bultos sueltos; juego de costados y juego de sobre y bajo, juegos).
BULTO_MODO_POR_BULTO: dict = {"trasera": "unidad", "puertas": "unidad", "estantes": "unidad",
                              "divisiones": "unidad"}
BULTOS_CONFIRMADOS = {"laterales", "sobre_bajo", "patas", "vigas", "sobre", "trasera", "puertas"}
DENSIDAD_KG_M3 = {"jg_tubo_acero": 7850, "jg_chapa_acero": 7850, "jg_chapa_08": 7850,
                  "jg_cristal_securizado": 2500}

# Medidas del producto que identifican cada bulto (para su clave en la tabla
# de códigos). Así un mismo bulto sirve para varios modelos: p. ej. el juego de
# laterales de un LP 194×45 es el mismo para ancho 80 y 100.
BULTO_DIMS: dict = {
    "laterales": ("H", "D"),
    "sobre_bajo": ("W", "D"),
    "trasera": ("W", "H"),
    "divisiones": ("H", "D"),
    "estantes": ("W", "D"),
    "puertas": ("W", "H"),
    "frentes": ("W", "H"),
    "sobre": ("W", "D"),
    "patas": ("D",),
    "patas_intermedias": ("D",),
    "vigas": ("W",),
    "delantal": ("W",),
    "otros": ("W", "H", "D"),
}
# Bultos cuyo acabado es el de frentes (el resto llevan el de estructura).
BULTOS_ACABADO_FRENTES = {"puertas", "frentes"}
