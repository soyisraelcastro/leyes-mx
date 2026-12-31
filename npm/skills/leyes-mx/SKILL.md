---
name: leyes-mx
description: Consulta las leyes fiscales y laborales de México (LISR, LIVA, CFF, LFT y reglamentos) en la base local leyes-mx. Úsala ante dudas de ISR, IVA, deducciones, nómina o "qué dice el artículo".
license: MIT
---

# Leyes fiscales y laborales de México (leyes-mx)

Responde consultas fiscales y laborales de México con el texto de la ley, no de memoria. La base está en el equipo del usuario: LISR, LIVA, CFF, LFT, LSS, LFDC (derechos del contribuyente), LCF (coordinación fiscal), LOPDC (Ley Orgánica de la PRODECON), LIEPS, LIF, LINFONAVIT (Ley del INFONAVIT), LSAR (sistemas de ahorro para el retiro), RLISR, RLIVA, RCFF, RACERF, RIPAED (reglamento de aportaciones y descuentos al INFONAVIT), RLSAR y las tarifas de ISR del Anexo 8 de la RMF, con año de vigencia y fecha de última reforma.

## Cuándo usarla

Antes de responder cualquier consulta fiscal o laboral de México y antes de citar un artículo: ISR, IVA, deducciones, retenciones, CFDI y facturas, aguinaldo, PTU, vacaciones, despido, finiquito, tarifas, multas, plazos de declaraciones, derechos del contribuyente y autocorrección, PRODECON y acuerdos conclusivos, coordinación fiscal y participaciones, "qué dice el artículo", "fundamento legal". También si el usuario escribe "/leyes-mx".

## Flujo

1. **Reformula con las palabras de la ley.** La búsqueda es léxica: encuentra palabras, no ideas. "Actualizaciones" no encuentra "accesorios de las contribuciones"; "CFDI" no aparece en la ley, que dice "comprobante fiscal digital por Internet"; "PTU" es "participación de los trabajadores en las utilidades de las empresas". Un glosario de sinónimos ayuda y la respuesta declara qué agregó, pero no sustituye este paso.
2. **Busca.** Con el servidor MCP `leyes-mx`: herramienta `buscar` (parámetro `ley` para acotar a LISR, LIVA, CFF, LFT, LSS, LFDC, LCF, LOPDC, LIEPS, LIF, LINFONAVIT, LSAR, RLISR, RLIVA, RCFF, RACERF, RIPAED o RLSAR). Si el artículo ya se conoce, ve directo a `obtener_articulo`; si es una regla de la miscelánea (2.7.1.1), a `obtener_regla`. Para ver todo lo que una materia toca a la vez en leyes, reglamentos y reglas (hidrocarburos, CFDI, subcontratación), usa `temas`: es un índice de dónde mirar, no el texto.
3. **Lee el artículo completo** con `obtener_articulo`. Los resultados de `buscar` son fragmentos y pueden omitir la excepción o la fracción que cambia la respuesta. Si el texto viene por páginas, lee todas.
4. **Cita.** Ley, artículo, fracción o párrafo (tómalos del texto leído), año de vigencia y fecha de última reforma DOF, tal como los devuelve la herramienta. Ejemplo: "LISR art. 28, fracción I, vigencia 2026, última reforma DOF 2024-04-01". Un artículo derogado no aplica; si se menciona, dilo.
5. **Cuida las advertencias.** Respeta las líneas ADVERTENCIA del artículo (por ejemplo, la jornada laboral de la LFT se reduce de forma gradual) y consulta `obtener_transitorios` antes de afirmar desde cuándo aplica una reforma.

## Herramientas MCP

| Herramienta | Para qué |
|---|---|
| `obtener_articulo(ley, articulo)` | Texto íntegro de un artículo: la fuente para citar. |
| `buscar(consulta, ley?)` | Encontrar artículos y reglas de la RMF por tema (las reglas salen en su propia lista; `ley="RMF"` busca solo en ellas). Devuelve fragmentos. `glosario=false` busca solo con las palabras dadas. |
| `obtener_tarifa(tarifa?)` | Tarifas de ISR del Anexo 8 (mensual `B-V`, anual `C-II`, por periodos). Sin argumento, las lista. |
| `obtener_subsidio_empleo(documento?)` | Subsidio para el empleo de cada año: tope de ingresos, porcentaje de la UMA, UMA publicada (INEGI) y el texto de los decretos del DOF. No es tarifa. |
| `obtener_indicador(indicador?, anio?, mes?)` | Salario mínimo (general, frontera norte, profesionales), UMA e INPC mensual desde 1969. Sin argumentos, los vigentes hoy. |
| `obtener_transitorios(ley)` | Transitorios por decreto de reforma. |
| `estado_reforma()` | Seguimiento de la reforma 2027 (si ya es ley y desde cuándo) y última reforma por ley. |
| `listar_leyes()` | Qué cubre la base. |

