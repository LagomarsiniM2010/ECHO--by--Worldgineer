import streamlit as st
import extra_streamlit_components as stx
from datetime import datetime, timedelta

st.title("ECHO - Prueba de cookies")

cookies = stx.CookieManager(key="test_manager")

if st.button("Guardar cookie de prueba"):
    cookies.set(
        "echo_test",
        "funciona",
        expires_at=datetime.now() + timedelta(days=30),
        path="/",
        same_site="lax",
        secure=True,
        key="guardar_test"
    )

st.write(
    "Cookie guardada:",
    cookies.get("echo_test") or "No encontrada"
)