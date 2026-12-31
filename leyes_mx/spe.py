"""Subsidio para el empleo (SPE): decretos del DOF y valor de la UMA, a decretos/<año>/spe/.

El texto sale del DOF (nota_detalle.php) tal como se publicó; nada se escribe a mano. El SPE no es una
tarifa (no entra en rmf/<año>/anexo-8/): desde el decreto del 01-05-2024 es una cuota mensual igual a un
porcentaje del valor mensual de la UMA, con un tope de ingresos mensuales. Por cada año de vigencia
(EDICIONES) se guardan:

  decreto-2024-05-01.md          "Decreto que otorga el subsidio para el empleo" (DOF 01-05-2024), completo
  modificacion-AAAA-MM-DD.md     cada reforma del Artículo Segundo, completa; la última es la que rige en el año
  uma-AAAA.md                    valor de la UMA que publica el INEGI en el DOF: la del año anterior (rige en enero) y la del año
                                 (desde febrero; el INEGI la publica en enero, así que una edición nueva nace sin ella)
  vigente-<año>.md               texto consolidado: el decreto de 2024 con los párrafos 1, 3, 4 y 5 del Artículo Segundo
                                 sustituidos por los de la reforma vigente (armado por este proyecto, nunca editado a mano;
                                 no es una publicación oficial)
  _meta.json, _indice.md         parámetros, sha256 de cada texto y avisos

Con cualquier discrepancia en los controles, la extracción falla sin escribir (ver scripts/extraer_spe.py).
"""
import hashlib
import html
import json
import os
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

RAIZ = Path(os.environ.get("LEYES_MX_RAIZ") or Path(__file__).resolve().parent.parent)
URL_NOTA = "https://dof.gob.mx/nota_detalle.php?codigo={codigo}&fecha={fecha}"

_DECRETO_2024 = ("5725287", "01/05/2024", "decreto",
                 "vigente, con los párrafos 1, 3, 4 y 5 del Artículo Segundo reformados",
                 "Decreto que otorga el subsidio para el empleo (DOF 01-05-2024)")

