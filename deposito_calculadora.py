from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import List, Literal

TipoTasa = Literal["nominal_anual", "efectiva_anual"]
FrecuenciaCapitalizacion = Literal["mensual", "trimestral", "semestral", "anual", "diaria", "sin_capitalizacion"]

# Impuesto a las transacciones financieras (ITF) Perú: 0.005%
ITF_TASA = 0.00005


@dataclass
class ResultadoDeposito:
    capital_inicial: float
    capital_final: float
    interes_ganado: float  # interés neto a abonar
    interes_bruto: float
    interes_itf: float
    dias: int
    tasa_efectiva_anual: float
    tasa_efectiva_periodo: float
    detalle_fechas: List[date]
    detalle_saldos: List[float]


def _frecuencia_a_periodos_anuales(freq: FrecuenciaCapitalizacion) -> int:
    if freq == "diaria":
        return 365
    if freq == "mensual":
        return 12
    if freq == "trimestral":
        return 4
    if freq == "semestral":
        return 2
    if freq == "anual":
        return 1
    # sin_capitalizacion: usamos 1 para que no explote, pero luego manejamos simple
    return 1


def convertir_a_tasa_efectiva_anual(
    tasa: float,
    tipo: TipoTasa,
    freq_cap: FrecuenciaCapitalizacion,
) -> float:
    """
    Devuelve la tasa efectiva anual (TEA) equivalente.
    `tasa` debe venir en tanto por uno (0.40 = 40%).
    """
    if tipo == "efectiva_anual":
        return tasa

    # nominal_anual
    m = _frecuencia_a_periodos_anuales(freq_cap)
    return (1 + tasa / m) ** m - 1


def calcular_deposito_plazo_fijo(
    capital: float,
    tasa: float,
    tipo_tasa: TipoTasa,
    dias: int,
    freq_cap: FrecuenciaCapitalizacion = "sin_capitalizacion",
    reinvertir_intereses: bool = False,
    impuesto_renta: float = 0.0,
    fecha_inicio: date | None = None,
) -> ResultadoDeposito:
    """
    Calcula un depósito a plazo fijo.

    - `tasa`: ingresar en % (ej: 40 => 40%).
    - `impuesto_renta`: porcentaje sobre intereses ganados (ej: 15 => 15%).
    """
    if capital <= 0:
        raise ValueError("El capital debe ser mayor que 0.")
    if dias <= 0:
        raise ValueError("Los días deben ser mayores que 0.")
    if tasa < 0:
        raise ValueError("La tasa no puede ser negativa.")
    if not 0 <= impuesto_renta <= 100:
        raise ValueError("El impuesto debe estar entre 0 y 100%.")

    tasa_anual = tasa / 100.0
    impuesto = impuesto_renta / 100.0

    if fecha_inicio is None:
        fecha_inicio = date.today()

    # Tasa efectiva anual equivalente
    tea = convertir_a_tasa_efectiva_anual(tasa_anual, tipo_tasa, freq_cap)

    detalle_fechas: List[date] = [fecha_inicio]
    detalle_saldos: List[float] = [capital]

    if freq_cap == "sin_capitalizacion" or not reinvertir_intereses:
        # Interés simple sobre el capital inicial
        interes_bruto = capital * tea * dias / 365.0
        interes_despues_impuesto_renta = interes_bruto * (1 - impuesto)
        interes_itf = interes_despues_impuesto_renta * ITF_TASA
        interes_neto = interes_despues_impuesto_renta - interes_itf
        capital_final = capital + interes_neto

        detalle_fechas.append(fecha_inicio + timedelta(days=dias))
        detalle_saldos.append(capital_final)

        return ResultadoDeposito(
            capital_inicial=capital,
            capital_final=capital_final,
            interes_ganado=interes_neto,
            interes_bruto=interes_bruto,
            interes_itf=interes_itf,
            dias=dias,
            tasa_efectiva_anual=tea,
            tasa_efectiva_periodo=tea * dias / 365.0,
            detalle_fechas=detalle_fechas,
            detalle_saldos=detalle_saldos,
        )

    # Con capitalización (interés compuesto) y reinversión de intereses
    m = _frecuencia_a_periodos_anuales(freq_cap)
    dias_por_periodo = 365 // m

    saldo = capital
    fecha_actual = fecha_inicio

    dias_restantes = dias
    interes_bruto_total = 0.0
    interes_itf_total = 0.0

    while dias_restantes > 0:
        dias_periodo = min(dias_por_periodo, dias_restantes)
        tasa_periodo = tea * dias_periodo / 365.0
        interes_bruto_periodo = saldo * tasa_periodo
        interes_despues_impuesto_renta = interes_bruto_periodo * (1 - impuesto)
        interes_itf_periodo = interes_despues_impuesto_renta * ITF_TASA
        interes_neto_periodo = interes_despues_impuesto_renta - interes_itf_periodo

        interes_bruto_total += interes_bruto_periodo
        interes_itf_total += interes_itf_periodo

        saldo += interes_neto_periodo
        fecha_actual = fecha_actual + timedelta(days=dias_periodo)
        dias_restantes -= dias_periodo

        detalle_fechas.append(fecha_actual)
        detalle_saldos.append(saldo)

    interes_neto_total = saldo - capital

    return ResultadoDeposito(
        capital_inicial=capital,
        capital_final=saldo,
        interes_ganado=interes_neto_total,
        interes_bruto=interes_bruto_total,
        interes_itf=interes_itf_total,
        dias=dias,
        tasa_efectiva_anual=tea,
        tasa_efectiva_periodo=tea * dias / 365.0,
        detalle_fechas=detalle_fechas,
        detalle_saldos=detalle_saldos,
    )


def formatear_porcentaje(x: float) -> str:
    return f"{x * 100:.2f}%"

