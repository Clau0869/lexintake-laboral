"""Calculadora de indemnización y finiquito laboral (Ley Federal del Trabajo).

Alcance actual: relaciones de trabajo por tiempo indeterminado.

Cada concepto del resultado lleva su fundamento legal y, cuando el cálculo
descansa en un criterio interpretativo y no en el texto expreso de la ley,
una nota que lo indica. El resultado es una estimación para el intake;
no sustituye la revisión del abogado.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum

from .salario_minimo import Zona, salario_minimo

CENTAVOS = Decimal("0.01")


class MotivoSeparacion(str, Enum):
    DESPIDO_INJUSTIFICADO = "despido_injustificado"
    """El trabajador opta por la indemnización (art. 48 LFT)."""

    NEGATIVA_REINSTALACION = "negativa_reinstalacion"
    """El patrón se exime de reinstalar en los casos del art. 49 LFT."""

    RESCISION_POR_PATRON = "rescision_imputable_al_patron"
    """El trabajador rescinde por causa imputable al patrón (arts. 51 y 52 LFT)."""

    DESPIDO_JUSTIFICADO = "despido_justificado"
    """Rescisión sin responsabilidad para el patrón (art. 47 LFT)."""

    RENUNCIA = "renuncia_voluntaria"


@dataclass(frozen=True)
class DatosCaso:
    fecha_ingreso: date
    fecha_separacion: date
    salario_diario: Decimal
    """Cuota diaria ordinaria (arts. 82 y 83 LFT)."""
    motivo: MotivoSeparacion
    salario_diario_integrado: Decimal | None = None
    """Salario integrado (art. 84 LFT). Si falta, se estima con prestaciones mínimas."""
    zona: Zona = Zona.GENERAL
    dias_aguinaldo: int = 15
    """Mínimo legal 15 (art. 87 LFT); puede ser mayor por contrato."""
    porcentaje_prima_vacacional: Decimal = Decimal("25")
    """Mínimo legal 25 % (art. 80 LFT); puede ser mayor por contrato."""
    dias_vacaciones_pendientes: Decimal = Decimal("0")
    """Días de periodos anteriores vencidos y no disfrutados (ojo con art. 516 LFT)."""

    def __post_init__(self) -> None:
        if self.fecha_separacion < self.fecha_ingreso:
            raise ValueError("La fecha de separación es anterior a la de ingreso.")
        if self.salario_diario <= 0:
            raise ValueError("El salario diario debe ser mayor que cero.")
        if self.dias_aguinaldo < 15:
            raise ValueError("El aguinaldo no puede ser menor a 15 días (art. 87 LFT).")
        if self.porcentaje_prima_vacacional < 25:
            raise ValueError("La prima vacacional no puede ser menor a 25 % (art. 80 LFT).")


@dataclass(frozen=True)
class Concepto:
    clave: str
    nombre: str
    fundamento: str
    monto: Decimal
    detalle: str
    nota: str | None = None


@dataclass
class Resultado:
    conceptos: list[Concepto] = field(default_factory=list)
    advertencias: list[str] = field(default_factory=list)

    @property
    def total(self) -> Decimal:
        return sum((c.monto for c in self.conceptos), Decimal("0"))

    def concepto(self, clave: str) -> Concepto | None:
        return next((c for c in self.conceptos if c.clave == clave), None)


# ---------------------------------------------------------------------------
# Utilidades de fechas
# ---------------------------------------------------------------------------


def _aniversario(fecha_ingreso: date, anios: int) -> date:
    anio = fecha_ingreso.year + anios
    try:
        return fecha_ingreso.replace(year=anio)
    except ValueError:  # 29 de febrero en año no bisiesto
        return date(anio, 2, 28)


@dataclass(frozen=True)
class Antiguedad:
    anios_completos: int
    dias_en_curso: int
    dias_del_anio_en_curso: int

    @property
    def fraccion(self) -> Decimal:
        return Decimal(self.dias_en_curso) / Decimal(self.dias_del_anio_en_curso)

    @property
    def anios(self) -> Decimal:
        return Decimal(self.anios_completos) + self.fraccion


def calcular_antiguedad(fecha_ingreso: date, fecha_separacion: date) -> Antiguedad:
    """Antigüedad contando el día de ingreso y el de separación (ambos laborados)."""
    completos = 0
    while _aniversario(fecha_ingreso, completos + 1) <= fecha_separacion + timedelta(days=1):
        completos += 1
    inicio = _aniversario(fecha_ingreso, completos)
    fin = _aniversario(fecha_ingreso, completos + 1)
    dias = (fecha_separacion - inicio).days + 1
    return Antiguedad(completos, dias, (fin - inicio).days)


def dias_vacaciones_por_anio(anio_de_servicio: int) -> int:
    """Días de vacaciones del art. 76 LFT (reforma DOF 27-12-2022).

    Año 1: 12; +2 por año hasta 20 en el año 5; a partir del 6.º, +2 por cada
    cinco años de servicios.
    """
    if anio_de_servicio < 1:
        raise ValueError("El año de servicio empieza en 1.")
    if anio_de_servicio <= 5:
        return 12 + 2 * (anio_de_servicio - 1)
    return 20 + 2 * ((anio_de_servicio - 6) // 5 + 1)


def _redondear(valor: Decimal) -> Decimal:
    return valor.quantize(CENTAVOS, rounding=ROUND_HALF_UP)


# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------

_MOTIVOS_CON_INDEMNIZACION = {
    MotivoSeparacion.DESPIDO_INJUSTIFICADO,
    MotivoSeparacion.NEGATIVA_REINSTALACION,
    MotivoSeparacion.RESCISION_POR_PATRON,
}
_MOTIVOS_CON_20_DIAS = {
    MotivoSeparacion.NEGATIVA_REINSTALACION,
    MotivoSeparacion.RESCISION_POR_PATRON,
}


def salario_integrado_estimado(datos: DatosCaso, anio_de_servicio: int) -> Decimal:
    """Estimación con prestaciones mínimas de ley (aguinaldo y prima vacacional).

    Es un factor práctico; el art. 84 LFT integra *todas* las prestaciones
    (comisiones, bonos, especie, etc.), que deben capturarse en el intake.
    """
    vacaciones = Decimal(dias_vacaciones_por_anio(anio_de_servicio))
    prima = vacaciones * datos.porcentaje_prima_vacacional / Decimal(100)
    factor = 1 + (Decimal(datos.dias_aguinaldo) + prima) / Decimal(365)
    return _redondear(datos.salario_diario * factor)


def calcular(datos: DatosCaso) -> Resultado:
    res = Resultado()
    ant = calcular_antiguedad(datos.fecha_ingreso, datos.fecha_separacion)
    anio_en_curso = ant.anios_completos + 1

    if datos.salario_diario_integrado is not None:
        sdi = datos.salario_diario_integrado
    else:
        sdi = salario_integrado_estimado(datos, anio_en_curso)
        res.advertencias.append(
            f"No se capturó salario integrado; se estimó en ${sdi} sólo con "
            "aguinaldo y prima vacacional. Confirmar prestaciones (art. 84 LFT)."
        )

    # --- Indemnización constitucional: 3 meses -----------------------------
    if datos.motivo in _MOTIVOS_CON_INDEMNIZACION:
        res.conceptos.append(
            Concepto(
                clave="indemnizacion_3_meses",
                nombre="Indemnización constitucional (3 meses)",
                fundamento="Art. 123, ap. A, fr. XXII CPEUM; arts. 48, 50 fr. III, 52, 84 y 89 LFT",
                monto=_redondear(Decimal(90) * sdi),
                detalle=f"90 días × SDI ${sdi}",
                nota="Se usan 90 días como equivalente a 3 meses (criterio de práctica forense).",
            )
        )

    # --- 20 días por año ----------------------------------------------------
    if datos.motivo in _MOTIVOS_CON_20_DIAS:
        res.conceptos.append(
            Concepto(
                clave="indemnizacion_20_dias",
                nombre="20 días de salario por año de servicios",
                fundamento="Arts. 49, 50 fr. II y 52 LFT",
                monto=_redondear(Decimal(20) * ant.anios * sdi),
                detalle=f"20 días × {ant.anios:.4f} años × SDI ${sdi}",
                nota="Se paga la fracción de año en proporción (criterio interpretativo).",
            )
        )
    elif datos.motivo is MotivoSeparacion.DESPIDO_INJUSTIFICADO:
        res.advertencias.append(
            "No se calculan 20 días por año: en despido injustificado con acción "
            "de indemnización proceden sólo si el patrón se niega a reinstalar "
            "(arts. 49 y 50 LFT). Verificar la jurisprudencia aplicable."
        )

    # --- Prima de antigüedad ------------------------------------------------
    procede_prima = datos.motivo is not MotivoSeparacion.RENUNCIA or ant.anios_completos >= 15
    if procede_prima:
        sm = salario_minimo(datos.fecha_separacion.year, datos.zona)
        tope = 2 * sm
        base = min(max(sdi, sm), tope)
        res.conceptos.append(
            Concepto(
                clave="prima_antiguedad",
                nombre="Prima de antigüedad (12 días por año)",
                fundamento="Arts. 162, 485 y 486 LFT",
                monto=_redondear(Decimal(12) * ant.anios * base),
                detalle=(
                    f"12 días × {ant.anios:.4f} años × base ${base} "
                    f"(SDI ${sdi}; tope 2 × SM ${sm} = ${tope})"
                ),
                nota="Se paga la fracción de año en proporción (criterio interpretativo).",
            )
        )
    else:
        res.advertencias.append(
            "Sin prima de antigüedad: en renuncia sólo procede con 15 años o más "
            "de servicios (art. 162 fr. III LFT)."
        )

    # --- Partes proporcionales (finiquito) ---------------------------------
    sd = datos.salario_diario
    inicio_anio = max(datos.fecha_ingreso, date(datos.fecha_separacion.year, 1, 1))
    dias_anio = (datos.fecha_separacion - inicio_anio).days + 1
    dias_calendario = 366 if _es_bisiesto(datos.fecha_separacion.year) else 365
    res.conceptos.append(
        Concepto(
            clave="aguinaldo_proporcional",
            nombre="Aguinaldo proporcional",
            fundamento="Art. 87 LFT",
            monto=_redondear(Decimal(datos.dias_aguinaldo) * Decimal(dias_anio) / Decimal(dias_calendario) * sd),
            detalle=f"{datos.dias_aguinaldo} días × {dias_anio}/{dias_calendario} × SD ${sd}",
        )
    )

    dias_vac_anio = dias_vacaciones_por_anio(anio_en_curso)
    dias_vac = Decimal(dias_vac_anio) * ant.fraccion + datos.dias_vacaciones_pendientes
    monto_vac = _redondear(dias_vac * sd)
    res.conceptos.append(
        Concepto(
            clave="vacaciones_proporcionales",
            nombre="Vacaciones proporcionales y pendientes",
            fundamento="Arts. 76, 79 y 81 LFT",
            monto=monto_vac,
            detalle=(
                f"{dias_vac_anio} días × {ant.dias_en_curso}/{ant.dias_del_anio_en_curso} "
                f"+ {datos.dias_vacaciones_pendientes} pendientes × SD ${sd}"
            ),
        )
    )
    res.conceptos.append(
        Concepto(
            clave="prima_vacacional",
            nombre="Prima vacacional",
            fundamento="Art. 80 LFT",
            monto=_redondear(monto_vac * datos.porcentaje_prima_vacacional / Decimal(100)),
            detalle=f"{datos.porcentaje_prima_vacacional} % × ${monto_vac}",
        )
    )

    if datos.dias_vacaciones_pendientes:
        res.advertencias.append(
            "Hay vacaciones pendientes de periodos anteriores: revisar prescripción "
            "de un año (art. 516 LFT)."
        )
    if datos.motivo in _MOTIVOS_CON_INDEMNIZACION:
        res.advertencias.append(
            "No incluye salarios vencidos ni intereses (art. 48 párrafos 2 y 3 LFT)."
        )
    return res


def _es_bisiesto(anio: int) -> bool:
    return anio % 4 == 0 and (anio % 100 != 0 or anio % 400 == 0)
