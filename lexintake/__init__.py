"""Lexintake Laboral: intake y cálculo de prestaciones laborales (México, LFT)."""

from .calculadora import Concepto, DatosCaso, MotivoSeparacion, Resultado, calcular
from .salario_minimo import Zona

__all__ = ["Concepto", "DatosCaso", "MotivoSeparacion", "Resultado", "Zona", "calcular"]
