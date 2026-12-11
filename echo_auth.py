
import streamlit as st
from supabase import create_client
import base64
from pathlib import Path

SUPABASE_URL = "https://orxdeyhuwuulobqwnwfo.supabase.co"
SUPABASE_KEY = "sb_publishable_RMopXJCto8chTZoLY9spOA_q_D11-f3"


def servidor():
    if "supabase_client" not in st.session_state:
        st.session_state.supabase_client = create_client(
            SUPABASE_URL,
            SUPABASE_KEY
        )

    return st.session_state.supabase_client

def aplicar_fondo_login():
    ruta = Path(__file__).parent / "login3_bg.webp.png"

    if not ruta.exists():
        st.warning("No se encontró la imagen de fondo.")
        return

    imagen = base64.b64encode(ruta.read_bytes()).decode()

    st.markdown(f"""
    <style>

    .stApp {{
        background-image: url("data:image/png;base64,{imagen}");
        background-size: cover;
        background-position: center;
        background-repeat: no-repeat;
        background-attachment: fixed;
    }}

    [data-testid="stHeader"] {{
        background: transparent;
    }}

    </style>
    """, unsafe_allow_html=True)

def autenticar():

    supabase = servidor()

    try:
        sesion = supabase.auth.get_session()

        if sesion:
            usuario = supabase.auth.get_user()

            if usuario and usuario.user:
                return True

    except Exception:
        pass

    aplicar_fondo_login()

    st.title("💙 ECHO")
    st.caption("Haz que tu mensaje retumbe")
    st.header("Bienvenido a ECHO")

    opcion = st.radio(
        "Selecciona una opción",
        [
            "Iniciar sesión",
            "Crear cuenta",
            "Olvidé mi contraseña"
        ],
        horizontal=True
    )

    # INICIAR SESIÓN

    if opcion == "Iniciar sesión":

        with st.form("login", clear_on_submit=True):

            correo = st.text_input("Correo electrónico")
            password = st.text_input(
                "Contraseña",
                type="password"
            )

            entrar = st.form_submit_button(
                "Iniciar sesión",
                use_container_width=True
            )

        if entrar:
            try:
                respuesta = supabase.auth.sign_in_with_password({
                    "email": correo.strip(),
                    "password": password
                })

                if respuesta.session:
                    st.rerun()

            except Exception:
                st.error(
                    "Correo o contraseña incorrectos, "
                    "o correo sin confirmar."
                )

    # CREAR CUENTA

    elif opcion == "Crear cuenta":

        with st.form("registro", clear_on_submit=True):

            correo = st.text_input("Correo electrónico")

            password = st.text_input(
                "Nueva contraseña",
                type="password"
            )

            confirmar = st.text_input(
                "Confirmar contraseña",
                type="password"
            )

            registrar = st.form_submit_button(
                "Crear cuenta",
                use_container_width=True
            )

        if registrar:

            if len(password) < 12:
                st.error(
                    "La contraseña debe tener al menos "
                    "12 caracteres."
                )

            elif password != confirmar:
                st.error("Las contraseñas no coinciden.")

            else:
                try:
                    supabase.auth.sign_up({
                        "email": correo.strip(),
                        "password": password
                    })

                    st.success(
                        "Si el registro procede, recibirás "
                        "un correo de confirmación."
                    )

                except Exception:
                    st.error("No se pudo crear la cuenta.")

    # RECUPERAR CONTRASEÑA

    elif opcion == "Olvidé mi contraseña":

        with st.form("recuperacion"):

            correo = st.text_input("Correo electrónico")

            recuperar = st.form_submit_button(
                "Enviar enlace de recuperación",
                use_container_width=True
            )

        if recuperar:

            url = st.secrets.get("ECHO_RESET_URL")

            if not url:
                st.info(
                    "La página de recuperación todavía "
                    "no está configurada."
                )

            else:
                try:
                    supabase.auth.reset_password_for_email(
                        correo.strip(),
                        {"redirect_to": url}
                    )

                    st.success(
                        "Si existe una cuenta asociada, "
                        "recibirás un correo de recuperación."
                    )

                except Exception:
                    st.error("No se pudo enviar la solicitud.")

    return False


# CERRAR SESIÓN

def cerrar_sesion():

    try:
        servidor().auth.sign_out()
    except Exception:
        pass

    st.session_state.clear()
    st.rerun()