## Sin el servidor MCP: por terminal

Si las herramientas MCP no están disponibles pero hay terminal, el equivalente es:

```bash
npx leyes-mx buscar "accesorios de las contribuciones recargos" --ley LISR
npx leyes-mx obtener LISR 28
npx leyes-mx tarifa B-V          # mensual; C-II es la anual; sin argumento lista todas
npx leyes-mx indicador uma       # también salario-minimo e inpc (--anio 2026 --mes 10)
npx leyes-mx reforma             # seguimiento de la última reforma fiscal
```

Agrega `--json` para salida estructurada y `--sin-glosario` para no ampliar la consulta. Si el comando no existe o no hay datos, ofrece ejecutar `npx leyes-mx instalar` (necesita Node 20 o superior; si falta Node, instálalo tú con el método propio del sistema del usuario) y avisa que mientras tanto el dato es "no verificado".

## Tarifas de ISR

Las tablas de los artículos 96 y 152 de la LISR son las de la ley: no son las que se aplican en el ejercicio. Para retenciones, pagos provisionales o la declaración anual usa `obtener_tarifa` (Anexo 8 de la RMF), cita el apartado y la fecha de publicación en el DOF, y nunca recites cifras de memoria.

## Salario mínimo, UMA e INPC

Con `obtener_indicador`, nunca de memoria. La UMA cambia el 1 de febrero (en enero rige la del año anterior); el salario mínimo, el 1 de enero. Para actualizar una cantidad, lee el art. 17-A del CFF, pide el INPC de los dos meses que manda y muestra la división. Si el mes o el año no está, dilo: no lo estimes.

## 2026 contra 2027

- La base trae un texto por año de vigencia: 2026 y 2027. Sin `anio`, la herramienta responde con el vigente el día de la consulta.
- **Usa el año del hecho, no el de hoy.** La declaración anual 2026 que se presenta en 2027, una nómina o un CFDI de 2026 se fundamentan con `anio` 2026; lo que ocurra desde el 1 de enero de 2027, con `anio` 2027. Si la pregunta no deja claro el ejercicio y la respuesta cambia, pregúntalo. Di siempre qué año usaste.
- La reforma 2027 a la LISR se publicó en el DOF el 13-11-2026 y rige desde el 1 de enero de 2027 (entre otros, RESICO en el art. 113-E y los arts. 78-A a 78-F). Revisa `obtener_transitorios` de la LISR con `anio` 2027 antes de afirmar cómo aplica un cambio. La Ley de Ingresos (LIF) es una por ejercicio.
- La numeración de la RMF cambió entre 2026 y 2027 (por ejemplo, en los capítulos 3.6, 3.8 y 3.9): no traslades un número de regla de un año a otro sin leerla.
- Un **proyecto** de reforma nunca es ley vigente. `buscar` y `obtener_articulo` no los devuelven por defecto; si aparece uno, márcalo como "proyecto, no vigente".
- Si no hay datos del año que piden, dilo.

## Lo que NO está en la base

Las reglas de la RMF 2026 y 2027 están (`obtener_regla`), pero con el texto original del DOF de cada año, sin las resoluciones de modificación posteriores: avísalo siempre. No están otros anexos de la RMF (salvo el Anexo 8), jurisprudencia, criterios del SAT o del IMSS ni la UMA o el salario mínimo de años que no salgan en `obtener_indicador`. De eso no hay dato local: dilo.

Los importes del subsidio marcados como cálculo derivado no son texto del DOF: el considerando del decreto cita una cifra de referencia que puede no coincidir con el porcentaje de la UMA publicada; dilo si el usuario necesita el monto exacto. Si un importe sale como PENDIENTE (el INEGI aún no publica la UMA del año), no lo estimes ni lo calcules con la UMA anterior.

## Si no encuentras algo

1. Prueba una vez más: otra redacción con términos de la ley, otra ley, `obtener_articulo` si sabes el número.
2. Si sigue sin aparecer, di con claridad que **no está verificado en la base local** y **pregunta al usuario si desea que lo busques en internet**. Nunca busques en internet por tu cuenta sin su permiso.
3. Si lo autoriza, usa solo fuentes oficiales (DOF, SAT, Cámara de Diputados) y aclara que ese dato no proviene de la base verificada.
4. No completes artículos, porcentajes ni montos de memoria.

## Aviso

Los textos son informativos, copiados de la Cámara de Diputados; la fuente oficial (DOF) prevalece. No es asesoría legal ni fiscal: presenta la ley y su cita, y deja el criterio profesional a quien consulta.
