from echo_boricua import clasificar_local
import streamlit as st
from datetime import datetime
from zoneinfo import ZoneInfo
import base64
import requests
import os
import hmac
import streamlit.components.v1 as components
from PIL import Image
from io import BytesIO
from echo_ai import preguntar_ia, clasificar
from echo_voice import escuchar
from echo_auth import autenticar, cerrar_sesion
from echo_onboarding import configuracion_inicial, mostrar_seres_queridos
st.set_page_config(page_title="ECHO", page_icon="💙", layout="wide", initial_sidebar_state="auto")

if not autenticar():
    st.stop()

if not configuracion_inicial():
    st.stop()

# Sistema de notificaciones de ECHO
def enviar_notificacion(mensaje, prioridad=3):
    usuario = os.getenv("PUSHOVER_USER") or st.secrets.get("PUSHOVER_USER")
    token = os.getenv("PUSHOVER_TOKEN") or st.secrets.get("PUSHOVER_TOKEN")

    if not usuario or not token:
        st.error("Notificaciones no configuradas.")
        return False

    try:
        respuesta = requests.post(
            "https://api.pushover.net/1/messages.json",
            data={
                "token": token,
                "user": usuario,
                "title": "ECHO - Asistencia",
                "message": mensaje,
                "priority": 1 if prioridad >= 4 else 0,
                "sound": "pushover"
            },
            timeout=10
        )

        respuesta.raise_for_status()

        if respuesta.json().get("status") == 1:
            st.toast("Notificación enviada", icon="✅")
            return True
        else:
            st.error("No se pudo enviar la notificación.")

    except (requests.RequestException, ValueError):
        st.error("Error al enviar la notificación.")
    return False


# Colores de ECHO ayuda de IA
st.markdown("""
<style>

/* Diseño moderno, conservando el sidebar nativo */
.stApp { background: #F5F8FC; color: #202B33; }
[data-testid="stSidebar"] { background: #E8F1F5; transition-duration: 100ms !important; }
[data-testid="stSidebar"] p { color: #174A73; font-weight: 600; }

/* Flechas nativas de apertura y cierre, visibles sobre el fondo claro */
[data-testid="stSidebarCollapseButton"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"],
[data-testid="stSidebarCollapseButton"] button,
[data-testid="stSidebarCollapsedControl"] button,
[data-testid="collapsedControl"] button,
button[aria-label="Close sidebar"],
button[aria-label="Open sidebar"] {
    color: #174A73 !important;
    opacity: 1 !important;
    visibility: visible !important;
}
[data-testid="stSidebarCollapseButton"] svg,
[data-testid="stSidebarCollapsedControl"] svg,
[data-testid="collapsedControl"] svg {
    color: #174A73 !important;
    fill: currentColor !important;
    opacity: 1 !important;
}
[data-testid="stSidebarCollapseButton"] span,
[data-testid="stSidebarCollapsedControl"] span,
[data-testid="collapsedControl"] span {
    color: #174A73 !important;
    opacity: 1 !important;
}

[data-testid="stSidebar"] .stButton > button { background: #FFFFFF; color: #174A73; border: 1px solid #CCDDEB; min-height: 50px; font-size: 18px; text-align: left; justify-content: flex-start; box-shadow: none; }
[data-testid="stSidebar"] .stButton > button[kind="primary"] { background: #174A73; color: white; }
/* Contraste del texto en todas las opciones del menú */
[data-testid="stSidebar"] .stButton > button p { color: #174A73 !important; }
[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover { background: #D2E5F5; color: #174A73; }
[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover { background: #123B5D; color: #FFFFFF; }
[data-testid="stSidebar"] .stButton > button[kind="primary"] p,
[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover p { color: #FFFFFF !important; }
[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover p { color: #174A73 !important; }
.block-container { max-width: 1200px; padding-top: 2rem; }
.stApp p { font-size: 21px; line-height: 1.5; }
.stApp h1 { font-size: clamp(32px, 5vw, 48px); color: #174A73 !important; }
.stApp h2 { font-size: clamp(27px, 4vw, 38px); color: #174A73 !important; }
.stApp h3 { font-size: 28px; color: #174A73 !important; }
[data-testid="stAlert"] { border-radius: 16px; }
.stTextInput input { font-size: 20px; min-height: 52px; }
[data-testid="stMetricValue"] { font-size: 44px; }
.stApp [data-testid="stCaptionContainer"] p { font-size: 16px; }
.stButton > button, .stFormSubmitButton > button { background: #174A73; color: white; font-size: 21px; font-weight: 600; min-height: 64px; border-radius: 16px; width: 100%; box-shadow: 0 4px 12px #174A731A; }
.stButton > button:hover, .stFormSubmitButton > button:hover { background: #176B55; color: white; }
@media (max-width: 768px) { .block-container { padding: 1rem; } .stApp p { font-size: 18px; } }
@media (prefers-reduced-motion: reduce) { * { transition-duration: 0ms !important; } }

/* Colores de asistencia */
.st-key-caida button { background-color: #A42424; border: 2px solid #A42424; }
.st-key-agua button { background-color: #174A73; border: 2px solid #174A73; }
.st-key-comida button { background-color: #176B55; border: 2px solid #176B55; }
.st-key-miedo button { background-color: #A3450B; border: 2px solid #A3450B; }
.st-key-ayuda button { background-color: #8C3268; border: 2px solid #8C3268; }
.st-key-bano button { background-color: #315A91; border: 2px solid #315A91; }

/* Botones de asistencia */
.st-key-caida button,
.st-key-agua button,
.st-key-comida button,
.st-key-miedo button,
.st-key-ayuda button,
.st-key-bano button { color: white; font-size: 29px; font-weight: bold; min-height: 88px; border-radius: 14px; width: 100%; padding: 12px; }

/* Color cuando pasamos el mouse */
.st-key-caida button:hover,
.st-key-agua button:hover,
.st-key-comida button:hover,
.st-key-miedo button:hover,
.st-key-ayuda button:hover,
.st-key-bano button:hover { color: white; filter: brightness(0.85); }

/* Para navegar con el teclado */
.stButton > button:focus-visible { outline: 4px solid #D38A28; outline-offset: 3px; }

</style>
""", unsafe_allow_html=True)

