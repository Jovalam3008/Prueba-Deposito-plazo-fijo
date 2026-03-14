import streamlit as st

from deposito_calculadora import (
    ResultadoDeposito,
    calcular_deposito_plazo_fijo,
    formatear_porcentaje,
)


def _layout_formulario() -> ResultadoDeposito | None:
    st.sidebar.header("Parámetros del depósito en soles (PEN)")

    capital = st.sidebar.number_input(
        "Monto del depósito (S/)", min_value=0.0, step=1000.0, value=100000.0, format="%.2f"
    )

    tasa_trea = st.sidebar.number_input(
        "TREA (% efectiva anual)",
        min_value=0.0,
        max_value=500.0,
        step=0.1,
        value=40.0,
        format="%.2f",
    )

    dias = st.sidebar.number_input(
        "Plazo pactado (días)",
        min_value=1,
        max_value=3650,
        step=1,
        value=30,
    )

    st.sidebar.markdown("Impuesto a la transacción financiera (ITF): **0.005%** (fijo)")

    calcular = st.sidebar.button("Calcular")

    if not calcular:
        return None

    try:
        resultado = calcular_deposito_plazo_fijo(
            capital=capital,
            tasa=tasa_trea,
            tipo_tasa="efectiva_anual",
            dias=dias,
            freq_cap="sin_capitalizacion",
            reinvertir_intereses=False,
            impuesto_renta=0.0,
        )
    except ValueError as e:
        st.error(str(e))
        return None

    return resultado


def _mostrar_resumen(resultado: ResultadoDeposito) -> None:
    col1, col2, col3 = st.columns(3)

    col1.metric("Capital inicial", f"S/ {resultado.capital_inicial:,.2f}")
    col2.metric("Capital final", f"S/ {resultado.capital_final:,.2f}")
    col3.metric("Total interés a ser abonado", f"S/ {resultado.interes_ganado:,.2f}")

    st.markdown("---")
    col4, col5 = st.columns(2)
    col4.metric("Plazo pactado (días)", resultado.dias)
    col5.metric("TREA", formatear_porcentaje(resultado.tasa_efectiva_anual))

    st.caption(
        f"Tasa efectiva para el período de {resultado.dias} días: "
        f"**{formatear_porcentaje(resultado.tasa_efectiva_periodo)}**. "
        "El interés mostrado ya considera el ITF de 0.005%."
    )


def _mostrar_grafico(resultado: ResultadoDeposito) -> None:
    import pandas as pd

    if len(resultado.detalle_fechas) <= 1:
        return

    df = pd.DataFrame(
        {
            "Fecha": resultado.detalle_fechas,
            "Saldo": resultado.detalle_saldos,
        }
    )
    df.set_index("Fecha", inplace=True)

    st.subheader("Evolución del saldo")
    st.line_chart(df)


def main() -> None:
    st.set_page_config(
        page_title="Calculadora Plazo Fijo en Soles",
        page_icon="💰",
        layout="centered",
    )

    st.title("Calculadora de Depósito a Plazo Fijo en Soles (PEN)")
    st.write(
        "Simula el rendimiento en moneda local con TREA, plazo pactado e ITF fijo de 0.005%."
    )

    resultado = _layout_formulario()
    if resultado is None:
        st.info("Completa los parámetros en la barra lateral y presiona **Calcular**.")
        return

    _mostrar_resumen(resultado)
    _mostrar_grafico(resultado)


if __name__ == "__main__":
    main()

