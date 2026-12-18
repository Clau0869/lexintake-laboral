# Lexintake Laboral

Herramienta de intake para asuntos laborales en México: recoge los datos de la
primera entrevista y estima la indemnización y el finiquito conforme a la Ley
Federal del Trabajo (LFT).

> El resultado es una estimación de apoyo para el abogado. No sustituye el
> análisis del caso ni constituye asesoría legal.

## Estructura

```
lexintake/
  cuestionario.py     Preguntas del intake, validación y conversión a DatosCaso
  calculadora.py      Cálculo por concepto, con fundamento y notas de criterio
  salario_minimo.py   Salarios mínimos (CONASAMI) para el tope del art. 486 LFT
docs/
  cuestionario-intake.md   Cuestionario en formato para entrevista
tests/                Pruebas con datos ficticios y montos calculados a mano
```

## Uso

```bash
python -m pip install pytest
python -m pytest
```

```python
from datetime import date
from decimal import Decimal
from lexintake import DatosCaso, MotivoSeparacion, calcular

res = calcular(DatosCaso(
    fecha_ingreso=date(2021, 3, 1),
    fecha_separacion=date(2026, 8, 31),
    salario_diario=Decimal("500"),
    salario_diario_integrado=Decimal("540"),
    motivo=MotivoSeparacion.DESPIDO_INJUSTIFICADO,
))
for c in res.conceptos:
    print(c.nombre, c.monto, c.fundamento)
print("Total", res.total)
print(*res.advertencias, sep="\n")
```

## Conceptos que calcula

| Concepto | Fórmula | Base salarial | Procede en | Fundamento |
|---|---|---|---|---|
| Indemnización constitucional | 90 días | Integrado | Despido injustificado, negativa a reinstalar, rescisión imputable al patrón | Art. 123 A fr. XXII CPEUM; arts. 48, 50 fr. III, 52, 84, 89 LFT |
| 20 días por año | 20 × años | Integrado | Negativa a reinstalar, rescisión imputable al patrón | Arts. 49, 50 fr. II, 52 LFT |
| Prima de antigüedad | 12 × años | Integrado, con piso de 1 SM y tope de 2 SM | Toda separación, salvo renuncia con menos de 15 años | Arts. 162, 485, 486 LFT |
| Aguinaldo proporcional | días de aguinaldo × días del año / 365 | Cuota diaria | Siempre | Art. 87 LFT |
| Vacaciones proporcionales | días del art. 76 × fracción del año de servicio + pendientes | Cuota diaria | Siempre | Arts. 76, 79 LFT |
| Prima vacacional | % × vacaciones | Cuota diaria | Siempre | Art. 80 LFT |

### Ley, criterio y supuestos del código

- **Lo que dice la ley:** los días, porcentajes y topes de la tabla anterior.
  Vacaciones según la reforma al art. 76 (DOF 27-12-2022).
- **Criterios interpretativos aplicados (revisables):**
  - 3 meses = 90 días.
  - La fracción de año se paga en proporción en los 20 días y en la prima de
    antigüedad.
  - En despido injustificado no se suman los 20 días por año si no hay negativa
    a reinstalar. Hay que confirmar la jurisprudencia vigente antes de usarlo en
    un asunto real.
  - La prima de antigüedad usa el salario integrado (art. 89) con el piso y el
    tope de los arts. 485 y 486, y el salario mínimo del año de separación.
- **Supuestos del código:** si no se captura el salario integrado, se estima
  con aguinaldo y prima vacacional mínimos; el resultado lo advierte.

### Límites actuales

- Sólo relaciones por tiempo indeterminado (falta art. 50 fr. I).
- No calcula salarios vencidos ni intereses (art. 48, párrafos 2 y 3).
- No calcula tiempo extra, días de descanso, PTU ni retenciones de ISR.
- Las vacaciones del año de servicio ya cumplido y no disfrutadas se capturan
  como "pendientes".
- Salarios mínimos cargados: 2026 y 2027. El de 2027 debe confirmarse contra
  el DOF.