# Cerrar diseño de UX


# Poner imagen en base64
with open("ECHO.png", "rb") as imagen:
    logo = base64.b64encode(imagen.read()).decode()

# LOGO
st.markdown(f"""
<div style="display: flex; align-items: center; gap: 5px;">
    <img src="data:image/png;base64,{logo}" width="110">
    <h1 style="margin: 0;">ECHO</h1>
</div>
""", unsafe_allow_html=True)

st.markdown('<p style="margin: 0 0 20px; font-size: 20px;">Haz que tu mensaje retumbe</p>', unsafe_allow_html=True)


# Guardamos la informacion
if "historial" not in st.session_state:
    st.session_state.historial = []

if "nombre" not in st.session_state:
    st.session_state.nombre = "Persona de prueba"

if "lugar" not in st.session_state:
    st.session_state.lugar = "Hogar de prueba"

if "familiar" not in st.session_state:
    st.session_state.familiar = "Cuidador de prueba"

if "telefono" not in st.session_state:
    st.session_state.telefono = "No configurado"


# Menu principal: botones nativos, sin campo de búsqueda ni teclado móvil
st.session_state.setdefault("pagina_echo", "Inicio")
st.session_state.setdefault("config_autorizada", False)
st.session_state.setdefault("foto_familiar", None)

def cambiar_pagina(pagina):
    st.session_state.pagina_echo = pagina
    st.session_state.config_autorizada = False

with st.sidebar:
    st.title("ECHO 💙")
    st.caption("Menú principal")
    for opcion in ["Inicio", "Asistencia", "Orientación", "Asistente", "Encargado", "Configuración"]:
        st.button(opcion, key="nav_echo_" + opcion, use_container_width=True,
                  type="primary" if st.session_state.pagina_echo == opcion else "secondary",
                  on_click=cambiar_pagina, args=(opcion,))

menu = st.session_state.pagina_echo

# Cierre inmediato al seleccionar una opción. Mejora opcional del navegador.
components.html("""
<script>
try {
    const d = window.parent.document;
    if (!d.__echoMenuListener) {
        d.__echoMenuListener = true;
        d.addEventListener('click', function(e) {
            const btn = e.target.closest('button');
            if (!btn || !btn.closest('[data-testid="stSidebar"]')) return;
            if (!['Inicio','Asistencia','Orientación','Asistente','Encargado','Configuración'].includes(btn.innerText.trim())) return;
            btn.blur();
            const sidebar = d.querySelector('[data-testid="stSidebar"]');
            const close = sidebar?.querySelector('[data-testid="stSidebarCollapseButton"] button, button[data-testid="stSidebarCollapseButton"], button[aria-label="Close sidebar"]');
            if (close && sidebar.getAttribute('aria-expanded') !== 'false') close.click();
        });
    }
} catch (_) { /* El control manual nativo sigue disponible. */ }
</script>
""", height=0, width=0)


# Aviso general del prototipo
st.caption("Prototipo: no sustituye un sistema de emergencia. No uses datos reales sin controles de acceso y consentimiento.")
# Inicio
if menu == "Inicio":
    st.header("Bienvenido a ECHO")
    escuchar(enviar_notificacion, clasificar)
    st.write("Aquí puedes encontrar información sobre cómo utilizar la aplicación y sus funcionalidades.")

    st.divider()
    st.markdown('<p style="text-align: center; font-size: 18px; color: #174A73;">© 2026 Worldgineer. Todos los derechos reservados.</p>', unsafe_allow_html=True)
    st.markdown('<p style="text-align: center; font-size: 16px; color: #52616B; margin-top: -20px;">ECHO | Haz que tu mensaje retumbe</p>', unsafe_allow_html=True)


