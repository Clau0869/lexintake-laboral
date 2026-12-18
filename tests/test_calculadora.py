"""Pruebas con datos ficticios. Los montos esperados se calcularon a mano."""

from datetime import date
from decimal import Decimal

import pytest

from lexintake.calculadora import (
    DatosCaso,
    MotivoSeparacion,
    calcular,
    calcular_antiguedad,
    dias_vacaciones_por_anio,
    salario_integrado_estimado,
)
from lexintake.salario_minimo import Zona, salario_minimo

D = Decimal


def caso(**cambios):
    base = dict(
        fecha_ingreso=date(2021, 3, 1),
        fecha_separacion=date(2026, 8, 31),
        salario_diario=D("500"),
        salario_diario_integrado=D("540"),
        motivo=MotivoSeparacion.DESPIDO_INJUSTIFICADO,
    )
    base.update(cambios)
    return DatosCaso(**base)


# --- Art. 76: tabla de vacaciones -----------------------------------------


@pytest.mark.parametrize(
    "anio,dias",
    [(1, 12), (2, 14), (3, 16), (4, 18), (5, 20), (6, 22), (10, 22), (11, 24), (16, 26), (21, 28), (26, 30)],
)
def test_tabla_vacaciones_art_76(anio, dias):
    assert dias_vacaciones_por_anio(anio) == dias


# --- Antigüedad -------------------------------------------------------------


def test_antiguedad_con_fraccion():
    ant = calcular_antiguedad(date(2021, 3, 1), date(2026, 8, 31))
    assert (ant.anios_completos, ant.dias_en_curso, ant.dias_del_anio_en_curso) == (5, 184, 365)


def test_antiguedad_anio_exacto():
    ant = calcular_antiguedad(date(2016, 1, 1), date(2026, 12, 31))
    assert (ant.anios_completos, ant.dias_en_curso) == (11, 0)


def test_antiguedad_ingreso_29_febrero():
    ant = calcular_antiguedad(date(2024, 2, 29), date(2025, 2, 27))
    assert ant.anios_completos == 1
    assert ant.dias_en_curso == 0


# --- Caso 1: despido injustificado (arts. 48, 162, 87, 76, 80) ---------------


def test_despido_injustificado_conceptos_y_montos():
    res = calcular(caso())
    montos = {c.clave: c.monto for c in res.conceptos}
    assert montos == {
        "indemnizacion_3_meses": D("48600.00"),  # 90 × 540
        "prima_antiguedad": D("35666.63"),  # 12 × (5 + 184/365) × 540
        "aguinaldo_proporcional": D("4993.15"),  # 15 × 243/365 × 500
        "vacaciones_proporcionales": D("5545.21"),  # 22 × 184/365 × 500
        "prima_vacacional": D("1386.30"),  # 25 % × 5545.21
    }
    assert res.total == D("96191.29")
    assert any("20 días" in a for a in res.advertencias)
    assert all(c.fundamento for c in res.conceptos)


# --- Caso 2: rescisión imputable al patrón, con tope de prima ----------------


def test_rescision_por_patron_incluye_20_dias_y_tope():
    res = calcular(
        caso(
            fecha_ingreso=date(2016, 1, 1),
            fecha_separacion=date(2026, 12, 31),
            salario_diario=D("800"),
            salario_diario_integrado=D("1000"),
            motivo=MotivoSeparacion.RESCISION_POR_PATRON,
        )
    )
    assert res.concepto("indemnizacion_3_meses").monto == D("90000.00")
    assert res.concepto("indemnizacion_20_dias").monto == D("220000.00")  # 20 × 11 × 1000
    # Tope art. 486: 2 × 315.04 = 630.08; 12 × 11 × 630.08
    assert res.concepto("prima_antiguedad").monto == D("83170.56")
    assert res.concepto("aguinaldo_proporcional").monto == D("12000.00")  # año completo


def test_negativa_reinstalacion_incluye_20_dias():
    res = calcular(caso(motivo=MotivoSeparacion.NEGATIVA_REINSTALACION))
    assert res.concepto("indemnizacion_20_dias") is not None


def test_tope_zona_libre_frontera_norte():
    res = calcular(caso(salario_diario_integrado=D("1000"), zona=Zona.ZLFN))
    assert "tope 2 × SM $440.87" in res.concepto("prima_antiguedad").detalle


def test_piso_salario_minimo_en_prima():
    res = calcular(caso(salario_diario=D("200"), salario_diario_integrado=D("210")))
    assert "base $315.04" in res.concepto("prima_antiguedad").detalle


# --- Caso 3: renuncia y despido justificado ---------------------------------


def test_renuncia_menos_de_15_anios_sin_prima_ni_indemnizacion():
    res = calcular(caso(motivo=MotivoSeparacion.RENUNCIA))
    claves = {c.clave for c in res.conceptos}
    assert claves == {"aguinaldo_proporcional", "vacaciones_proporcionales", "prima_vacacional"}


def test_renuncia_15_anios_con_prima():
    res = calcular(caso(fecha_ingreso=date(2010, 1, 1), motivo=MotivoSeparacion.RENUNCIA))
    assert res.concepto("prima_antiguedad") is not None
    assert res.concepto("indemnizacion_3_meses") is None


def test_despido_justificado_paga_prima_sin_indemnizacion():
    res = calcular(caso(motivo=MotivoSeparacion.DESPIDO_JUSTIFICADO))
    assert res.concepto("prima_antiguedad") is not None
    assert res.concepto("indemnizacion_3_meses") is None


# --- Salario integrado y validaciones ---------------------------------------


def test_salario_integrado_estimado_con_advertencia():
    datos = caso(salario_diario_integrado=None)
    assert salario_integrado_estimado(datos, 6) == D("528.08")  # 500 × (1 + (15 + 5.5)/365)
    res = calcular(datos)
    assert res.concepto("indemnizacion_3_meses").monto == D("47527.20")
    assert any("art. 84" in a for a in res.advertencias)


def test_vacaciones_pendientes_y_prima_superior():
    res = calcular(caso(dias_vacaciones_pendientes=D("6"), porcentaje_prima_vacacional=D("50")))
    # (22 × 184/365 + 6) × 500 = 5545.21 + 3000
    assert res.concepto("vacaciones_proporcionales").monto == D("8545.21")
    assert res.concepto("prima_vacacional").monto == D("4272.61")
    assert any("516" in a for a in res.advertencias)


@pytest.mark.parametrize(
    "cambios",
    [
        dict(fecha_separacion=date(2020, 1, 1)),
        dict(salario_diario=D("0")),
        dict(dias_aguinaldo=10),
        dict(porcentaje_prima_vacacional=D("20")),
    ],
)
def test_validaciones(cambios):
    with pytest.raises(ValueError):
        caso(**cambios)


def test_salario_minimo_sin_cargar():
    with pytest.raises(ValueError):
        salario_minimo(2019)
