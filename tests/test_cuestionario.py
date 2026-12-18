from datetime import date
from decimal import Decimal

import pytest

from lexintake.calculadora import MotivoSeparacion, calcular
from lexintake.cuestionario import PREGUNTAS, a_datos_caso, faltantes

# Datos ficticios.
RESPUESTAS = {
    "nombre_trabajador": "Persona Trabajadora Ejemplo",
    "nombre_patron": "Empresa Ficticia, S.A. de C.V.",
    "domicilio_centro_trabajo": "Calle Inventada 123, Ciudad Ejemplo",
    "zona": "general",
    "fecha_ingreso": "2021-03-01",
    "tipo_contrato": "tiempo_indeterminado",
    "contrato_escrito": "no",
    "puesto": "Auxiliar administrativo",
    "salario_diario": "500",
    "salario_diario_integrado": "540",
    "fecha_separacion": "2026-08-31",
    "motivo": "despido_injustificado",
    "aviso_rescision": "no",
    "relato_hechos": "El gerente le dijo que ya no se presentara.",
    "firmo_renuncia": "no",
}


def test_claves_unicas_y_con_fundamento():
    claves = [p.clave for p in PREGUNTAS]
    assert len(claves) == len(set(claves))
    assert all(p.porque for p in PREGUNTAS if p.obligatoria)


def test_faltantes():
    assert faltantes(RESPUESTAS) == []
    incompletas = {k: v for k, v in RESPUESTAS.items() if k != "fecha_ingreso"}
    assert faltantes(incompletas) == ["fecha_ingreso"]


def test_a_datos_caso_alimenta_calculadora():
    datos = a_datos_caso(RESPUESTAS)
    assert datos.fecha_ingreso == date(2021, 3, 1)
    assert datos.motivo is MotivoSeparacion.DESPIDO_INJUSTIFICADO
    assert datos.dias_aguinaldo == 15
    assert calcular(datos).total == Decimal("96191.29")


def test_rechaza_incompleto_y_tiempo_determinado():
    with pytest.raises(ValueError, match="fecha_ingreso"):
        a_datos_caso({k: v for k, v in RESPUESTAS.items() if k != "fecha_ingreso"})
    with pytest.raises(ValueError, match="indeterminado"):
        a_datos_caso({**RESPUESTAS, "tipo_contrato": "tiempo_determinado"})
