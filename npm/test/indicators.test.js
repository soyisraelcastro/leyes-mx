// Indicators: in-force dates (the UMA changes on February 1), name resolution, INPC selection and the MCP/CLI output.
import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { Almacen, resolveIndicator } from "../src/almacen.js";
import { indicatorAnswer } from "../src/respuestas.js";
import { BIN, REPO } from "./ayuda.js";

const store = new Almacen(REPO);
const only = (d) => Object.keys(d.valores);

test("each value is in force by its own dates", () => {
  const at = (id, y, m, d) => only(store.getIndicator(id, { today: new Date(y, m - 1, d) }));
  assert.deepEqual(at("uma", 2026, 1, 31), ["2025"]);
  assert.deepEqual(at("uma", 2026, 2, 1), ["2026"]);
  assert.deepEqual(at("uma", 2027, 1, 15), ["2026"]);
  assert.deepEqual(at("salario-minimo", 2026, 12, 31), ["2026"]);
  assert.deepEqual(at("salario-minimo", 2027, 1, 1), ["2027"]);
});

test("names as people type them", () => {
  for (const [name, id] of [["Salario mínimo", "salario-minimo"], ["UMA", "uma"], ["INPC", "inpc"], ["índice nacional de precios al consumidor", "inpc"], ["tiie", null], ["../../LISR", null]]) assert.equal(resolveIndicator(name), id);
});

test("published figures", () => {
  const wage = store.getIndicator("salario-minimo", { anio: 2027 }).valores["2027"];
  assert.equal(wage.general.diario, "348.12");
  assert.equal(wage.frontera_norte.diario, "462.91");
  assert.equal(wage.profesionales.length, 61);
  assert.equal(store.getIndicator("inpc", { anio: 2026, mes: 10 }).valores["2026-10"], "147.026");
  assert.equal(store.getIndicator("inpc", { anio: 1969, mes: 1 }).valores["1969-01"], "0.011594842385");
  assert.equal(only(store.getIndicator("inpc", { anio: 2025 })).length, 12);
  assert.equal(only(store.getIndicator("inpc")).length, 13);
});

test("a period that is not stored is reported, never estimated", () => {
  assert.equal(store.getIndicator("uma", { anio: 2040 }).encontrado, false);
  assert.equal(store.getIndicator("inpc", { anio: 2040, mes: 1 }).encontrado, false);
  assert.equal(store.getIndicator("inpc", { mes: 3 }).encontrado, false);
});

test("the answer cites source and dates", () => {
  assert.match(indicatorAnswer(store.getIndicator("salario-minimo", { anio: 2027 })), /general \$348\.12 diarios \(\$10,588\.65 al mes\).*\n.*DOF 2026-12-21.*codigo=5808309/);
  assert.match(indicatorAnswer(store.getIndicator("inpc")), /Fuente 1969-01 a 2018-07: INEGI, DOF 2018-09-21[^]*CFF art\. 17-A/);
});

test("terminal", () => {
  const run = (...args) => spawnSync(process.execPath, [BIN, "indicador", ...args], { encoding: "utf8", env: { ...process.env, LEYES_MX_DATOS: REPO } });
  assert.match(run().stdout, /- salario-minimo [^]*- uma [^]*- inpc /);
  assert.match(run("inpc", "--anio", "2026", "--mes", "10").stdout, /2026-10: 147\.026/);
  assert.equal(run("uma", "--anio", "2040").status, 1);
});
