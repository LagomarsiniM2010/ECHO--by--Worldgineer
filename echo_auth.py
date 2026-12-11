import streamlit as st
from supabase import create_client
import base64
from pathlib import Path
import extra_streamlit_components as stx
from cryptography.fernet import Fernet
from datetime import datetime, timedelta, timezone
import json
import time


# CONEXIÓN CON SUPABASE

SUPABASE_URL = "https://orxdeyhuwuulobqwnwfo.supabase.co"
SUPABASE_KEY = "sb_publishable_RMopXJCto8chTZoLY9spOA_q_D11-f3"

COOKIE_NAME = "echo_session_v2"
SESSION_SECONDS = 30 * 24 * 60 * 60


def servidor():

    if "supabase_client" not in st.session_state:

        st.session_state.supabase_client = create_client(
            SUPABASE_URL,
            SUPABASE_KEY
        )

    return st.session_state.supabase_client


# SISTEMA DE COOKIES

def gestor_cookies():

    return stx.CookieManager(
        key="echo_cookie_manager"
    )


def cifrado():

    return Fernet(
        st.secrets["ECHO_SESSION_KEY"].encode()
    )


# GUARDAR SESIÓN

def guardar_sesion(sesion, cookies):

    datos = {
        "refresh_token": sesion.refresh_token,
        "created_at": st.session_state.setdefault(
            "echo_session_created",
            time.time()
        )
    }

    token = cifrado().encrypt(
        json.dumps(datos).encode()
    ).decode()

    cookies.set(
        COOKIE_NAME,
        token,
        expires_at=datetime.fromtimestamp(
            datos["created_at"] + SESSION_SECONDS
        ),
        secure=True,
        same_site="lax",
        path="/",
        key="echo_guardar_cookie"
    )

    st.session_state.echo_refresh_guardado = (
        sesion.refresh_token
    )


# RECUPERAR SESIÓN GUARDADA

def recuperar_sesion(supabase, cookies):

    token = cookies.get(COOKIE_NAME) or st.context.cookies.get(COOKIE_NAME)

    if not token:
        return False

    try:

        datos = json.loads(
            cifrado().decrypt(
                token.encode(),
                ttl=SESSION_SECONDS
            ).decode()
        )

        if time.time() - datos["created_at"] >= SESSION_SECONDS:
            return False

        respuesta = supabase.auth.refresh_session(
            datos["refresh_token"]
        )

        if respuesta.session:

            usuario = supabase.auth.get_user()

            if usuario and usuario.user:

                st.session_state.echo_session_created = (
                    datos["created_at"]
                )

                guardar_sesion(
                    respuesta.session,
                    cookies
                )

                return True

    except Exception:

        st.session_state.pop("supabase_client", None)

    return False


# IMAGEN DE FONDO

def aplicar_fondo_login():

    ruta = Path(__file__).parent / "login3_bg.webp.png"

    if not ruta.exists():

        st.warning(
            "No se encontró la imagen de fondo."
        )

        return

    imagen = base64.b64encode(
        ruta.read_bytes()
    ).decode()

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


# AUTENTICACIÓN PRINCIPAL

def autenticar():

    supabase = servidor()
    cookies = gestor_cookies()

    st.caption("Sesión guardada: " + ("Sí" if cookies.get(COOKIE_NAME) else "No"))
    st.caption("Cookie recibida por Streamlit: " + ("Sí" if st.context.cookies.get(COOKIE_NAME) else "No"))

    # COMPROBAR SESIÓN ACTUAL

    try:

        sesion = supabase.auth.get_session()

        if sesion:

            usuario = supabase.auth.get_user()

            creada = st.session_state.get(
                "echo_session_created",
                0
            )

            if (
                usuario
                and usuario.user
                and time.time() - creada < SESSION_SECONDS
            ):

                if (
                    st.session_state.get(
                        "echo_refresh_guardado"
                    ) != sesion.refresh_token
                ):

                    guardar_sesion(sesion, cookies)

                return True

    except Exception:
        pass

    # RECUPERAR SESIÓN DEL NAVEGADOR

    if not st.session_state.get(
        "echo_recuperacion_intentada"
    ):

        if cookies.get(COOKIE_NAME) or st.context.cookies.get(COOKIE_NAME):
            st.session_state.echo_recuperacion_intentada = True

            if recuperar_sesion(supabase, cookies):
                return True

    supabase = servidor()

    # DISEÑO DE INICIO DE SESIÓN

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

        with st.form(
            "login",
            clear_on_submit=True
        ):

            correo = st.text_input(
                "Correo electrónico"
            )

            password = st.text_input(
                "Contraseña",
                type="password"
            )

            entrar = st.form_submit_button(
                "Iniciar sesión",
                use_container_width=True
            )

        if entrar:

            if not correo.strip() or not password:

                st.warning(
                    "Introduce tu correo y contraseña."
                )

            else:

                try:

                    respuesta = (
                        supabase.auth.sign_in_with_password({
                            "email": correo.strip(),
                            "password": password
                        })
                    )

                except Exception:

                    st.error(
                        "Correo o contraseña incorrectos, "
                        "o correo sin confirmar."
                    )

                else:

                    if respuesta.session:

                        st.session_state.echo_recuperacion_intentada = True
                        st.session_state.echo_session_created = (
                            time.time()
                        )

                        try:

                            guardar_sesion(
                                respuesta.session,
                                cookies
                            )

                        except Exception:

                            st.error(
                                "No se pudo guardar la sesión. "
                                "Verifica ECHO_SESSION_KEY."
                            )

                            return False

                        st.success("Sesión iniciada correctamente.")
                        st.info("Presiona Continuar a ECHO para terminar la prueba de sesión.")
                        st.button("Continuar a ECHO", key="continuar_login")
                        return False

    # CREAR CUENTA

    elif opcion == "Crear cuenta":

        with st.form(
            "registro",
            clear_on_submit=True
        ):

            correo = st.text_input(
                "Correo electrónico"
            )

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

            if not correo.strip():

                st.warning(
                    "Introduce tu correo electrónico."
                )

            elif len(password) < 12:

                st.error(
                    "La contraseña debe tener al menos "
                    "12 caracteres."
                )

            elif password != confirmar:

                st.error(
                    "Las contraseñas no coinciden."
                )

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

                    st.error(
                        "No se pudo crear la cuenta."
                    )

    # RECUPERAR CONTRASEÑA

    elif opcion == "Olvidé mi contraseña":

        with st.form("recuperacion"):

            correo = st.text_input(
                "Correo electrónico"
            )

            recuperar = st.form_submit_button(
                "Enviar enlace de recuperación",
                use_container_width=True
            )

        if recuperar:

            url = st.secrets.get("ECHO_RESET_URL")

            if not correo.strip():

                st.warning(
                    "Introduce tu correo electrónico."
                )

            elif not url:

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

                    st.error(
                        "No se pudo enviar la solicitud."
                    )

    return False


# CERRAR SESIÓN

def cerrar_sesion():

    try:

        servidor().auth.sign_out({
            "scope": "local"
        })

    except Exception:

        st.warning(
            "No se pudo confirmar el cierre remoto."
        )

    cookies = stx.CookieManager(
        key="echo_logout_manager"
    )

    cookies.set(
        COOKIE_NAME,
        "",
        expires_at=datetime.now(timezone.utc) - timedelta(days=1),
        secure=True,
        same_site="lax",
        path="/",
        key="echo_eliminar_cookie"
    )

    time.sleep(1)

    st.session_state.clear()

    st.session_state.echo_recuperacion_intentada = True

    st.rerun()
