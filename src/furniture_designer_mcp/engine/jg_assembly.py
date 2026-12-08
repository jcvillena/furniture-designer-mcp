"""Pasos de montaje para tipos JG (orientativos, para Oficina Técnica / montadores).

Para producto de serie, mandan las instrucciones de montaje oficiales de JG
(www.jggroup.com → Documentación → Instrucciones de montaje y uso).
"""

from __future__ import annotations


def jg_assembly_steps(spec: dict) -> dict:
    parts = spec.get("parts", [])
    hw = spec.get("hardware", [])
    ftype = spec.get("furniture_type", "")
    kind = spec.get("structure_kind", "cabinet")
    steps: list[dict] = []

    def ids(*roles):
        return [p["id"] for p in parts if p["role"] in roles]

    def hwq(t):
        return sum(h.get("qty", h.get("estimated_qty", 0)) for h in hw if h.get("type") == t)

    def add(action, part_ids, hardware="", tip=""):
        steps.append({"step": len(steps) + 1, "action": action, "parts": part_ids,
                      "hardware": hardware, "tip": tip})

    if kind == "table":
        legs = ids("metal_leg", "metal_crossbar", "metal_plate")
        beams = ids("metal_beam")
        tops = ids("top_panel")
        if ftype == "jg_mesa_reunion" and any(p["role"] == "metal_plate" for p in parts):
            add("Atornillar cada columna a su base de 600×600 y montar el soporte de sobre", legs,
                f"Tornillería de estructura ({hwq('jg_tornilleria_estructura')} uds)",
                "Comprobar que la columna queda a plomo.")
        else:
            add("Presentar las patas (columnas + horizontal superior) con niveladores M-10", legs,
                f"{hwq('jg_nivelador_m10')} niveladores M-10",
                "Dejar los niveladores a mitad de recorrido (15 mm de regulación).")
            if beams:
                add("Atornillar las vigas 35×25 entre patas (doble viga)", beams,
                    f"Tornillería de estructura ({hwq('jg_tornilleria_estructura')} uds)",
                    "Atornillador automático; llave de montaje única de la serie.")
        mp = ids("modesty_panel")
        if mp and ftype != "jg_bench":
            add("Colgar el delantal en las vigas", mp, f"{hwq('jg_soporte_delantal')} soportes de delantal")
        add("Colocar el sobre usando los centradores de las patas y atornillar", tops,
            f"{hwq('jg_tornilleria_sobre')} tornillos de sobre",
            "Si el sobre va partido, alinear la junta sobre la pata intermedia.")
        if mp and ftype == "jg_bench":
            add("Montar el panel separador central", mp)
        if hwq("jg_top_access_320x100"):
            add("Encajar los top access 320×100 en los mecanizados del sobre", [],
                f"{hwq('jg_top_access_320x100')} top access")
        add("Nivelar la mesa", [], "", "Ajustar niveladores hasta eliminar cojeo; comprobar con nivel.")
    else:
        sides = ids("side")
        add("Unir laterales al fondo/base", sides + ids("bottom"),
            "Herrajes de unión" if ftype != "jg_armario_metalico" else "Tornillería de chapa",
            "Trabajar con el mueble tumbado sobre su trasera, sobre superficie protegida.")
        if ids("divider"):
            add("Montar divisiones verticales", ids("divider"), "Herrajes de unión")
        add("Montar testero / tapa", ids("top_panel"), "Herrajes de unión")
        add("Embutir la trasera y escuadrar el cuerpo", ids("back"), "",
            "Medir diagonales: deben coincidir antes de apretar.")
        nv = hwq("jg_nivelador_interior") + hwq("jg_nivelador_steelo_55")
        if nv:
            add("Poner de pie y regular niveladores desde el interior", [], f"{nv} niveladores")
        if hwq("jg_rueda_cajonera") or hwq("jg_rueda_steelo_65"):
            add("Montar ruedas", [], f"{hwq('jg_rueda_cajonera') + hwq('jg_rueda_steelo_65')} ruedas")
        if ids("shelf"):
            add("Colocar portaestantes y estantes", ids("shelf"), f"{hwq('jg_portaestantes')} portaestantes")
        if ids("drawer_front"):
            add("Montar guías, cajones metálicos y frentes", ids("drawer_front"),
                "Guías telescópicas / Stop Control, cajones, tiradores",
                "Ajustar frentes para holgura uniforme de 3 mm.")
            if hwq("jg_cierre_centralizado"):
                add("Montar el cierre centralizado y comprobar el bloqueo de todos los cajones", [],
                    "Cierre centralizado")
        if ids("door"):
            add("Colgar puertas y regular bisagras", ids("door"),
                "Bisagras, tiradores", "Holgura de 3 mm entre hojas y alineación superior.")
            if hwq("jg_falleba_3p") or hwq("jg_cerradura_1p") or hwq("jg_cerradura_2p"):
                add("Montar cerradura / falleba y comprobar cierre", [], "Cerradura")

    return {
        "total_steps": len(steps),
        "steps": steps,
        "general_tips": [
            "Orientativo: para producto de serie seguir las instrucciones oficiales de JG.",
            "En especiales, validar orden y tornillería con Oficina Técnica.",
        ],
    }