# Una edición por año de vigencia. "fuentes": archivo -> (código de nota del DOF, fecha DOF dd/mm/aaaa, tipo, estatus, qué es).
# "parametros" son los valores que se verifican contra el texto y que el servidor MCP entrega como estructurados.
EDICIONES = {
    2026: {
        "fuentes": {
            "decreto-2024-05-01": _DECRETO_2024,
            "modificacion-2024-12-31": ("5746529", "31/12/2024", "modificacion",
                                        "superada: el decreto de 31-12-2025 reforma los mismos párrafos desde el 01-01-2026",
                                        "Decreto por el que se modifica el diverso que otorga el subsidio para el empleo (DOF 31-12-2024, vigente 2025)"),
            "modificacion-2025-12-31": ("5777649", "31/12/2025", "modificacion",
                                        "vigente desde el 01-01-2026",
                                        "Decreto por el que se modifica el diverso que otorga el subsidio para el empleo (DOF 31-12-2025, vigente 2026)"),
            "uma-2025": ("5746930", "10/01/2025", "uma", "vigente del 01-02-2025 al 31-01-2026 (aplica a enero de 2026)",
                         "Valor de la Unidad de Medida y Actualización 2025 (INEGI, DOF 10-01-2025)"),
            "uma-2026": ("5778072", "09/01/2026", "uma", "vigente desde el 01-02-2026",
                         "Valor de la Unidad de Medida y Actualización 2026 (INEGI, DOF 09-01-2026)"),
        },
        "reforma": "modificacion-2025-12-31",
        "superadas": ("La modificación del 31-12-2024 (vigente en 2025, con la regla de enero de 2025) quedó sustituida por la de 2025 en los mismos "
                      "párrafos."),
        "parametros": {
            "limite_ingresos_mensuales": "11492.66",
            "porcentaje_uma_febrero_a_diciembre": "15.02",
            "porcentaje_uma_enero": "15.59",
            "divisor_periodos_menores_a_un_mes": "30.4",
            "vigencia_desde": "2026-01-01",
        },
        "limite_en_letra": "once mil cuatrocientos noventa y dos pesos 66/100",
        "considerando": "536.22",
        "cifras_superadas": ("11.82%", "13.8%", "9,081", "10,171"),
    },
    2027: {
        "fuentes": {
            "decreto-2024-05-01": _DECRETO_2024,
            "modificacion-2024-12-31": ("5746529", "31/12/2024", "modificacion", "superada (rigió 2025)",
                                        "Decreto por el que se modifica el diverso que otorga el subsidio para el empleo (DOF 31-12-2024, vigente 2025)"),
            "modificacion-2025-12-31": ("5777649", "31/12/2025", "modificacion",
                                        "superada: el decreto de 28-12-2026 reforma los mismos párrafos desde el 01-01-2027",
                                        "Decreto por el que se modifica el diverso que otorga el subsidio para el empleo (DOF 31-12-2025, vigente 2026)"),
            "modificacion-2026-12-28": ("5809124", "28/12/2026", "modificacion",
                                        "vigente desde el 01-01-2027",
                                        "Decreto por el que se modifica el diverso que otorga el subsidio para el empleo (DOF 28-12-2026, vigente 2027)"),
            "uma-2026": ("5778072", "09/01/2026", "uma", "vigente del 01-02-2026 al 31-01-2027 (aplica a enero de 2027)",
                         "Valor de la Unidad de Medida y Actualización 2026 (INEGI, DOF 09-01-2026)"),
        },
        "reforma": "modificacion-2026-12-28",
        "superadas": ("Las modificaciones del 31-12-2024 (vigente en 2025) y del 31-12-2025 (vigente en 2026) quedaron sustituidas por la de 2026 en los "
                      "mismos párrafos."),
        "parametros": {
            "limite_ingresos_mensuales": "12699.39",
            "porcentaje_uma_febrero_a_diciembre": "17.13",
            "porcentaje_uma_enero": "17.82",
            "divisor_periodos_menores_a_un_mes": "30.4",
            "vigencia_desde": "2027-01-01",
        },
        "limite_en_letra": "doce mil seiscientos noventa y nueve pesos 39/100",
        "considerando": "635.38",
        "cifras_superadas": ("11.82%", "13.8%", "15.02%", "9,081", "10,171", "11,492"),
    },
}
AVISO = ("Texto informativo copiado del DOF; no sustituye al DOF. La fuente oficial prevalece. Los decretos se citan por "
         "su fecha de publicación; el valor de la UMA lo publica el INEGI cada año.")
UMA = {2025: {"diario": "113.14", "mensual": "3439.46", "anual": "41273.52", "vigente_desde": "2025-02-01", "archivo": "uma-2025"},
       2026: {"diario": "117.31", "mensual": "3566.22", "anual": "42794.64", "vigente_desde": "2026-02-01", "archivo": "uma-2026"}}


def directorio(anio):
    return f"decretos/{anio}/spe"


def consolidado_id(anio):
    return f"vigente-{anio}"


def uma_de(anio):
    """{año: valores} de las UMA que usa la edición: la del año anterior (enero) y la del año, si el INEGI ya la publicó."""
    return {a: UMA[a] for a in (anio - 1, anio) if a in UMA}


def _dma(fecha):
    return fecha.replace("/", "-")


def fecha_reforma(anio):
    ed = EDICIONES[anio]
    return _dma(ed["fuentes"][ed["reforma"]][1])


def aviso_vigente(anio):
    return ("Texto consolidado por leyes-mx a partir de dos publicaciones del DOF (decreto del 01-05-2024 y su reforma del "
            f"{fecha_reforma(anio)}): no es una publicación oficial ni está en el DOF como tal. Para citar, usa cada decreto.")


def sha256_texto(t):
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def dec(x):
    return Decimal(str(x))


def peso(x):
    return f"{Decimal(x):,.2f}"


