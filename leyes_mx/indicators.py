"""Economic indicators used next to the law: INPC, UMA and minimum wages. Data in indicadores/<id>.json.

Unlike laws they have no "edition per year": each file is a single series and every value carries its own period or start date.
Sources, all official:
  - INPC: 1969-01 to 2018-07 from the DOF table that rebased the series (INEGI, note 5538666, 12 decimals); from 2018-08 on, the
    INEGI series as republished by Banco de México (SIE, table CP154, 3 decimals). Both are compared month by month where they overlap.
  - UMA: the DOF notes already stored in decretos/<year>/spe (values in spe.UMA).
  - Minimum wages: CONASAMI resolutions in the DOF (general, northern border zone and professional wages).
"""
import datetime as dt
import html
import json
import re
import subprocess
import tempfile
import zipfile
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from . import spe

ROOT = spe.RAIZ
FOLDER = "indicadores"
MONTHS = ("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre")
INPC_DOF_NOTE = ("5538666", "21/09/2018")
INPC_DOF_LAST = "2018-07"
BANXICO_URL = "https://www.banxico.org.mx/SieInternet/consultarDirectorioInternetAction.do?sector=8&accion=consultarCuadro&idCuadro=CP154&locale=es"
BANXICO_MAX_MONTHS = 250  # the export rejects more than 253 observations per request
# year in force -> DOF note of the CONASAMI resolution
WAGE_NOTES = {2026: ("5775534", "09/12/2025"), 2027: ("5808309", "21/12/2026")}
PROFESSIONS = 61
NOTICE = "Dato informativo copiado de la fuente oficial que se cita; la fuente oficial prevalece."


def _iso(dmy):
    return "-".join(reversed(dmy.split("/")))


def _money(value):
    return str(Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def next_period(period):
    year, month = map(int, period.split("-"))
    return f"{year + month // 12}-{month % 12 + 1:02d}"


# ------------------------------------------------------------------------------------------------ INPC

def parse_dof_inpc(text):
    """{"YYYY-MM": value as printed} from the DOF table: a header row of years, then one row per month."""
    values, years, month, column = {}, [], None, 0
    for token in text[text.index("nueva base,"):].split():
        if re.fullmatch(r"(19|20)\d\d", token):
            if month:
                years, month = [], None
            years.append(token)
        elif token in MONTHS and years:
            month, column = MONTHS.index(token) + 1, 0
        elif month and re.fullmatch(r"\d+\.\d{12}", token) and column < len(years):
            values[f"{years[column]}-{month:02d}"] = token
            column += 1
        elif not month:
            years = []  # a year mentioned in the paragraph above the table is not a header
        elif not re.match(r"[\d.]", token):
            break  # first word after the table
    return values


def parse_banxico_xlsx(path):
    """{"YYYY-MM": value} of the headline INPC row in an export of table CP154."""
    with zipfile.ZipFile(path) as z:
        shared = [html.unescape(re.sub(r"<[^>]+>", "", s)) for s in re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode("utf-8"), re.S)]
        sheet = z.read("xl/worksheets/sheet1.xml").decode("utf-8")
    rows = []
    for row in re.findall(r"<row.*?</row>", sheet, re.S):
        cells = re.findall(r"<c .*?(?:</c>|/>)", row, re.S)
        rows.append([shared[int(re.search(r"<v>(.*?)</v>", c, re.S).group(1))] if 't="s"' in c else re.sub(r"<[^>]+>", "", c) for c in cells])
    if not any("Base 2Q Jul 2018" in c for r in rows[:5] for c in r):
        raise ValueError("Banxico: el cuadro CP154 ya no dice base 2Q Jul 2018 (¿cambio de base?)")
    header = next(r for r in rows if len(r) > 1 and re.fullmatch(r"[A-Z][a-z]{2} \d{4}", r[1]))
    series = next(r for r in rows if "Precios al Consumidor (INPC)" in r[0])
    short = [m[:3] for m in MONTHS]
    return {f"{h[4:]}-{short.index(h[:3]) + 1:02d}": v for h, v in zip(header[1:], series[1:])}


