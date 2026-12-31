// Lee, en tiempo de build, lo que hay en el repo: leyes/<año>/<SIGLA>/_meta.json (por versiones.js), fuentes.json y proyectos/<año>/estado.json.
// Nada se escribe a mano en la página. Requiere que el build vea la raíz del repo (carpeta superior a sitio/).
import fs from "node:fs";
import path from "node:path";
import * as versiones from "../../../npm/src/versiones.js";  // único punto que resuelve leyes/<año>/<SIGLA> (capas que heredan)

const RAIZ = path.resolve(process.cwd(), "..");

function leer(rel) {
  const p = path.join(RAIZ, rel);
  if (!fs.existsSync(p)) throw new Error(`No se encontró ${rel} en ${RAIZ}. El build de sitio/ necesita ver el repo completo (en Vercel: "Include source files outside of the Root Directory" activado, que es el valor por defecto).`);
  return JSON.parse(fs.readFileSync(p, "utf8"));
}

/** Year in force on the build date: the latest not after today (the next year's data can be in the repo before January 1). */
function yearInForce(years) {
  const list = years.map(Number), past = list.filter((y) => y <= new Date().getFullYear());
  return past.length ? Math.max(...past) : Math.min(...list);
}

/** Every year with law text in the repo. */
export function availableYears() {
  return versiones.anios(RAIZ);
}

/** Ordenamientos en el año vigente el día del build (los demás años están en el repo y en la base, pero no se suman aquí). */
export function leyes() {
  const fuentes = leer("fuentes.json").leyes;
  const res = [];
  for (const anio of [yearInForce(versiones.anios(RAIZ))]) {
    for (const sigla of versiones.siglas(RAIZ, anio)) {
      const meta = versiones.capa(RAIZ, sigla, anio).meta;
      const f = fuentes.find((x) => x.sigla === meta.sigla);
      res.push({ sigla: meta.sigla, nombre: meta.nombre_oficial, tipo: f?.tipo ?? meta.tipo, anio: meta.vigencia_anio, reforma: meta.ultima_reforma_dof,
        articulos: meta.articulos_extraidos, descarga: meta.fecha_descarga, advertencias: (meta.advertencias || []).length });
    }
  }
  return res;
}

export function reforma() {
  const base = path.join(RAIZ, "proyectos");
  if (!fs.existsSync(base)) return null;
  const anios = fs.readdirSync(base).filter((n) => /^\d+$/.test(n) && fs.existsSync(path.join(base, n, "estado.json"))).sort();
  if (!anios.length) return null;
  const e = leer(path.join("proyectos", anios[anios.length - 1], "estado.json"));
  const pub = (e.hitos || []).find((h) => h.hito === "publicado_dof" && h.confirmado && h.fecha);
  return { anio: e.anio, actualizado: e.actualizado, resumen: e.resumen, esLey: e.es_ley_vigente, enVigor: e.entrada_en_vigor_prevista, publicadoDof: pub ? pub.fecha : null,
    hitos: (e.hitos || []).map((h) => ({ fecha: h.fecha, hito: h.hito, nivel: h.nivel, confirmado: h.confirmado, detalle: h.detalle })) };
}

// Cuenta las tarifas del Anexo 8 de la RMF (un archivo .md por tarifa; los que empiezan con "_" son índices).
export function anexo8() {
  const base = path.join(RAIZ, "rmf");
  if (!fs.existsSync(base)) return null;
  const anios = fs.readdirSync(base).filter((n) => /^\d+$/.test(n) && fs.existsSync(path.join(base, n, "anexo-8"))).sort();
  if (!anios.length) return null;
  const anio = String(yearInForce(anios));
  const tarifas = fs.readdirSync(path.join(base, anio, "anexo-8")).filter((n) => n.endsWith(".md") && !n.startsWith("_")).length;
  const dof = leer(path.join("rmf", anio, "anexo-8", "_meta.json")).publicado_dof;
  return { anio, tarifas, dof };
}

// Primeras filas de una tarifa del Anexo 8 (para la demo de la portada), leídas del .md tal cual.
export function tarifa(id, n = 4) {
  const base = path.join(RAIZ, "rmf");
  const anios = fs.readdirSync(base).filter((x) => /^\d+$/.test(x));
  const anio = String(yearInForce(anios));
  const dir = path.join(base, anio, "anexo-8");
  const arch = fs.readdirSync(dir).find((f) => f.startsWith(id) && f.endsWith(".md"));
  if (!arch) return null;
  const txt = fs.readFileSync(path.join(dir, arch), "utf8");
  const campo = (k) => (txt.match(new RegExp(`^${k}: "?([^"\\n]+)"?$`, "m")) || [])[1];
  const filas = txt.split("\n").filter((l) => /^\|\s*[\d,]+\.\d+/.test(l)).slice(0, n)
    .map((l) => l.split("|").slice(1, -1).map((c) => c.trim()));
  return { anio, apartado: campo("apartado"), dof: campo("publicado_dof"), filas };
}

// Subsidio para el empleo: parámetros y UMA leídos de decretos/<año>/spe/_meta.json (nada se escribe a mano en el sitio).
export function subsidioEmpleo() {
  const base = path.join(RAIZ, "decretos");
  if (!fs.existsSync(base)) return null;
  const anios = fs.readdirSync(base).filter((n) => /^\d+$/.test(n) && fs.existsSync(path.join(base, n, "spe", "_meta.json"))).sort();
  if (!anios.length) return null;
  const anio = String(yearInForce(anios));
  const m = JSON.parse(fs.readFileSync(path.join(base, anio, "spe", "_meta.json"), "utf8"));
  return { anio, parametros: m[`parametros_${anio}`], uma: m.uma, january: m.calculo_derivado[`enero_${anio}`], restOfYear: m.calculo_derivado[`febrero_a_diciembre_${anio}`], derivedNotice: m.calculo_derivado.aviso, noVerificado: m.no_verificado || [],
    documentos: (m.documentos || []).filter((d) => d.tipo === "decreto" || d.tipo === "modificacion").map((d) => ({ id: d.id, dof: d.publicado_dof, url: d.fuente_url, estatus: d.estatus })) };
}

// Indicators in force on the build date, read from indicadores/*.json.
export function indicators(today = new Date()) {
  const read = (id) => JSON.parse(fs.readFileSync(path.join(RAIZ, "indicadores", `${id}.json`), "utf8"));
  const iso = today.toISOString().slice(0, 10);
  const inForce = (values) => {
    const years = Object.keys(values).sort();
    const year = years.filter((y) => values[y].vigente_desde <= iso).pop() ?? years[0];
    return { year, ...values[year] };
  };
  const inpc = read("inpc");
  return { wage: inForce(read("salario-minimo").valores), uma: inForce(read("uma").valores), inpc: { last: inpc.ultimo_mes, base: inpc.base, sources: inpc.fuentes, months: Object.entries(inpc.valores).slice(-13).reverse() } };
}