def cent(x):
    return dec(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# --------------------------------------------------------------------------------------------------- descarga

def descargar_nota(codigo, fecha):
    """Texto plano de una nota del DOF (sin menús ni indicadores): (url, texto)."""
    url = URL_NOTA.format(codigo=codigo, fecha=fecha)
    t = ""
    for intento in range(4):  # el DOF a veces responde con una página de error; se reintenta
        raw = subprocess.run(["curl", "-sL", "--max-time", "120", "-A", "Mozilla/5.0", url], capture_output=True, check=True).stdout
        try:
            t = raw.decode("utf-8")
        except UnicodeDecodeError:
            t = raw.decode("latin-1")
        if "DOF: " in t and "En el documento que usted" in t:
            break
        time.sleep(3 * (intento + 1))
    t = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", "", t)
    t = re.sub(r"<br\s*/?>|</p>|</div>|</tr>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    t = re.sub(r"\n\s*\n+", "\n", t)
    if "DOF: " not in t or "En el documento que usted" not in t:
        raise ValueError(f"nota {codigo}: la página del DOF no tiene la forma esperada")
    return url, t[t.index("DOF: "):t.index("En el documento que usted")]


def partir_nota(texto):
    """(fecha_dof, titulo, parrafos, notas): el primer renglón trae el título dos veces y 'Al margen'."""
    lineas = [x.strip() for x in texto.split("\n") if x.strip()]
    m = re.match(r"DOF:\s*(\d\d/\d\d/\d{4})", lineas[0])
    if not m:
        raise ValueError("no se encontró la fecha DOF")
    m2 = re.match(r"^(.+?)\s{2,}(.+?\.)\s{2,}(Al margen.*)$", lineas[1])
    if not m2:
        raise ValueError("no se pudo separar el título del primer párrafo")
    titulo, cuerpo = m2.group(2), [m2.group(3)] + lineas[2:]
    notas = [x for x in cuerpo if re.match(r"^\d+\s+https?://", x)]
    parrafos = [re.sub(r"[ \t]+", " ", x) for x in cuerpo if x not in notas]
    return m.group(1), titulo, parrafos, [re.sub(r"\s+", " ", x) for x in notas]


# ------------------------------------------------------------------------------------------- consolidación

def _indice(parrafos, prefijo, desde=0):
    for i in range(desde, len(parrafos)):
        if parrafos[i].startswith(prefijo):
            return i
    raise ValueError(f"no se encontró el párrafo que empieza con {prefijo!r}")


def consolidar(d2024, reforma, anio):
    """Decreto 2024 con los párrafos 1, 3, 4 y 5 del Artículo Segundo sustituidos por los de la reforma vigente en `anio`.
    Devuelve (lista de secciones [(titulo, [parrafos])], errores)."""
    errores = []
    fecha, anio_ref = fecha_reforma(anio), fecha_reforma(anio)[-4:]
    a = _indice(d2024, "Artículo Segundo.")
    b = _indice(d2024, "Artículo Tercero.")
    seg = d2024[a:b]
    if len(seg) != 7:
        errores.append(f"el Artículo Segundo de 2024 tiene {len(seg)} párrafos y se esperaban 7")
        return [], errores
    r = _indice(reforma, "Artículo Segundo.")
    t = _indice(reforma, "TRANSITORIOS", r)
    nuevos = [p.rstrip('"').strip() for p in reforma[r:t] if p.strip(' "') not in ("...", "…")]
    nuevos = [p for p in nuevos if p]
    if len(nuevos) != 4:
        errores.append(f"la reforma de {anio_ref} trae {len(nuevos)} párrafos sustitutos y se esperaban 4 (párrafos 1, 3, 4 y 5)")
        return [], errores
    final = [nuevos[0], seg[1], nuevos[1], nuevos[2], nuevos[3], seg[5], seg[6]]
    primero = _indice(d2024, "Artículo Primero.")
    trans24 = _indice(d2024, "TRANSITORIOS")
    firma24 = _indice(d2024, "Dado en la residencia")
    trans_ref = _indice(reforma, "TRANSITORIOS")
    firma_ref = _indice(reforma, "Dado en la residencia")
    secciones = [
        ("Artículo Primero (decreto del 01-05-2024, sin cambios)", d2024[primero:primero + 1]),
        (f"Artículo Segundo (decreto del 01-05-2024; párrafos 1, 3, 4 y 5 según el decreto del {fecha}, vigente desde el 01-01-{anio})", final),
        ("Artículos Tercero a Quinto (decreto del 01-05-2024, sin cambios)", d2024[b:trans24]),
        ("Transitorios del decreto del 01-05-2024", d2024[trans24 + 1:firma24]),
        (f"Transitorios del decreto del {fecha} (rigen el Artículo Segundo en {anio})", reforma[trans_ref + 1:firma_ref]),
    ]
    return secciones, errores


def texto_consolidado(secciones, anio):
    cab = [f"# Subsidio para el empleo: texto vigente en {anio} (consolidado)", "", f"> {aviso_vigente(anio)}", "",
           f"El Artículo Segundo, párrafos 2, 6 y 7, queda como en el decreto de 2024 (la reforma de {fecha_reforma(anio)[-4:]} los marca con \"...\"). "
           + EDICIONES[anio]["superadas"], ""]
    for tit, ps in secciones:
        cab += [f"## {tit}", ""] + [p + "\n" for p in ps]
    return "\n".join(cab).rstrip() + "\n"


# ------------------------------------------------------------------------------------------------- controles

def verificar(textos, consolidado_secciones, anio):
    """textos: {clave: (fecha_dof, titulo, parrafos, notas)}. Devuelve la lista de errores."""
    err = []
    ed, p = EDICIONES[anio], EDICIONES[anio]["parametros"]
    ref = " ".join(textos[ed["reforma"]][2])
    quien = f"el decreto del {fecha_reforma(anio)}"
    pct, ene, limite = p["porcentaje_uma_febrero_a_diciembre"], p["porcentaje_uma_enero"], f"${peso(p['limite_ingresos_mensuales'])}"
    if ref.count(f"{pct}%") < 5:  # 4 párrafos + el transitorio
        err.append(f"{quien} debería citar {pct}% en los 4 párrafos del Artículo Segundo y en el transitorio segundo")
    if f"enero de {anio}, el valor mensual de la Unidad de Medida y Actualización se deberá multiplicar por {ene}%" not in ref:
        err.append(f"{quien} no fija {ene}% para enero de {anio}")
    if limite not in ref or ed["limite_en_letra"] not in ref:
        err.append(f"{quien} no trae el límite de {limite} en cifra y letra")
    if f"entrará en vigor el 1 de enero de {anio}" not in ref:
        err.append(f"{quien} no dice que entra en vigor el 1 de enero de {anio}")
    if f"${ed['considerando']}" not in ref:
        err.append(f"{quien} no cita ${ed['considerando']} en su considerando")
    if p["divisor_periodos_menores_a_un_mes"] not in ref:
        err.append(f"{quien} no cita el divisor {p['divisor_periodos_menores_a_un_mes']}")
    for k, u in uma_de(anio).items():
        if u["archivo"] not in textos:
            err.append(f"UMA {k}: falta su publicación ({u['archivo']}) en las fuentes de {anio}")
            continue
        t = " ".join(textos[u["archivo"]][2])
        for campo in ("diario", "mensual", "anual"):
            if f"${peso(u[campo])}" not in t:
                err.append(f"UMA {k}: el DOF no trae el valor {campo} ${peso(u[campo])}")
        if cent(dec(u["diario"]) * dec("30.4")) != dec(u["mensual"]):
            err.append(f"UMA {k}: diario por 30.4 no da el mensual")
        if cent(dec(u["mensual"]) * 12) != dec(u["anual"]):
            err.append(f"UMA {k}: mensual por 12 no da el anual")
    if consolidado_secciones:
        seg = " ".join(consolidado_secciones[1][1])
        if any(x in seg for x in ed["cifras_superadas"]):
            err.append("el Artículo Segundo consolidado conserva cifras de años anteriores")
        if seg.count(f"{pct}%") != 4:
            err.append(f"el Artículo Segundo consolidado debería citar {pct}% cuatro veces")
    return err


def calculo_derivado(anio):
    """Importe mensual máximo, calculado por este proyecto (el decreto no fija redondeo). Mientras el INEGI no publique la UMA
    del año, febrero a diciembre queda en null: no se estima."""
    ed, umas = EDICIONES[anio], uma_de(anio)
    p = ed["parametros"]
    pct, fecha = p["porcentaje_uma_febrero_a_diciembre"], fecha_reforma(anio)

    def renglon(uma, porcentaje):
        monto = cent(dec(uma["mensual"]) * dec(porcentaje) / 100) if uma else None
        r = {"uma_mensual": uma["mensual"] if uma else None, "porcentaje": porcentaje, "subsidio_mensual_maximo": str(monto) if uma else None}
        if not uma:
            r["pendiente"] = (f"El INEGI publica la UMA {anio} en enero de {anio} y entra en vigor el 1 de febrero: el importe de febrero a diciembre "
                              f"no se puede calcular todavía. El considerando del decreto cita ${ed['considerando']} como referencia, no como monto fijo.")
        return r
    return {
        "aviso": ("Cálculo aritmético de este proyecto, redondeado a centavos (el decreto no fija redondeo); NO es texto del DOF. "
                  f"El considerando del decreto de {fecha[-4:]} cita ${ed['considerando']} para {pct}%."),
        f"enero_{anio}": renglon(umas.get(anio - 1), p["porcentaje_uma_enero"]),
        f"febrero_a_diciembre_{anio}": renglon(umas.get(anio), pct),
    }


# -------------------------------------------------------------------------------------------------- escritura

def _fm(campos):
    out = ["---"]
    for k, v in campos.items():
        out.append(f"{k}: {json.dumps(v, ensure_ascii=False)}")
    out.append("---")
    return "\n".join(out) + "\n"


def _dof_iso(f):
    d, m, a = f.split("/")
    return f"{a}-{m}-{d}"


def archivo_decreto(anio, clave, url, fecha_dof, titulo, parrafos, notas, hoy):
    codigo, fecha, tipo, estatus, desc = EDICIONES[anio]["fuentes"][clave]
    cuerpo = [f"# {titulo.rstrip('.')}", "", f"> {AVISO}", ""] + [p + "\n" for p in parrafos]
    if notas:
        cuerpo += ["## Notas del DOF", ""] + [f"- {n}" for n in notas] + [""]
    cuerpo_t = "\n".join(cuerpo).rstrip() + "\n"
    fm = _fm({"documento": desc, "id": clave, "tipo": tipo, "titulo": titulo.rstrip("."), "publicado_dof": _dof_iso(fecha_dof),
              "nota_dof": codigo, "fuente_url": url, "fecha_descarga": hoy, "sha256_texto": sha256_texto("\n".join(parrafos)),
              "estatus": estatus, "vigencia_anio": anio})
    return fm + "\n" + cuerpo_t, sha256_texto("\n".join(parrafos))


def construir(textos, urls, hoy, anio):
    """textos: {clave: partir_nota(...)}; devuelve ({ruta_relativa: contenido}, errores)."""
    ed, cons_id, aviso = EDICIONES[anio], consolidado_id(anio), aviso_vigente(anio)
    fuentes, reforma = ed["fuentes"], ed["reforma"]
    secciones, err = consolidar(textos["decreto-2024-05-01"][2], textos[reforma][2], anio)
    err += verificar(textos, secciones, anio)
    if err:
        return {}, err
    archivos, hashes = {}, {}
    for clave in fuentes:
        f, t, ps, ns = textos[clave]
        contenido, h = archivo_decreto(anio, clave, urls[clave], f, t, ps, ns, hoy)
        archivos[f"{clave}.md"] = contenido
        hashes[clave] = h
    cons = texto_consolidado(secciones, anio)
    fm = _fm({"documento": f"Subsidio para el empleo, texto vigente en {anio} (consolidado por leyes-mx)", "id": cons_id, "tipo": "consolidado",
              "titulo": f"Decreto que otorga el subsidio para el empleo, con la reforma de {fecha_reforma(anio)}", "vigencia_anio": anio,
              "construido_de": ["decreto-2024-05-01", reforma], "fecha_descarga": hoy,
              "sha256_texto": sha256_texto(cons), "estatus": "vigente", "aviso": aviso})
    archivos[f"{cons_id}.md"] = fm + "\n" + cons
    meta = {
        "documento": "Subsidio para el empleo (decreto del 01-05-2024 y sus reformas)", "tipo": "decreto_spe", "vigencia_anio": anio,
        "estatus": "vigente", "fecha_descarga": hoy, "aviso": AVISO,
        "fundamento": "LISR art. 96 (el subsidio se aplica contra el ISR a cargo); LISR art. 94, primer párrafo y fracción I",
        f"parametros_{anio}": ed["parametros"],
        "uma": {str(a): {k: v for k, v in d.items() if k != "archivo"} | {"fuente_url": urls[d["archivo"]], "fuente_archivo": f"{d['archivo']}.md"} for a, d in uma_de(anio).items()},
        "calculo_derivado": calculo_derivado(anio),
        "no_verificado": [f"Modificaciones al decreto publicadas después del {fecha_reforma(anio)}: no se encontraron, pero la búsqueda no es exhaustiva; "
                          "revisar el DOF antes de afirmar que no hay."]
                         + ([] if anio in UMA else [f"UMA {anio}: el INEGI aún no la publica (entra en vigor el 1 de febrero de {anio}). En enero se usa la UMA {anio - 1}."]),
        "documentos": [{"id": c, "tipo": fuentes[c][2], "publicado_dof": _dof_iso(fuentes[c][1]), "nota_dof": fuentes[c][0], "fuente_url": urls[c],
                        "sha256_texto": hashes[c], "estatus": fuentes[c][3]} for c in fuentes]
                      + [{"id": cons_id, "tipo": "consolidado", "sha256_texto": sha256_texto(cons), "estatus": "vigente"}],
    }
    archivos["_meta.json"] = json.dumps(meta, ensure_ascii=False, indent=2) + "\n"
    idx = [f"# Subsidio para el empleo {anio}", "", f"> {AVISO}", "", f"> {aviso}", "",
           "Subsidio mensual contra el ISR del art. 96 de la LISR: tope de ingresos mensuales y una cuota igual a un porcentaje del valor "
           f"mensual de la UMA. Parámetros {anio} en `_meta.json` (`parametros_{anio}`).", "", "| Archivo | Qué es | Estatus |", "|---|---|---|"]
    for c, (cod, fe, tipo, est, desc) in fuentes.items():
        idx.append(f"| [{c}.md]({c}.md) | {desc} | {est} |")
    idx.append(f"| [{cons_id}.md]({cons_id}.md) | Texto consolidado (armado por este proyecto) | vigente |")
    archivos["_indice.md"] = "\n".join(idx) + "\n"
    return archivos, []


def extraer(anio, destino=None, escribir=True, hoy=None):
    """Descarga las notas de la edición, verifica y escribe. Devuelve (errores, archivos)."""
    hoy = hoy or date.today().isoformat()
    textos, urls = {}, {}
    fuentes = EDICIONES[anio]["fuentes"]
    with ThreadPoolExecutor(max_workers=3) as ex:  # el DOF es lento: las notas se bajan de tres en tres
        bajadas = dict(zip(fuentes, ex.map(lambda f: descargar_nota(f[0], f[1]), fuentes.values())))
    for clave, (codigo, fecha, *_r) in fuentes.items():
        url, t = bajadas[clave]
        urls[clave] = url
        textos[clave] = partir_nota(t)
        if _dof_iso(textos[clave][0]) != _dof_iso(fecha):
            return [f"{clave}: la nota dice DOF {textos[clave][0]} y se esperaba {fecha}"], {}
    archivos, err = construir(textos, urls, hoy, anio)
    if err or not escribir:
        return err, archivos
    dest = Path(destino) if destino else RAIZ / directorio(anio)
    dest.mkdir(parents=True, exist_ok=True)
    for ruta, cont in archivos.items():
        (dest / ruta).write_text(cont, encoding="utf-8")
    return [], archivos


# ------------------------------------------------------------------------------------------------ validación

def _leer(ruta):
    t = ruta.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", t, re.S)
    fm = {}
    if m:
        for ln in m.group(1).split("\n"):
            k, _, v = ln.partition(": ")
            try:
                fm[k] = json.loads(v)
            except ValueError:
                fm[k] = v
    return fm, t[m.end():] if m else t


def anios_disponibles(raiz=None):
    base = Path(raiz or RAIZ) / "decretos"
    return sorted(int(p.name) for p in base.glob("*") if p.name.isdigit() and (p / "spe").is_dir()) if base.is_dir() else []


def validar(raiz=None):
    """(errores, avisos) sobre cada decretos/<año>/spe/ ya escrito; no usa la red."""
    err, avisos = [], []
    for anio in anios_disponibles(raiz):
        if anio not in EDICIONES:
            err.append(f"{directorio(anio)}: el año no está en EDICIONES (leyes_mx/spe.py)")
            continue
        e, a = _validar_anio(Path(raiz or RAIZ), anio)
        err += e
        avisos += a
    return err, avisos


def _validar_anio(raiz, anio):
    ed, cons_id, pref = EDICIONES[anio], consolidado_id(anio), directorio(anio)
    d = raiz / pref
    if not d.is_dir():
        return [], []
    err, avisos = [], []
    meta_p = d / "_meta.json"
    if not meta_p.is_file():
        return [f"{pref}: falta _meta.json"], []
    meta = json.loads(meta_p.read_text(encoding="utf-8"))
    textos = {}
    for clave in ed["fuentes"]:
        p = d / f"{clave}.md"
        if not p.is_file():
            err.append(f"{pref}: falta {clave}.md")
            continue
        fm, cuerpo = _leer(p)
        parrafos = [x.strip() for x in cuerpo.split("\n") if x.strip()]
        # la verificación del hash se hace sobre los párrafos del DOF, que son lo que guarda el front matter
        ini = next((i for i, x in enumerate(parrafos) if x.startswith("> ")), -1)
        fin = next((i for i, x in enumerate(parrafos) if x == "## Notas del DOF"), len(parrafos))
        ps = parrafos[ini + 1:fin]
        if sha256_texto("\n".join(ps)) != fm.get("sha256_texto"):
            err.append(f"{pref}/{clave}.md: el sha256 del texto no coincide con el front matter (¿se editó a mano?)")
        textos[clave] = ("", fm.get("titulo", ""), ps, [])
    if err:
        return err, avisos
    secciones, e2 = consolidar(textos["decreto-2024-05-01"][2], textos[ed["reforma"]][2], anio)
    err += e2 + verificar(textos, secciones, anio)
    if not err:
        esperado = texto_consolidado(secciones, anio)
        _, cons = _leer(d / f"{cons_id}.md") if (d / f"{cons_id}.md").is_file() else ({}, "")
        if cons.strip() != esperado.strip():
            err.append(f"{pref}/{cons_id}.md no es el que resulta de los decretos (regenerar con scripts/extraer_spe.py)")
    if meta.get(f"parametros_{anio}") != ed["parametros"]:
        err.append(f"{pref}/_meta.json: parametros_{anio} no coincide con los verificados contra el decreto")
    if meta.get("calculo_derivado") != calculo_derivado(anio):
        err.append(f"{pref}/_meta.json: calculo_derivado no coincide con el cálculo")
    return err, avisos
