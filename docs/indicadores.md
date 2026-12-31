# Indicadores: salario mínimo, UMA e INPC

Código en `leyes_mx/indicators.py`; script `scripts/extraer_indicadores.py`; datos en `indicadores/`. Servidor: herramienta `obtener_indicador`; terminal: `npx leyes-mx indicador [salario-minimo|uma|inpc] [--anio N] [--mes N]`.

No van en carpetas por año como las leyes: cada archivo es una serie y cada valor dice desde cuándo rige. Así la UMA cambia el 1 de febrero y el salario mínimo el 1 de enero sin que nadie toque el código.

| Archivo | Qué trae | Fuente |
|---|---|---|
| `salario-minimo.json` | 2026 y 2027: general, Zona Libre de la Frontera Norte (con sus municipios) y los 61 oficios | Resoluciones de la CONASAMI: DOF 09-12-2025 (nota 5775534) y 21-12-2026 (nota 5808309) |
| `uma.json` | 2025 y 2026: diaria, mensual y anual | INEGI, las mismas notas del DOF que usa el subsidio para el empleo |
| `inpc.json` | mensual desde enero de 1969, base segunda quincena de julio de 2018 = 100 | hasta julio de 2018, la serie del DOF 21-09-2018 (nota 5538666, 12 decimales); desde agosto de 2018, la serie del INEGI que republica el Banco de México (cuadro CP154, 3 decimales) |

## Verificación

El script no escribe nada si algo no cuadra: el INPC del DOF y el de Banxico se comparan en todos los meses que comparten (desde enero de 1971); la serie no puede tener huecos; el salario mensual debe ser diario x 365 / 12 y la tabla debe traer los 61 oficios; la UMA debe coincidir con `decretos/<año>/spe`; y un valor ya guardado no puede cambiar. `scripts/validar.py` y el CI repiten lo que no necesita red.

De agosto de 2018 en adelante el INPC no se cotejó mes por mes contra el DOF, solo septiembre y octubre de 2026 (nota 5803352) y noviembre de 2026 (boletín del INEGI).

## Actualizar

- **INPC**, cuando se quiera: `python3 scripts/extraer_indicadores.py inpc` trae todos los meses nuevos de una vez. El INEGI publica cada mes en los primeros diez días del siguiente.
- **UMA**, en enero: primero los pasos de [spe.md](spe.md), luego `python3 scripts/extraer_indicadores.py uma`.
- **Salario mínimo**, en diciembre: agregar la nota del DOF a `WAGE_NOTES` en `leyes_mx/indicators.py` y correr `python3 scripts/extraer_indicadores.py salario-minimo`.

Después, `python3 scripts/validar.py` y PR. Al integrarse a main se publica el paquete de datos y cada usuario lo recibe con `npx leyes-mx actualizar`.
