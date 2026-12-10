"""Pruebas de los tipos de mobiliario de oficina JG Open Systems."""

import json

import pytest

from furniture_designer_mcp.engine.bom_generator import generate_bom
from furniture_designer_mcp.engine.designer import generate_furniture_spec as design
from furniture_designer_mcp.engine.jde_mapper import assign_codes, product_key
from furniture_designer_mcp.engine.spec_validator import validate_spec
from furniture_designer_mcp.engine.structural_validator import validate_structure

CASES = [
    ("jg_armario", 90, 200, 44, {}),
    ("jg_armario", 90, 160, 44, {"tipo": "estantes"}),
    ("jg_armario", 90, 200, 44, {"tipo": "mixto"}),
    ("jg_armario", 90, 72, 44, {}),
    ("jg_armario", 45, 145, 44, {"tipo": "estantes"}),
    ("jg_armario_metalico", 100, 199.7, 45.4, {}),
    ("jg_armario_metalico", 80, 50, 45.4, {"tipo": "cajones", "ruedas": True}),
    ("jg_cajonera", 42, 59, 56, {}),
    ("jg_cajonera", 42, 72, 80, {"base": "pedestal"}),
    ("jg_mesa", 160, 74, 80, {}),
    ("jg_mesa", 140, 75, 60, {"serie": "adapta_2_plus"}),
    ("jg_bench", 320, 74, 163, {"panel_separador": True}),
    ("jg_mesa_reunion", 240, 75, 120, {}),
    ("jg_mesa_reunion", 120, 75, 120, {}),
    ("jg_mesa_reunion", 300, 75, 120, {"estructura": "adapta"}),
]


@pytest.mark.parametrize("ftype,w,h,d,opts", CASES)
def test_series_validas(ftype, w, h, d, opts):
    spec = design(ftype, w, h, d, None, opts)
    assert validate_spec(spec) == []
    res = validate_structure(spec)
    assert res["status"] == "pass", res["errors"]
    json.dumps(spec)  # serializable
    bom = generate_bom(spec)
    assert bom["summary"]["total_pieces"] == len(spec["parts"])


@pytest.mark.parametrize("ftype,w,h,d,opts", [c for c in CASES if c[0] != "jg_mesa_reunion"])
def test_medidas_de_serie_no_son_especial(ftype, w, h, d, opts):
    spec = design(ftype, w, h, d, None, opts)
    assert spec["jg"]["estandar"], spec["jg"]["motivos_especial"]


def test_armario_ancho_fuera_de_serie_es_especial_y_lleva_division():
    spec = design("jg_armario", 160, 160, 44, None, {"tipo": "puertas"})
    assert not spec["jg"]["estandar"]
    assert any(p["role"] == "divider" for p in spec["parts"])
    assert sum(1 for p in spec["parts"] if p["role"] == "door") == 4
    assert any("ESPECIAL" in n for n in spec["notes"])


def test_armario_niveles_por_altura():
    for h, niveles in ((200, 5), (160, 4), (145, 4), (72, 2)):
        spec = design("jg_armario", 90, h, 44, None, {"tipo": "estantes"})
        shelves = [p for p in spec["parts"] if p["role"] == "shelf"]
        assert len(shelves) == niveles - 1, h


def test_mesa_altura_y_sobre():
    s19 = design("jg_mesa", 160, 74, 80)
    s30 = design("jg_mesa", 160, 75, 80)
    assert s19["material_thickness_mm"] == 19 and s30["material_thickness_mm"] == 30
    top = next(p for p in s19["parts"] if p["role"] == "top_panel")
    assert top["position_mm"]["z"] == 720
    assert s19["jg"]["estandar"] and s30["jg"]["estandar"]


def test_mesa_larga_pata_intermedia():
    spec = design("jg_mesa", 280, 74, 80)
    legs = [p for p in spec["parts"] if p["role"] == "metal_leg"]
    assert len(legs) == 6  # 3 patas × 2 columnas
    assert not spec["jg"]["estandar"]
    assert validate_structure(spec)["status"] == "pass"


def test_viga_sin_apoyo_es_error():
    spec = design("jg_mesa", 280, 74, 80, None, {"tramo_max_mm": 3000})
    res = validate_structure(spec)
    assert res["status"] == "fail"
    assert any(e["rule"] == "beam_span" for e in res["errors"])


def test_cajonera_archivo_bajo_es_error():
    spec = design("jg_cajonera", 42, 59, 56, None, {"configuracion": "C+A", "altura_archivo_mm": 250})
    res = validate_structure(spec)
    assert any(e["rule"] == "file_drawer_height" for e in res["errors"])


def test_bom_separa_metal_y_tablero():
    bom = generate_bom(design("jg_mesa", 160, 74, 80))
    profiles = {p["profile"] for p in bom["metal_profiles"]}
    assert {"60x30x2", "45x45x2", "35x25x1,5"} <= profiles
    assert all(p["material"].startswith("jg_melamina") for p in bom["panels"])
    assert bom["edge_banding"]["canto_2mm_m"] > 0


