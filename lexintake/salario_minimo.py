"""Salarios mínimos diarios vigentes (CONASAMI).

Se usan como piso y tope de la base salarial de la prima de antigüedad
(arts. 162, 485 y 486 LFT). En materia laboral se aplica el salario mínimo,
no la UMA.

Fuentes:
- 2026: Resolución CONASAMI publicada en el DOF en diciembre de 2025
  (general $315.04; Zona Libre de la Frontera Norte $440.87).
- 2027: Resolución CONASAMI anunciada en diciembre de 2026
  (general $348.12, +10.5 %; ZLFN $462.91, +5 %). Verificar contra la
  publicación oficial en el DOF antes de usar en un asunto real.
"""

from __future__ import annotations

from decimal import Decimal
from enum import Enum


class Zona(str, Enum):
    GENERAL = "general"
    ZLFN = "zona_libre_frontera_norte"


SALARIOS_MINIMOS: dict[int, dict[Zona, Decimal]] = {
    2026: {Zona.GENERAL: Decimal("315.04"), Zona.ZLFN: Decimal("440.87")},
    2027: {Zona.GENERAL: Decimal("348.12"), Zona.ZLFN: Decimal("462.91")},
}


def salario_minimo(anio: int, zona: Zona = Zona.GENERAL) -> Decimal:
    """Devuelve el salario mínimo diario del año y zona indicados."""
    try:
        return SALARIOS_MINIMOS[anio][zona]
    except KeyError as exc:
        raise ValueError(
            f"No hay salario mínimo cargado para {anio} ({zona.value}). "
            "Agrégalo en lexintake/salario_minimo.py con su fuente."
        ) from exc
