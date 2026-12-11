
import streamlit as st
from echo_auth import servidor, cerrar_sesion
from uuid import uuid4
from PIL import Image, ImageOps
from io import BytesIO


def preparar_foto(archivo):
    with Image.open(archivo) as imagen:
        imagen = ImageOps.exif_transpose(imagen)
        imagen = imagen.convert("RGB")
        imagen.thumbnail((1600, 1600))

        buffer = BytesIO()
        imagen.save(buffer, format="JPEG", quality=90)

        return buffer.getvalue()


def configuracion_inicial():

    supabase = servidor()

    try:
        usuario = supabase.auth.get_user().user
        uid = str(usuario.id)

        respuesta = (
            supabase.table("echo_profiles")
            .select("*")
            .eq("user_id", uid)
            .execute()
        )

        if respuesta.data:
            perfil = respuesta.data[0]

            if perfil["configuracion_completa"]:

                st.session_state.nombre = perfil["nombre"]
                st.session_state.lugar = perfil["lugar"]
                st.session_state.familiar = perfil["familiar"]
                st.session_state.telefono = perfil["telefono"]

                return True

    except Exception:
        st.error("No se pudo cargar tu configuración.")
        if st.button("Reintentar"):
            st.rerun()
        return False

    # DISEÑO DE LA CONFIGURACIÓN INICIAL

    st.markdown("""
    <style>

    .stApp {
        background: #F0F6FB;
    }

    .block-container {
        max-width: 850px;
        padding-top: 2rem;
    }

    h1, h2, h3 {
        color: #174A73 !important;
    }

    [data-testid="stMainBlockContainer"] p,
    [data-testid="stMainBlockContainer"] label {
        color: #174A73;
    }

    .stButton > button {
        background: #174A73;
        color: white;
        border-radius: 14px;
        min-height: 55px;
        width: 100%;
        border: none;
    }

    .stButton > button p {
        color: white !important;
    }

    [data-testid="stFileUploader"] {
        background: #FFFFFF;
        padding: 15px;
        border-radius: 14px;
        border: 1px solid #D2E5F5;
    }

    </style>
    """, unsafe_allow_html=True)

    st.title("💙 Bienvenido a ECHO")
    st.write("Vamos a personalizar tu experiencia.")

    paso = st.session_state.setdefault("onboarding_paso", 1)

    datos = st.session_state.setdefault(
        "onboarding_datos", {}
    )

    familia = st.session_state.setdefault(
        "onboarding_familia", []
    )

    st.progress(paso / 4)
    st.caption(f"Paso {paso} de 4")

    # PASO 1: INFORMACIÓN PERSONAL

    if paso == 1:

        st.header("👤 Sobre ti")

        nombre = st.text_input(
            "¿Cuál es tu nombre?",
            value=datos.get("nombre", "")
        )

        lugar = st.text_input(
            "¿Dónde vives?",
            value=datos.get("lugar", "")
        )

        if st.button("Continuar →"):

            if not nombre.strip() or not lugar.strip():
                st.warning("Completa todos los campos.")

            else:
                datos["nombre"] = nombre.strip()
                datos["lugar"] = lugar.strip()

                st.session_state.onboarding_paso = 2
                st.rerun()

    # PASO 2: PERSONA DE CONFIANZA

    elif paso == 2:

        st.header("🤝 Persona de confianza")

        familiar = st.text_input(
            "Nombre del cuidador",
            value=datos.get("familiar", "")
        )

        telefono = st.text_input(
            "Número de teléfono",
            value=datos.get("telefono", "")
        )

        if st.button("Continuar →"):

            if not familiar.strip() or not telefono.strip():
                st.warning("Completa todos los campos.")

            else:
                datos["familiar"] = familiar.strip()
                datos["telefono"] = telefono.strip()

                st.session_state.onboarding_paso = 3
                st.rerun()

    # PASO 3: SERES QUERIDOS

    elif paso == 3:

        st.header("❤️ Mis seres queridos")

        st.write(
            "Añade las personas importantes "
            "en tu vida."
        )

        with st.form(
            "agregar_familiar",
            clear_on_submit=True
        ):

            nombre_familiar = st.text_input("Nombre")

            parentesco = st.selectbox(
                "Parentesco",
                [
                    "Madre",
                    "Padre",
                    "Hijo/a",
                    "Nieto/a",
                    "Esposo/a",
                    "Hermano/a",
                    "Amigo/a",
                    "Cuidador/a",
                    "Otro"
                ]
            )

            foto = st.file_uploader(
                "Selecciona una fotografía",
                type=["jpg", "jpeg", "png", "webp"]
            )

            permiso = st.checkbox(
                "Tengo autorización para guardar esta foto."
            )

            agregar = st.form_submit_button(
                "Añadir ser querido"
            )

        if agregar:

            if not nombre_familiar.strip():
                st.warning("Escribe el nombre.")

            elif foto is not None and not permiso:
                st.warning("Confirma la autorización.")

            elif foto is not None and foto.size > 10485760:
                st.warning("La fotografía supera los 10 MB.")

            else:

                try:
                    foto_bytes = (
                        preparar_foto(foto)
                        if foto is not None
                        else None
                    )

                    familia.append({
                        "id": str(uuid4()),
                        "nombre": nombre_familiar.strip(),
                        "parentesco": parentesco,
                        "foto": foto_bytes
                    })

                    st.rerun()

                except Exception:
                    st.error("No se pudo procesar la imagen.")

        for persona in familia:

            with st.container(border=True):

                if persona["foto"]:
                    st.image(
                        persona["foto"],
                        width=180
                    )

                st.subheader(persona["nombre"])
                st.write(persona["parentesco"])

                if st.button(
                    "Eliminar",
                    key=f"eliminar_{persona['id']}"
                ):
                    familia.remove(persona)
                    st.rerun()

        if st.button("Continuar →"):

            st.session_state.onboarding_paso = 4
            st.rerun()

    # PASO 4: CONFIRMAR Y GUARDAR

    elif paso == 4:

        st.header("✨ Todo preparado")

        st.write("Revisa tu información.")

        st.write("Nombre:", datos["nombre"])
        st.write("Lugar:", datos["lugar"])
        st.write("Cuidador:", datos["familiar"])
        st.write("Teléfono:", datos["telefono"])
        st.write("Seres queridos:", len(familia))

        if st.button("Finalizar y entrar a ECHO"):

            try:

                with st.spinner("Guardando configuración..."):

                    perfil = {
                        "user_id": uid,
                        "nombre": datos["nombre"],
                        "lugar": datos["lugar"],
                        "familiar": datos["familiar"],
                        "telefono": datos["telefono"],
                        "configuracion_completa": False
                    }

                    supabase.table(
                        "echo_profiles"
                    ).upsert(perfil).execute()

                    for persona in familia:

                        ruta = None

                        if persona["foto"]:

                            ruta = (
                                f"{uid}/"
                                f"{persona['id']}.jpg"
                            )

                            supabase.storage.from_(
                                "echo_photos"
                            ).upload(
                                path=ruta,
                                file=persona["foto"],
                                file_options={
                                    "content-type": "image/jpeg",
                                    "upsert": "true"
                                }
                            )

                        supabase.table(
                            "echo_family"
                        ).upsert({
                            "id": persona["id"],
                            "user_id": uid,
                            "nombre": persona["nombre"],
                            "parentesco": persona["parentesco"],
                            "foto_path": ruta
                        }).execute()

                    supabase.table(
                        "echo_profiles"
                    ).update({
                        "configuracion_completa": True
                    }).eq(
                        "user_id", uid
                    ).execute()

                for clave in [
                    "onboarding_paso",
                    "onboarding_datos",
                    "onboarding_familia"
                ]:
                    st.session_state.pop(clave, None)

                st.rerun()

            except Exception:
                st.error(
                    "No se pudo guardar la configuración. "
                    "Inténtalo nuevamente."
                )

    if paso > 1:

        if st.button("← Atrás"):
            st.session_state.onboarding_paso -= 1
            st.rerun()

    st.divider()

    if st.button("Cerrar sesión"):
        cerrar_sesion()

    return False
