"""Tablas que el PDF de la Cámara trae como imagen (pdftotext no las ve).

Se guardan aparte en tablas/<anio>/<SIGLA>/tablas.json (el pipeline regenera leyes/ completo,
así que nada manual puede vivir ahí) y se inyectan al construir cada artículo.
"""
import json
import re
import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def cargar(sigla, anio, raiz=None):
    """(datos, carpeta) de las tablas de una ley en un año. Si ese año no tiene carpeta propia se usan las del año anterior más
    reciente: una tabla transcrita sigue valiendo mientras la ley no la cambie (y si su ancla ya no está en el texto, inyectar falla)."""
    base = Path(raiz or RAIZ) / "tablas"
    anios = sorted((int(p.name) for p in base.glob("*") if p.name.isdigit() and int(p.name) <= int(anio)
                    and (p / sigla.upper() / "tablas.json").exists()), reverse=True)
    ruta = base / str(anios[0] if anios else anio) / sigla.upper() / "tablas.json"
    if not ruta.exists():
        return None, ruta.parent
    return json.loads(ruta.read_text(encoding="utf-8")), ruta.parent


def _num(s):
    return float(s.replace(",", ""))


def verificar_tarifa(t):
    """Devuelve lista de errores: rangos contiguos y cuota fija recalculada desde la fila previa."""
    errs, f = [], t["filas"]
    for i in range(1, len(f)):
        pi, ps, pc, pr = f[i - 1]
        ni, _ns, nc, _nr = f[i]
        if abs(_num(ni) - (_num(ps) + 0.01)) > 0.005:
            errs.append(f"{t['id']} fila {i+1}: límite inferior {ni} no sigue a {ps}")
        esp = _num(pc) + (_num(ps) - _num(pi)) * _num(pr) / 100
        if abs(esp - _num(nc)) > 0.02:
            errs.append(f"{t['id']} fila {i+1}: cuota fija {nc}, recalculada {esp:.2f}")
    return errs


def _val(s):
    """Número de una celda: quita $, % y comas; 'N o más' y similares toman el primer número."""
    m = re.search(r"-?\d[\d,]*\.?\d*", s.replace("$", ""))
    return float(m.group(0).replace(",", "")) if m else None


def verificar_lineal_por_fila(t):
    """Cada fila (tras la etiqueta) es una progresión lineal entre su primer y último valor (tolerancia de redondeo)."""
    errs, tol = [], t.get("tolerancia", 0.0015)
    for f in t["filas"]:
        v = [_val(x) for x in f[1:]]
        n = len(v) - 1
        for k in range(1, n):
            esp = v[0] + k * (v[n] - v[0]) / n
            if abs(esp - v[k]) > tol:
                errs.append(f"{t['id']} fila {f[0]!r} columna {k + 1}: {v[k]} vs lineal {esp:.4f}")
    return errs


def verificar_matriz_pension(t):
    """Pensión garantizada: cada fila lineal en semanas (tolerancia 1 peso) y creciente con la edad y con el salario."""
    errs, tol = [], t.get("tolerancia", 1.0)
    filas = t["filas"]
    for f in filas:
        v = [_val(x) for x in f[2:]]
        n = len(v) - 1
        for k in range(1, n):
            esp = v[0] + k * (v[n] - v[0]) / n
            if abs(esp - v[k]) > tol:
                errs.append(f"{t['id']} {f[0]} / {f[1]} columna {k + 1}: {v[k]} vs lineal {esp:.1f}")
    for i in range(1, len(filas)):
        a, b = filas[i - 1], filas[i]
        for k in range(2, len(b)):
            if _val(b[k]) < _val(a[k]):
                errs.append(f"{t['id']} {b[0]} / {b[1]} columna {k - 1}: {b[k]} es menor que la fila anterior {a[k]}")
    return errs


def verificar_progresion(t):
    """Filas que son progresiones aritméticas de paso fijo (semanas de cotización por año)."""
    errs, paso = [], t["paso"]
    for i, f in enumerate(t["filas"]):
        v = [_val(x) for x in f[1:]]
        for k in range(1, len(v)):
            if abs(v[k] - v[k - 1] - paso) > 1e-9:
                errs.append(f"{t['id']} fila {f[0]!r} columna {k + 1}: paso {v[k] - v[k - 1]} != {paso}")
        if i and abs(v[0] - _val(t["filas"][i - 1][1]) - paso) > 1e-9:
            errs.append(f"{t['id']} fila {f[0]!r}: no sube {paso} respecto a la anterior")
    return errs


