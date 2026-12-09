"""A small internal dashboard that calls the same API as the SOC client."""
import os

import httpx
import streamlit as st

st.set_page_config(page_title="Triaje de flujos", layout="centered")
st.title("Triaje de flujos")
st.caption("Piloto SOC · Revisión humana en modo sombra")

with st.form("flow"):
    first, second = st.columns(2)
    with first:
        duration = st.number_input("Duración del flujo (µs)", min_value=0, value=2492)
        packets = st.number_input("Paquetes hacia delante", min_value=0, value=2)
    with second:
        bytes_rate = st.number_input("Tasa de bytes (bytes/s)", min_value=0.0, value=14847.51)
        backward_std = st.number_input(
            "Desviación del tamaño de retorno (bytes)", min_value=0.0, value=0.0,
        )
    submitted = st.form_submit_button("Evaluar flujo", type="primary")

if submitted:
    endpoint = os.environ.get("SOC_API_URL", "http://127.0.0.1:8011/predict")
    secret = os.environ.get("SOC_API_KEY", "")
    payload = {
        "Flow Duration": duration, "Total Fwd Packets": packets,
        "Flow Bytes/s": bytes_rate, "Bwd Packet Length Std": backward_std,
    }
    try:
        response = httpx.post(endpoint, json=payload, headers={"x-api-key": secret}, timeout=5.0)
        response.raise_for_status()
        result = response.json()
    except httpx.HTTPError:
        st.error("La puntuación no está disponible. Conserva el flujo en la cola de revisión manual.")
    else:
        status = "Revisión sugerida" if result["alerta"] else "Sin alerta del modelo"
        score_column, decision_column = st.columns(2)
        score_column.metric("Puntuación (0–1)", f"{result['score']:.4f}")
        decision_column.caption("Decisión de triaje")
        decision_column.success(status)