def test_armario_metalico_sin_corte_de_tablero():
    from furniture_designer_mcp.server import _spec_to_cut_parts
    spec = design("jg_armario_metalico", 100, 199.7, 45.4)
    assert _spec_to_cut_parts(spec) == []


def test_jde_no_inventa_codigos_y_usa_tabla(tmp_path, monkeypatch):
    spec = design("jg_armario", 90, 200, 44)
    jde = assign_codes(spec)
    assert jde["producto"]["codigo"] == "LP-200A"  # generado con la nomenclatura JDE

    table = {
        "productos": {product_key(spec): {"codigo": "AR100194{ACABADO_ESTRUCTURA}"}},
        "materiales": {"jg_melamina_19": "MEL19{ACABADO_ESTRUCTURA}"},
        "perfiles": {}, "herrajes": {"jg_falleba_3p": "FALL3P"},
    }
    f = tmp_path / "codes.json"
    f.write_text(json.dumps(table), encoding="utf-8")
    monkeypatch.setenv("JG_JDE_CODES_FILE", str(f))
    jde = assign_codes(spec, acabado_estructura="B3")
    assert jde["producto"]["codigo"] == "AR100194B3"  # la tabla manda sobre el generador
    mat = next(m for m in jde["materiales"] if m["clave"] == "jg_melamina_19")
    assert mat["codigo"] == "MEL19B3"
    assert next(h for h in jde["herrajes"] if h["clave"] == "jg_falleba_3p")["codigo"] == "FALL3P"
    # Los herrajes no son pendientes: no están en la estructura de JDE
    assert "jg_bisagra_cazoleta_35" not in jde["pendientes"]
    # Sin acabado, el código de la tabla no se puede resolver y se usa el generador
    assert assign_codes(spec)["producto"]["codigo"] == "LP-200A"


def test_especial_sin_codigo_de_producto():
    spec = design("jg_mesa", 230, 74, 90)
    jde = spec["jde"]
    assert jde["producto"]["estandar"] is False
    assert "ESPECIAL" not in (jde["producto"]["codigo"] or "")
    assert jde["perfiles"]
    assert all(k.startswith(("MESA|", "BULTO|")) for k in jde["pendientes"])


def test_tipos_antiguos_siguen_igual():
    spec = design("bookshelf", 80, 180, 30)
    assert spec["material"] == "melamine_16"
    assert validate_structure(spec)["status"] == "pass"


def test_bultos_armario():
    spec = design("jg_armario", 90, 200, 44)
    nombres = [b["nombre"] for b in spec["bultos"]]
    assert nombres[:2] == ["Juego de costados", "Sobre y bajo"]
    lat = spec["bultos"][0]
    assert lat["piezas"] == ["lateral_izq", "lateral_der"] and lat["confirmado"]
    sb = spec["bultos"][1]
    assert set(sb["piezas"]) == {"sobre", "bajo"}
    # Todas las piezas están en algún bulto
    en_bultos = {pid for b in spec["bultos"] for pid in b["piezas"]}
    assert en_bultos == {p["id"] for p in spec["parts"]}
    assert lat["peso_estimado_kg"] > 5


def test_bultos_mesa():
    spec = design("jg_mesa", 160, 74, 80)
    b = {x["bulto"]: x for x in spec["bultos"]}
    assert [x["bulto"] for x in spec["bultos"]][:3] == ["sobre", "patas", "vigas"]
    assert b["sobre"]["cantidad"] == 1 and not b["sobre"]["tercer_nivel"]
    assert b["patas"]["cantidad"] == 1 and b["patas"]["patas"] == 2 and b["patas"]["num_piezas"] == 6
    assert b["patas"]["nombre"].startswith("Juego de patas")
    assert b["vigas"]["cantidad"] == 2 and b["vigas"]["confirmado"]
    assert not any(x["tercer_nivel"] for x in spec["bultos"])


def test_tercer_nivel_solo_en_juegos():
    spec = design("jg_armario", 90, 200, 44)
    b = {x["bulto"]: x for x in spec["bultos"]}
    assert b["laterales"]["tercer_nivel"] and b["sobre_bajo"]["tercer_nivel"]
    assert not b["trasera"]["tercer_nivel"]  # una sola pieza: el bulto es la pieza


def test_mesa_larga_patas_intermedias_y_vigas():
    spec = design("jg_mesa", 300, 74, 80)
    b = {x["bulto"]: x for x in spec["bultos"]}
    assert b["patas"]["patas"] == 2
    assert b["patas_intermedias"]["cantidad"] == 1