def verificar_monotona(t):
    """Valores (última columna) que bajan fila a fila: cuota social por rango salarial."""
    v = [_val(f[-1]) for f in t["filas"]]
    errs = [f"{t['id']} fila {i + 1}: {v[i]} no es menor que {v[i - 1]}" for i in range(1, len(v)) if v[i] >= v[i - 1]]
    if "escalon" in t:  # si la tabla baja siempre lo mismo, se exige
        errs += [f"{t['id']} fila {i + 1}: baja {v[i - 1] - v[i]:.2f} y el escalón es {t['escalon']}"
                 for i in range(1, len(v)) if abs((v[i - 1] - v[i]) - t["escalon"]) > 1e-9]
    return errs


def verificar_deduccion_por_anios(t):
    """Por ciento deducible por años transcurridos: en cada fila los valores bajan hasta 0 y cada baja es menor o igual que la
    anterior (curva convexa, tolerancia de redondeo); en cada columna suben al bajar el por ciento ya deducido."""
    errs, tol = [], t.get("tolerancia", 0.021)
    filas = [[_val(x) for x in f] for f in t["filas"]]
    for f in filas:
        v = f[1:]
        if len(v) != len(t["columnas"]) - 1:
            errs.append(f"{t['id']} fila {f[0]:g}: {len(v)} valores y {len(t['columnas']) - 1} columnas")
            continue
        bajas = [a - b for a, b in zip(v, v[1:])]
        for k, (a, b) in enumerate(zip(v, v[1:])):
            if b > a or (a == b and a != 0):
                errs.append(f"{t['id']} fila {f[0]:g} columna {k + 2}: {b} no baja respecto a {a}")
        for k, (a, b) in enumerate(zip(bajas, bajas[1:])):
            if b > a + tol:
                errs.append(f"{t['id']} fila {f[0]:g} columna {k + 3}: baja {b:.2f} y la anterior fue {a:.2f}")
    for a, b in zip(filas, filas[1:]):
        if b[0] >= a[0]:
            errs.append(f"{t['id']}: la fila {b[0]:g} debería ser menor que {a[0]:g}")
        errs += [f"{t['id']} fila {b[0]:g} columna {k + 1}: {y} es menor que en la fila {a[0]:g} ({x})"
                 for k, (x, y) in enumerate(zip(a[1:], b[1:])) if y < x]
    return errs


def verificar_filas_compartidas(datos):
    """Tablas con el mismo "grupo": las filas con igual primera celda deben ser idénticas (corroboración cruzada de la transcripción)."""
    errs, vistas = [], {}
    for t in (datos or {}).get("tablas", []):
        for f in t.get("filas", []) if t.get("grupo") else []:
            previo = vistas.setdefault((t["grupo"], f[0]), (t["id"], f))
            if previo[1] != f:
                errs.append(f"{t['id']} fila {f[0]}: distinta de la misma fila en {previo[0]}")
    return errs


_VERIFICADORES = {
    "deduccion-por-anios": verificar_deduccion_por_anios,
    "tarifa": verificar_tarifa,
    "lineal-por-fila": verificar_lineal_por_fila,
    "matriz-pension": verificar_matriz_pension,
    "progresion": verificar_progresion,
    "monotona-decreciente": verificar_monotona,
}


def verificar(t):
    """Despacha según t['tipo'] (por omisión 'tarifa'). Un tipo desconocido es un error, no un pase."""
    f = _VERIFICADORES.get(t.get("tipo", "tarifa"))
    if f is None:
        return [f"{t['id']}: tipo de verificación desconocido {t.get('tipo')!r}"]
    return f(t)


def a_markdown(t):
    if t.get("solo_imagen"):
        return f"**{t['titulo']}** (imagen del PDF, sin transcribir): ![{t['titulo']}](tablas/{t['imagen']})"
    cab = "| " + " | ".join(t["columnas"]) + " |\n|" + "---|" * len(t["columnas"]) + "\n"
    filas = "".join("| " + " | ".join(r) + " |\n" for r in t["filas"])
    return (f"**{t['titulo']}** (el PDF la publica como imagen; transcrita y verificada, "
            f"imagen original: tablas/{t['imagen']})\n\n{cab}{filas}")