# Asistencia
elif menu == "Asistencia":
    st.header("Asistencia")
    st.write("¿Qué necesitas?")

    # Primera fila
    col1, col2, col3 = st.columns(3, gap="medium")

    with col1:
        if st.button("Me caí", key="caida", use_container_width=True):
            st.success("Me caí y necesito ayuda")
            hora = datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%I:%M %p")
            st.session_state.historial.append(hora + " - Me caí")
            enviar_notificacion("Me caí y necesito ayuda", 5)

    with col2:
        if st.button("Tengo sed", key="agua", use_container_width=True):
            st.success("Necesito agua")
            hora = datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%I:%M %p")
            st.session_state.historial.append(hora + " - Tengo sed")
            enviar_notificacion("Necesito agua", 3)

    with col3:
        if st.button("Tengo hambre", key="comida", use_container_width=True):
            st.success("Necesito comida")
            hora = datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%I:%M %p")
            st.session_state.historial.append(hora + " - Tengo hambre")
            enviar_notificacion("Necesito comida", 3)

    # Segunda fila
    col4, col5, col6 = st.columns(3, gap="medium")

    with col4:
        if st.button("Tengo miedo", key="miedo", use_container_width=True):
            st.success("Necesito compañía")
            hora = datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%I:%M %p")
            st.session_state.historial.append(hora + " - Tengo miedo")
            enviar_notificacion("Tengo miedo y necesito compañía", 4)

    with col5:
        if st.button("Necesito ayuda", key="ayuda", use_container_width=True):
            st.success("Necesito alguien que me ayude")
            hora = datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%I:%M %p")
            st.session_state.historial.append(hora + " - Necesito ayuda")
            enviar_notificacion("Necesito ayuda", 5)

    with col6:
        if st.button("Tengo que ir al baño", key="bano", use_container_width=True):
            st.success("Necesito ir al baño")
            hora = datetime.now(ZoneInfo("America/Puerto_Rico")).strftime("%I:%M %p")
            st.session_state.historial.append(hora + " - Tengo que ir al baño")
            enviar_notificacion("Necesito ir al baño", 4)

    st.divider()
    st.markdown('<p style="text-align: center; font-size: 18px; color: #174A73;">© 2026 Worldgineer. Todos los derechos reservados.</p>', unsafe_allow_html=True)
    st.markdown('<p style="text-align: center; font-size: 16px; color: #52616B; margin-top: -20px;">ECHO | Haz que tu mensaje retumbe</p>', unsafe_allow_html=True)


# Orientación
elif menu == "Orientación":
    st.header("Mi orientación.")

    fecha = datetime.now(tz=ZoneInfo("America/Puerto_Rico")).strftime("%d/%m/%Y")

    # Datos actualizados desde Configuración
    st.subheader("Hola " + st.session_state.nombre + "!")
    st.write("📅 Hoy es: " + fecha)
    st.write("🏠 Estás en: " + st.session_state.lugar)

    st.subheader("👨‍👩‍👧 Mi persona de confianza")
    if st.session_state.foto_familiar:
        st.image(st.session_state.foto_familiar, width=260)
    st.write("Nombre: " + st.session_state.familiar)
    st.write("📞 Teléfono: " + st.session_state.telefono)

    st.divider()

    # Fotografías de los seres queridos guardadas en Supabase
    mostrar_seres_queridos()

    st.divider()

    # Mensaje para dar tranquilidad
    st.success("Estás en un lugar conocido. Si necesitas ayuda, puedes hablar con tu familiar o una persona de confianza.")

    st.divider()
    st.markdown('<p style="text-align: center; font-size: 18px; color: #174A73;">© 2026 Worldgineer. Todos los derechos reservados.</p>', unsafe_allow_html=True)
    st.markdown('<p style="text-align: center; font-size: 16px; color: #52616B; margin-top: -20px;">ECHO | Haz que tu mensaje retumbe</p>', unsafe_allow_html=True)


# Asistente
elif menu == "Asistente":
    st.header("ECHO AI")
    st.caption("Prueba con datos ficticios. Los mensajes se procesan mediante proveedores externos.")
    chat = st.session_state.setdefault("echo_chat", [])
    for msg in chat:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])
    if mensaje := st.chat_input("¿Cómo puedo ayudarte?"):
        with st.chat_message("user"):
            st.write(mensaje)
        with st.chat_message("assistant"):
            try:
                respuesta = preguntar_ia(mensaje, chat)
                st.write(respuesta)
                chat.extend([{"role":"user","content":mensaje},{"role":"assistant","content":respuesta}])
            except Exception:
                st.warning("IA no disponible. Puedes usar los botones de asistencia.")

