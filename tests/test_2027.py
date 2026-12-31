#!/usr/bin/env python3
"""2027 data: per-year settings, transcribed tables, employment subsidy and legacy keys of the data package (no network)."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from leyes_mx import pipeline, spe, store, tablas  # noqa: E402
import empaquetar_datos  # noqa: E402


class Test2027(unittest.TestCase):
    def test_per_year_settings(self):
        law = {"sigla": "X", "url": "a", "por_anio": {"2027": {"url": "b"}}}
        self.assertEqual(pipeline.ley_en_anio(law, 2026), {"sigla": "X", "url": "a"})
        self.assertEqual(pipeline.ley_en_anio(law, 2027), {"sigla": "X", "url": "b"})

    def test_tables_fall_back_to_the_latest_previous_year(self):
        own, _ = tablas.cargar("LISR", 2027)
        later, _ = tablas.cargar("LISR", 2028)
        self.assertEqual(own, later)
        self.assertNotEqual(own, tablas.cargar("LISR", 2026)[0])

    def test_deduction_tables_catch_a_wrong_digit(self):
        data, _ = tablas.cargar("LISR", 2027)
        found = [t for t in data["tablas"] if t.get("tipo") == "deduccion-por-anios"]
        self.assertEqual([len(t["filas"]) for t in found], [9, 13])
        self.assertEqual([tablas.verificar(t) for t in found], [[], []])
        self.assertEqual(tablas.verificar_filas_compartidas(data), [])
        bad = copy.deepcopy(data)
        table = next(t for t in bad["tablas"] if t["id"] == found[1]["id"])
        row = next(f for f in table["filas"] if f[0] == "54")
        row[3] = "28.29"  # 29.29 in the DOF
        self.assertTrue(tablas.verificar(table))
        self.assertTrue(tablas.verificar_filas_compartidas(bad))

    def test_lisr_articles(self):
        self.assertIsNone(store.obtener_articulo("LISR", "78-E", anio=2026))
        self.assertEqual(store.obtener_articulo("LISR", "78-E", anio=2027)["ultima_reforma_dof"], "2026-11-13")
        self.assertEqual(store.obtener_articulo("LISR", "59", anio=2027)["estatus"], "derogado")
        self.assertIn("2027", store.obtener_articulo("LIF", "1", anio=2027)["nombre_ley"])

    def test_subsidy(self):
        self.assertEqual(spe.validar(), ([], []))
        derived = spe.calculo_derivado(2027)
        self.assertEqual(derived["enero_2027"]["subsidio_mensual_maximo"], "635.50")
        rest = derived["febrero_a_diciembre_2027"]
        self.assertEqual(rest["subsidio_mensual_maximo"] is None, 2027 not in spe.UMA)  # never estimated
        self.assertEqual("pendiente" in rest, 2027 not in spe.UMA)

    def test_package_keeps_keys_read_by_old_clients(self):
        for year in (2026, 2027):
            raw = (ROOT / "decretos" / str(year) / "spe" / "_meta.json").read_bytes()
            meta = json.loads(empaquetar_datos.add_legacy_spe_keys(raw))
            self.assertEqual(meta["parametros_2026"], meta[f"parametros_{year}"])
            for part in ("enero_2026", "febrero_a_diciembre_2026"):
                self.assertIsNotNone(meta["calculo_derivado"][part]["subsidio_mensual_maximo"])


if __name__ == "__main__":
    unittest.main()
