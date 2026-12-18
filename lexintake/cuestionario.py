"""Cuestionario de intake laboral.

Define las preguntas de la primera entrevista y valida que las respuestas
obligatorias estén completas. Las claves coinciden con los campos de
`DatosCaso` para poder alimentar la calculadora directamente.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .calculadora import DatosCaso, MotivoSeparacion
from .salario_minimo import Zona


@dataclass(frozen=True)
class Pregunta:
    clave: str
    seccion: str
    texto: str
    tipo: str  # "texto", "fecha", "dinero", "entero", "opcion", "si_no"
    obligatoria: bool = True
    opciones: tuple[str, ...] = ()
    porque: str = ""
    """Para qué sirve el dato y su fundamento."""


PREGUNTAS: tuple[Pregunta, ...] = (
    # 1. Partes
    Pregunta("nombre_trabajador", "Partes", "Nombre completo del trabajador", "texto",
             porque="Identificar a la parte actora (art. 872 LFT)."),
    Pregunta("nombre_patron", "Partes", "Nombre o razón social del patrón", "texto",
             porque="Identificar a la demandada y posibles responsables solidarios (arts. 13-15 LFT)."),
    Pregunta("domicilio_centro_trabajo", "Partes", "Domicilio del centro de trabajo", "texto",
             porque="Competencia territorial (art. 700 LFT)."),
    Pregunta("zona", "Partes", "¿El centro de trabajo está en la Zona Libre de la Frontera Norte?",
             "opcion", opciones=tuple(z.value for z in Zona),
             porque="Determina el salario mínimo aplicable al tope de la prima de antigüedad (art. 486 LFT)."),
    # 2. Relación de trabajo
    Pregunta("fecha_ingreso", "Relación de trabajo", "Fecha de ingreso", "fecha",
             porque="Antigüedad (art. 158 LFT)."),
    Pregunta("tipo_contrato", "Relación de trabajo", "Tipo de relación", "opcion",
             opciones=("tiempo_indeterminado", "tiempo_determinado", "obra_determinada", "temporada"),
             porque="Cambia la indemnización (arts. 35-39 y 50 LFT). La calculadora sólo cubre tiempo indeterminado."),
    Pregunta("contrato_escrito", "Relación de trabajo", "¿Firmó contrato por escrito?", "si_no",
             porque="La falta de contrato escrito es imputable al patrón (art. 26 LFT)."),
    Pregunta("puesto", "Relación de trabajo", "Puesto y funciones", "texto",
             porque="Detectar trabajador de confianza (arts. 9 y 49 fr. III LFT)."),
    Pregunta("jornada", "Relación de trabajo", "Horario y días laborados por semana", "texto", obligatoria=False,
             porque="Posible reclamo de tiempo extra (arts. 61, 66-68 LFT)."),
    Pregunta("imss", "Relación de trabajo", "¿Estaba inscrito en el IMSS? ¿Con qué salario?", "texto", obligatoria=False,
             porque="Prueba del salario y posibles diferencias de cuotas."),
    # 3. Salario
    Pregunta("salario_diario", "Salario", "Salario diario (cuota ordinaria)", "dinero",
             porque="Base de aguinaldo, vacaciones y prima vacacional (arts. 82 y 83 LFT)."),
    Pregunta("salario_diario_integrado", "Salario", "Salario diario integrado, si se conoce", "dinero",
             obligatoria=False, porque="Base de las indemnizaciones (arts. 84 y 89 LFT)."),
    Pregunta("prestaciones", "Salario", "Otras prestaciones (bonos, comisiones, vales, especie)", "texto",
             obligatoria=False, porque="Integran el salario (art. 84 LFT)."),
    Pregunta("dias_aguinaldo", "Salario", "Días de aguinaldo que pagaba el patrón", "entero",
             obligatoria=False, porque="Mínimo 15 días (art. 87 LFT)."),
    Pregunta("porcentaje_prima_vacacional", "Salario", "Porcentaje de prima vacacional", "dinero",
             obligatoria=False, porque="Mínimo 25 % (art. 80 LFT)."),
    Pregunta("dias_vacaciones_pendientes", "Salario", "Días de vacaciones de años anteriores no disfrutados", "dinero",
             obligatoria=False, porque="Arts. 76, 79 y 516 LFT (prescripción de un año)."),
    # 4. Separación
    Pregunta("fecha_separacion", "Separación", "Fecha de separación", "fecha",
             porque="Corte de la antigüedad y cómputo de prescripción (art. 518 LFT: 2 meses en despido)."),
    Pregunta("motivo", "Separación", "¿Cómo terminó la relación?", "opcion",
             opciones=tuple(m.value for m in MotivoSeparacion),
             porque="Define qué conceptos proceden (arts. 47-52 y 162 LFT)."),
    Pregunta("aviso_rescision", "Separación", "¿Recibió aviso escrito de rescisión con la causa?", "si_no",
             porque="Sin aviso, el despido se presume injustificado (art. 47, párrafos finales LFT)."),
    Pregunta("relato_hechos", "Separación", "Relato: quién, cuándo, dónde y cómo se le despidió", "texto",
             porque="Hechos de la demanda (art. 872 LFT)."),
    Pregunta("firmo_renuncia", "Separación", "¿Firmó renuncia, finiquito u hojas en blanco?", "si_no",
             porque="Riesgo probatorio y posible objeción de documentos."),
    Pregunta("conciliacion", "Separación", "¿Ya acudió al Centro de Conciliación?", "si_no", obligatoria=False,
             porque="Conciliación prejudicial obligatoria (art. 684-A y ss. LFT)."),
    # 5. Pruebas
    Pregunta("pruebas", "Pruebas", "Documentos y testigos disponibles", "texto", obligatoria=False,
             porque="Carga de la prueba del patrón en los supuestos del art. 784 LFT."),
)


def preguntas_obligatorias() -> list[Pregunta]:
    return [p for p in PREGUNTAS if p.obligatoria]


def faltantes(respuestas: dict) -> list[str]:
    """Claves obligatorias sin respuesta."""
    return [p.clave for p in preguntas_obligatorias() if respuestas.get(p.clave) in (None, "")]


def a_datos_caso(respuestas: dict) -> DatosCaso:
    """Convierte respuestas completas del intake en datos para la calculadora."""
    pendientes = faltantes(respuestas)
    if pendientes:
        raise ValueError(f"Faltan respuestas obligatorias: {', '.join(pendientes)}")
    if respuestas["tipo_contrato"] != "tiempo_indeterminado":
        raise ValueError("La calculadora sólo cubre relaciones por tiempo indeterminado (art. 50 LFT).")

    def _dec(clave: str, defecto: str | None = None) -> Decimal | None:
        valor = respuestas.get(clave)
        if valor in (None, ""):
            return Decimal(defecto) if defecto is not None else None
        return Decimal(str(valor))

    return DatosCaso(
        fecha_ingreso=date.fromisoformat(str(respuestas["fecha_ingreso"])),
        fecha_separacion=date.fromisoformat(str(respuestas["fecha_separacion"])),
        salario_diario=_dec("salario_diario"),
        salario_diario_integrado=_dec("salario_diario_integrado"),
        motivo=MotivoSeparacion(respuestas["motivo"]),
        zona=Zona(respuestas["zona"]),
        dias_aguinaldo=int(respuestas.get("dias_aguinaldo") or 15),
        porcentaje_prima_vacacional=_dec("porcentaje_prima_vacacional", "25"),
        dias_vacaciones_pendientes=_dec("dias_vacaciones_pendientes", "0"),
    )