def inyectar(articulo_id, cuerpo, datos, estricto=True, excluir=()):
    """Inserta cada tabla justo después del párrafo que contiene su ancla. Devuelve (cuerpo, [ids]).

    Varias tablas con la misma ancla quedan en el orden en que aparecen en tablas.json.
    Con estricto=False (transitorios, que se trocean por decreto) una ancla que no está en este
    bloque se ignora en lugar de fallar, y las tablas de `excluir` ya se colocaron en otro bloque.
    """
    puestas = []
    for t in (datos or {}).get("tablas", []):
        if t["articulo"] != articulo_id or t.get("solo_imagen") or t["id"] in excluir:
            continue
        if not t.get("ancla"):
            continue
        parrafos = cuerpo.split("\n\n")
        for i, p in enumerate(parrafos):
            if t["ancla"] in p:
                j = i + 1
                while j < len(parrafos) and parrafos[j].startswith("**") and "transcrita y verificada" in parrafos[j]:
                    j += 1
                parrafos.insert(j, a_markdown(t).rstrip())
                puestas.append(t["id"])
                break
        else:
            if estricto:
                raise ValueError(f"ancla no encontrada en art. {articulo_id}: {t['ancla']!r}")
        cuerpo = "\n\n".join(parrafos)
    return cuerpo, puestas


def aplicar_formulas(articulo_id, cuerpo, datos):
    """Sustituye texto que pdftotext desordena o pierde (fórmulas en imagen, símbolos de variables) por su
    transcripción en LaTeX. Cada entrada de datos["formulas"] es de este artículo y lleva:

    - "buscar": texto exacto que debe aparecer UNA sola vez en el cuerpo; o bien
    - "desde" y "hasta": desde el inicio de "desde" hasta el final del párrafo que contiene a "hasta"
      (los dos únicos, en ese orden); sirve para quitar un bloque desordenado de varias líneas;
    - "reemplazar": el texto nuevo ($...$ en línea, $$...$$ en bloque).

    Falla (ValueError) si algo no aparece o aparece más de una vez: un cambio en el PDF no pasa en silencio.
    Devuelve (cuerpo, [ids]).
    """
    puestas = []
    for f in (datos or {}).get("formulas", []):
        if f["articulo"] != articulo_id:
            continue
        if "buscar" in f:
            if cuerpo.count(f["buscar"]) != 1:
                raise ValueError(f"fórmula {f['id']} (art. {articulo_id}): 'buscar' aparece {cuerpo.count(f['buscar'])} veces: {f['buscar']!r}")
            cuerpo = cuerpo.replace(f["buscar"], f["reemplazar"])
        else:
            if cuerpo.count(f["desde"]) != 1:
                raise ValueError(f"fórmula {f['id']} (art. {articulo_id}): 'desde' aparece {cuerpo.count(f['desde'])} veces: {f['desde']!r}")
            i = cuerpo.index(f["desde"])
            if cuerpo.count(f["hasta"], i) < 1:
                raise ValueError(f"fórmula {f['id']} (art. {articulo_id}): 'hasta' no aparece tras 'desde': {f['hasta']!r}")
            j = cuerpo.index(f["hasta"], i)
            fin = cuerpo.find("\n\n", j)
            fin = len(cuerpo) if fin < 0 else fin
            cuerpo = cuerpo[:i] + f["reemplazar"] + cuerpo[fin:]
        puestas.append(f["id"])
    return cuerpo, puestas


_DELIMITADORES = [("{", "}"), ("(", ")"), ("[", "]")]


def verificar_formulas(datos):
    """Errores de forma de las transcripciones LaTeX: ids repetidos, $ sin cerrar, llaves y \\left/\\right desbalanceados."""
    errs, vistos = [], set()
    for f in (datos or {}).get("formulas", []):
        i = f.get("id", "?")
        if i in vistos:
            errs.append(f"fórmula {i}: id repetido")
        vistos.add(i)
        txt = f["reemplazar"]
        if txt.count("$") % 2:
            errs.append(f"fórmula {i}: número impar de $")
        limpio = re.sub(r"\\[{}()\[\]]", "", txt)
        if limpio.count("{") != limpio.count("}"):
            errs.append(f"fórmula {i}: llaves desbalanceadas")
        if len(re.findall(r"\\left\b", txt)) != len(re.findall(r"\\right\b", txt)):
            errs.append(f"fórmula {i}: \\left y \\right no coinciden")
        if len(re.findall(r"\\begin\{", txt)) != len(re.findall(r"\\end\{", txt)):
            errs.append(f"fórmula {i}: \\begin y \\end no coinciden")
    return errs


def copiar_imagenes(datos, carpeta_tablas, dest):
    if not datos:
        return
    (dest / "tablas").mkdir(exist_ok=True)
    for t in datos["tablas"]:
        shutil.copy2(carpeta_tablas / t["imagen"], dest / "tablas" / t["imagen"])


def bloque_transitorios(datos, colocadas=()):
    sol = [t for t in (datos or {}).get("tablas", []) if t["articulo"] == "transitorios" and t["id"] not in colocadas]
    if not sol:
        return ""
    return "\n## Tablas del PDF publicadas solo como imagen\n\n" + "\n\n".join(a_markdown(t) for t in sol) + "\n"