# Encargado
elif menu == "Encargado":
    st.header("Encargado")

    # Mostramos los datos guardados
    st.subheader("Persona: " + st.session_state.nombre)
    if st.session_state.foto_familiar:
        st.image(st.session_state.foto_familiar, width=220, caption="Persona de confianza")
    st.write("🏠 Lugar: " + st.session_state.lugar)
    st.write("👨‍👩‍👧 Familiar: " + st.session_state.familiar)
    st.write("📞 Teléfono: " + st.session_state.telefono)

    st.divider()

    # Historial
    total = len(st.session_state.historial)
    st.metric("Mensajes recibidos", total)
    st.subheader("Historial de mensajes")

    if total == 0:
        st.info("Todavía no hay mensajes guardados.")
    else:
        for mensaje in st.session_state.historial:
            st.write("• " + mensaje)

    if st.button("Borrar historial"):
        st.session_state.historial = []
        st.rerun()

    st.divider()
    st.markdown('<p style="text-align: center; font-size: 18px; color: #174A73;">© 2026 Worldgineer. Todos los derechos reservados.</p>', unsafe_allow_html=True)
    st.markdown('<p style="text-align: center; font-size: 16px; color: #52616B; margin-top: -20px;">ECHO | Haz que tu mensaje retumbe</p>', unsafe_allow_html=True)


# Configuración
elif menu == "Configuración":
    st.header("Configuración")
    st.write("Acceso reservado al cuidador.")

    try:
        clave = os.getenv("ECHO_CONFIG_PASSWORD") or st.secrets.get("ECHO_CONFIG_PASSWORD")
    except Exception:
        clave = os.getenv("ECHO_CONFIG_PASSWORD")

    if not clave:
        st.warning("El administrador debe configurar ECHO_CONFIG_PASSWORD en Secrets.")
    elif not st.session_state.config_autorizada:
        with st.form("acceso_config", clear_on_submit=True):
            intento = st.text_input("Contraseña", type="password")
            entrar = st.form_submit_button("Desbloquear configuración")
        if entrar:
            if hmac.compare_digest(intento.encode("utf-8"), str(clave).encode("utf-8")):
                st.session_state.config_autorizada = True
                st.rerun()
            else:
                st.error("Contraseña incorrecta.")
    else:
        if st.button("🔒 Bloquear configuración"):
            st.session_state.config_autorizada = False
            st.rerun()

        with st.form("datos_config"):
            nombre = st.text_input("Nombre", value=st.session_state.nombre)
            lugar = st.text_input("Lugar", value=st.session_state.lugar)
            familiar = st.text_input("Familiar", value=st.session_state.familiar)
            telefono = st.text_input("Teléfono", value=st.session_state.telefono)
            st.subheader("Foto de la persona de confianza")
            if st.session_state.foto_familiar:
                st.image(st.session_state.foto_familiar, width=220)
            foto = st.file_uploader("Selecciona una foto de tu dispositivo", type=["png", "jpg", "jpeg", "webp"])
            eliminar = st.checkbox("Eliminar foto actual")
            guardar = st.form_submit_button("Guardar información")

        if guardar:
            foto_nueva = st.session_state.foto_familiar
            valida = True
            if eliminar:
                foto_nueva = None
            elif foto is not None:
                try:
                    if foto.size > 10 * 1024 * 1024:
                        raise ValueError("Foto demasiado grande")
                    with Image.open(foto) as img:
                        if img.width * img.height > 25_000_000:
                            raise ValueError("Resolución demasiado grande")
                        img = img.convert("RGB")
                        img.thumbnail((1000, 1000))
                        salida = BytesIO()
                        img.save(salida, format="JPEG", quality=88)
                        foto_nueva = salida.getvalue()
                except Exception:
                    valida = False
                    st.error("Usa una imagen válida de hasta 10 MB y 25 megapíxeles.")
            if valida:
                st.session_state.nombre = nombre
                st.session_state.lugar = lugar
                st.session_state.familiar = familiar
                st.session_state.telefono = telefono
                st.session_state.foto_familiar = foto_nueva
                st.session_state.config_autorizada = False
                st.toast("Información guardada. Configuración bloqueada.", icon="✅")
                st.rerun()

    st.divider()
    st.markdown('<p style="text-align: center; font-size: 18px; color: #174A73;">© 2026 Worldgineer. Todos los derechos reservados.</p>', unsafe_allow_html=True)
    st.markdown('<p style="text-align: center; font-size: 16px; color: #52616B; margin-top: -20px;">ECHO | Haz que tu mensaje retumbe</p>', unsafe_allow_html=True)
