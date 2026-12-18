# Plantillas de intake

`intake-laboral.json` es la plantilla de primera entrevista para asuntos individuales de trabajo, para trabajador y para empresa. Se extrajo de un caso real de finiquito (relación simulada por honorarios, sin alta en el IMSS) y no contiene datos personales.

## Estructura

- `secciones[]`: `id`, `titulo`, `trabajador[]` y `empresa[]` (preguntas), y `aviso_vigencia` cuando aplica.
- Cada pregunta: `clave` (única en todo el archivo), `texto`, `tipo` (`texto`, `fecha`, `opcion`, `si_no`), `porque`, `etiqueta` y `fundamento`.
  - `etiqueta`: `ley` si el `porque` es lo que dice el texto legal; `criterio` si es criterio profesional, no norma.
  - `clave_en_caso_origen`: `true` si la respuesta cambió la cuantificación o la estrategia en el caso de origen.
- `plazos[]`: plazos de prescripción con su fundamento.

## Pendientes

- Verificar en el SJF las tesis sobre honorarios y subordinación antes de citarlas.
- Para hechos posteriores al 1 de enero de 2027, revisar la reforma de jornada (DOF 1-may-2026) en los arts. 61 y 66 a 68 LFT.
- Integrar con `lexintake/cuestionario.py` cuando se fusione la estructura base.