def download_banxico(first, last):
    """INPC values between two (year, month) pairs, in as many requests as the export limit needs."""
    def millis(index):
        return int(dt.datetime(index // 12, index % 12 + 1, 1, 12, tzinfo=dt.timezone.utc).timestamp() * 1000)
    start, end, values = first[0] * 12 + first[1] - 1, last[0] * 12 + last[1] - 1, {}
    with tempfile.TemporaryDirectory() as tmp:
        while start <= end:
            stop = min(start + BANXICO_MAX_MONTHS - 1, end)
            path = Path(tmp) / "cp154.xlsx"
            url = f"{BANXICO_URL}&formatoXLS.x=1&fechaInicio={millis(start)}&fechaFin={millis(stop)}"
            subprocess.run(["curl", "-sfL", "--max-time", "90", "-A", "Mozilla/5.0", url, "-o", str(path)], check=True)
            values.update(parse_banxico_xlsx(path))
            start = stop + 1
    return values


def build_inpc(today):
    url, text = spe.descargar_nota(*INPC_DOF_NOTE)
    dof = parse_dof_inpc(text)
    banxico = download_banxico((1971, 1), (today.year, today.month))
    overlap = sorted(set(dof) & set(banxico))
    different = [p for p in overlap if abs(Decimal(dof[p]) - Decimal(banxico[p])) > Decimal("0.00051")]
    if different or len(overlap) < 500:
        raise ValueError(f"INPC: el DOF y Banxico no coinciden en {different[:5]} ({len(overlap)} meses comparados)")
    values = {**dof, **{p: v for p, v in banxico.items() if p > INPC_DOF_LAST}}
    values = dict(sorted(values.items()))
    return {
        "id": "inpc", "nombre": "Índice Nacional de Precios al Consumidor (INPC), mensual", "publica": "INEGI",
        "base": "segunda quincena de julio de 2018 = 100", "fundamento": "CFF arts. 17-A, 20 y 20-Bis",
        "fecha_descarga": today.isoformat(), "primer_mes": min(values), "ultimo_mes": max(values),
        "fuentes": [
            {"desde": min(dof), "hasta": INPC_DOF_LAST, "fuente": f"INEGI, DOF {_iso(INPC_DOF_NOTE[1])} (serie histórica con la base 2018)", "url": url},
            {"desde": next_period(INPC_DOF_LAST), "hasta": max(values), "fuente": "INEGI, serie republicada por el Banco de México (SIE, cuadro CP154)", "url": BANXICO_URL},
        ],
        "nota": f"{len(overlap)} meses de las dos fuentes se compararon y coinciden a tres decimales.",
        "aviso": NOTICE, "valores": values,
    }


# ------------------------------------------------------------------------------------------------- UMA

def build_uma(today):
    values = {}
    for year, uma in sorted(spe.UMA.items()):
        code, date = next(ed["fuentes"][uma["archivo"]][:2] for ed in spe.EDICIONES.values() if uma["archivo"] in ed["fuentes"])
        values[str(year)] = {**{k: uma[k] for k in ("diario", "mensual", "anual")}, "vigente_desde": uma["vigente_desde"], "vigente_hasta": f"{year + 1}-01-31",
                             "publicado_dof": _iso(date), "fuente_url": spe.URL_NOTA.format(codigo=code, fecha=date)}
    return {"id": "uma", "nombre": "Unidad de Medida y Actualización (UMA)", "publica": "INEGI", "fecha_descarga": today.isoformat(),
            "nota": "Cada valor rige del 1 de febrero al 31 de enero siguiente: en enero se usa la UMA del año anterior.", "aviso": NOTICE, "valores": values}


# --------------------------------------------------------------------------------------- minimum wages

def parse_wage_resolution(text, year):
    flat = re.sub(r"\s+", " ", re.sub(r"\$", " $", text))

    def find(pattern, what):
        m = re.search(pattern, flat)
        if not m:
            raise ValueError(f"salario mínimo {year}: no se encontró {what}")
        return m

    if f"de enero de {year}" not in flat[:1500]:
        raise ValueError(f"salario mínimo {year}: la nota no es la resolución de ese año")
    general = find(r"Zona del Salario Mínimo General \(ZSMG\), con lo que será de ([\d.]+) pesos", "el salario general").group(1)
    border = find(r"Frontera Norte \(ZLFN\), con lo que será de ([\d.]+) pesos", "el salario de la frontera").group(1)
    monthly = find(r"equivale a ([\d,.]+) pesos mensuales para la ZSMG y ([\d,.]+) pesos mensuales para la ZLFN", "el equivalente mensual")
    municipalities = find(r"integrada por los siguientes municipios: (.+?, en el Estado de Tamaulipas)\.", "los municipios de la frontera").group(1)
    table = flat[find(r"PROFESIONALES QUE ESTARÁN VIGENTES", "la tabla de profesionales").end():]
    rows = re.findall(r"(?<![\d.])(\d{1,2}) ([^$]+?) \$([\d.]+) \$([\d.]+)", table[table.index("General**"):table.index("*/")])
    return {
        "vigente_desde": f"{year}-01-01", "vigente_hasta": f"{year}-12-31",
        "general": {"diario": general, "mensual": monthly.group(1).replace(",", "")},
        "frontera_norte": {"diario": border, "mensual": monthly.group(2).replace(",", ""), "municipios": municipalities},
        "profesionales": [{"numero": int(n), "oficio": name.strip(), "general": g, "frontera_norte": b} for n, name, b, g in rows],
    }


def build_wages(today):
    values = {}
    for year, (code, date) in sorted(WAGE_NOTES.items()):
        url, text = spe.descargar_nota(code, date)
        values[str(year)] = {**parse_wage_resolution(text, year), "publicado_dof": _iso(date), "fuente_url": url}
    return {"id": "salario-minimo", "nombre": "Salarios mínimos generales y profesionales", "publica": "CONASAMI", "fundamento": "LFT arts. 90 a 97 y 570",
            "fecha_descarga": today.isoformat(), "nota": "Pesos diarios. El equivalente mensual es el de la resolución: diario x 365 / 12.", "aviso": NOTICE, "valores": values}


# --------------------------------------------------------------------------------------- build and check

BUILDERS = {"inpc": build_inpc, "uma": build_uma, "salario-minimo": build_wages}


def check(data):
    """Errors in one indicator file (no network)."""
    errors, values = [], data["valores"]
    if data["id"] == "inpc":
        periods = list(values)
        if periods[0] != "1969-01" or any(next_period(a) != b for a, b in zip(periods, periods[1:])):
            errors.append("inpc: la serie no es continua desde 1969-01")
        if data["ultimo_mes"] != periods[-1]:
            errors.append("inpc: ultimo_mes no coincide con la serie")
        for p, v in values.items():
            if not re.fullmatch(r"\d+\.\d{12}" if p <= INPC_DOF_LAST else r"\d{3}\.\d{1,3}", v):
                errors.append(f"inpc {p}: valor {v!r} con forma inesperada")
        jumps = [b for a, b in zip(periods, periods[1:]) if not Decimal("0.97") < Decimal(values[b]) / Decimal(values[a]) < Decimal("1.17")]
        if jumps:
            errors.append(f"inpc: variación mensual fuera de rango en {jumps[:5]}")
    elif data["id"] == "uma":
        if set(values) != {str(y) for y in spe.UMA}:
            errors.append("uma: años distintos a los de spe.UMA; correr scripts/extraer_indicadores.py uma")
        for y, v in values.items():
            if any(v[k] != spe.UMA.get(int(y), {}).get(k) for k in ("diario", "mensual", "anual")):
                errors.append(f"uma {y}: no coincide con decretos/<año>/spe")
            if _money(Decimal(v["diario"]) * Decimal("30.4")) != v["mensual"] or _money(Decimal(v["mensual"]) * 12) != v["anual"]:
                errors.append(f"uma {y}: la aritmética diario/mensual/anual no cuadra")
    elif data["id"] == "salario-minimo":
        for y, v in values.items():
            for zone in ("general", "frontera_norte"):
                if _money(Decimal(v[zone]["diario"]) * 365 / 12) != v[zone]["mensual"]:
                    errors.append(f"salario mínimo {y} {zone}: el mensual no es diario x 365 / 12")
            if [p["numero"] for p in v["profesionales"]] != list(range(1, PROFESSIONS + 1)):
                errors.append(f"salario mínimo {y}: la tabla de profesionales no trae los {PROFESSIONS} oficios en orden")
            for p in v["profesionales"]:
                if Decimal(p["general"]) < Decimal(v["general"]["diario"]) or Decimal(p["frontera_norte"]) < Decimal(v["frontera_norte"]["diario"]):
                    errors.append(f"salario mínimo {y}: {p['oficio']} por debajo del general")
    return errors


def load(indicator, root=None):
    return json.loads((Path(root or ROOT) / FOLDER / f"{indicator}.json").read_text(encoding="utf-8"))


def validate(root=None):
    """(errors, notices) of every stored indicator."""
    errors, notices = [], []
    for indicator in BUILDERS:
        if not (Path(root or ROOT) / FOLDER / f"{indicator}.json").exists():
            errors.append(f"falta {FOLDER}/{indicator}.json")
            continue
        data = load(indicator, root)
        errors += check(data)
        notices.append(f"{indicator}: {len(data['valores'])} valores, de {min(data['valores'])} a {max(data['valores'])}")
    return errors, notices


def extract(indicators=None, write=True, today=None, root=None):
    """Download, check and (if everything holds) write. Returns the data by id; raises ValueError on any inconsistency."""
    today = today or dt.date.today()
    built = {i: BUILDERS[i](today) for i in (indicators or BUILDERS)}
    errors = [e for d in built.values() for e in check(d)]
    for i, data in built.items():  # a published value should not change by itself
        path = Path(root or ROOT) / FOLDER / f"{i}.json"
        if path.exists():
            old = load(i, root)["valores"]
            errors += [f"{i} {k}: ya no coincide con el valor guardado" for k in old if data["valores"].get(k) != old[k]]
    if errors:
        raise ValueError("; ".join(errors[:10]))
    if write:
        folder = Path(root or ROOT) / FOLDER
        folder.mkdir(exist_ok=True)
        for i, data in built.items():
            (folder / f"{i}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return built