def test_codigos_de_bulto(tmp_path, monkeypatch):
    from furniture_designer_mcp.engine.jde_mapper import bulto_key
    spec = design("jg_mesa", 160, 74, 80, None, {"variantes_bultos": {"sobre": "i"}})
    key = next(b["clave"] for b in assign_codes(spec)["bultos"] if b["bulto"] == "sobre")
    assert key == "BULTO|adapta_plus|sobre|W160|D80|S19"
    f = tmp_path / "codes.json"
    f.write_text(json.dumps({"bultos": {key: {"codigo": "SOBRE"}}}), encoding="utf-8")
    monkeypatch.setenv("JG_JDE_CODES_FILE", str(f))
    jde = assign_codes(spec, acabado_estructura="NE")
    sobre = next(b for b in jde["bultos"] if b["bulto"] == "sobre")
    assert sobre["codigo"] == "SOBRE/NE/I"
    patas = next(b for b in jde["bultos"] if b["bulto"] == "patas")
    assert patas["codigo"] is None and patas["clave"] in jde["pendientes"]


def test_bulto_laterales_compartido_entre_anchos():
    from furniture_designer_mcp.engine.jde_mapper import bulto_key
    a = design("jg_armario", 45, 200, 44)
    b = design("jg_armario", 90, 200, 44)
    assert bulto_key(a, "laterales") == bulto_key(b, "laterales")
    assert bulto_key(a, "sobre_bajo") != bulto_key(b, "sobre_bajo")


def test_medida_de_corte_y_cantos():
    from furniture_designer_mcp.engine.jg_cantos import medida_corte, edge_length_mm
    spec = design("jg_armario", 100, 194, 45)
    lat = next(p for p in spec["parts"] if p["id"] == "lateral_izq")
    # canto 2 mm delantero (a lo largo del alto) y 0,4 arriba y abajo
    assert edge_length_mm(lat, "front") == lat["height_mm"]
    # La medida de corte es la real: la canteadora fresa el canto
    mc = medida_corte(lat)
    assert (mc["ancho"], mc["alto"]) == (lat["width_mm"], lat["height_mm"])
    puerta = next(p for p in spec["parts"] if p["role"] == "door")
    assert medida_corte(puerta)["ancho"] == puerta["width_mm"]


def test_comparar_especial_con_origen():
    from furniture_designer_mcp.engine.jg_especial import comparar, origen_mas_cercano
    esp = design("jg_armario", 90, 210, 44)
    o = origen_mas_cercano(esp)
    assert o == {"width": 90, "height": 200, "depth": 44}
    ori = design("jg_armario", o["width"], o["height"], o["depth"])
    res = comparar(esp, ori)
    b = {x["bulto"]: x for x in res["bultos"]}
    # Solo cambia la altura: sobre y bajo se reutilizan, laterales cambian
    assert b["sobre_bajo"]["estado"] == "igual"
    assert b["laterales"]["estado"] == "modificado"
    lat = b["laterales"]["piezas"][0]
    assert lat["estado"] == "modificada" and lat["origen"]["medida_acabada_mm"]["alto"] == 2000
    assert lat["medida_acabada_mm"]["alto"] == 2100


def test_comparar_mesa():
    from furniture_designer_mcp.engine.jg_especial import comparar, origen_mas_cercano
    esp = design("jg_mesa", 170, 74, 80)
    o = origen_mas_cercano(esp)
    assert o["width"] in (160, 180)
    res = comparar(esp, design("jg_mesa", o["width"], o["height"], o["depth"]))
    b = {x["bulto"]: x for x in res["bultos"]}
    assert b["patas"]["estado"] == "igual"       # mismo fondo: mismas patas
    assert b["sobre"]["estado"] == "modificado"
    assert b["vigas"]["estado"] == "modificado"


def test_codigos_lp_de_jde():
    spec = design("jg_armario", 90, 200, 44, None, {"acabado_estructura": "B3", "tirador": "ADB3"})
    jde = spec["jde"]
    assert jde["producto"]["codigo"] == "LP-200A"
    b = {x["bulto"]: x for x in jde["bultos"]}
    assert b["laterales"]["codigo"] == "3LP-JC200/B3"
    assert b["sobre_bajo"]["codigo"] == "3LP-JSB90/B3"
    assert b["trasera"]["codigo"] == "3LP-T200/B3"
    assert b["puertas"]["codigo"] == "3LP-PA.45/B3/ADB3" and b["puertas"]["cantidad"] == 2
    assert b["estantes"]["codigo"] == "LP-EM/B3"
    assert design("jg_armario", 45, 145, 44, None, {"tipo": "estantes"})["jde"]["producto"]["codigo"] == "LP-145.45"
    assert design("jg_armario", 90, 72, 44)["jde"]["producto"]["codigo"] == "LP-072D"
    assert design("jg_armario", 90, 200, 44, None, {"tipo": "mixto"})["jde"]["producto"]["codigo"] == "LP-200D"
