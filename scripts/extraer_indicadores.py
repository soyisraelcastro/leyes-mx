#!/usr/bin/env python3
"""Descarga y verifica los indicadores (INPC, UMA y salarios mínimos) y los escribe en indicadores/. Ver docs/indicadores.md.

  python3 scripts/extraer_indicadores.py              # todos
  python3 scripts/extraer_indicadores.py inpc         # solo uno: inpc, uma o salario-minimo
  python3 scripts/extraer_indicadores.py --verificar  # descarga y verifica, no escribe
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from leyes_mx import indicators  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("indicador", nargs="*", help="inpc, uma o salario-minimo (por omisión, todos)")
    ap.add_argument("--verificar", action="store_true", help="no escribe")
    a = ap.parse_args()
    unknown = set(a.indicador) - set(indicators.BUILDERS)
    if unknown:
        sys.exit(f"indicador desconocido: {', '.join(sorted(unknown))}")
    try:
        built = indicators.extract(a.indicador, write=not a.verificar)
    except ValueError as e:
        sys.exit(f"ERROR, no se escribió nada: {e}")
    for i, d in built.items():
        print(f"{i}: {len(d['valores'])} valores, de {min(d['valores'])} a {max(d['valores'])}")


if __name__ == "__main__":
    main()
