import streamlit as st
from echo_auth import servidor, cerrar_sesion
from uuid import uuid4
from PIL import Image, ImageOps
from io import BytesIO


def preparar_foto(archivo):
    with Image.open(archivo) as imagen:
        imagen = ImageOps.exif_transpose(imagen)
        imagen = imagen.convert('RGB')
        imagen.thumbnail((1600, 1600))
        buffer = BytesIO()
        imagen.save(buffer, format='JPEG', quality=90)
        return buffer.getvalue()


def configuracion_inicial():
    supabase = servidor()
    try:
        usuario = supabase.auth.get_user().user
        uid = str(usuario.id)
        respuesta = supabase.table('echo_profiles').select('*').eq('user_id', uid).execute()
        if respuesta.data:
            perfil = respuesta.data[0]
            if perfil['configuracion_completa']:
                for campo in ('nombre', 'lugar', 'familiar', 'telefono'):
                    st.session_state[campo] = perfil[campo]
                return True
    except Exception:
        st.error('No se pudo cargar la configuración de esta cuenta.')
        if st.button('Reintentar'):
            st.rerun()
        if st.button('Cerrar sesión'):
            cerrar_sesion()
        return False

    st.markdown('''
    <style>
    .stApp { background: #F0F6FB; }
    .block-container { max-width: 850px; padding-top: 2rem; }
    h1, h2, h3 { color: #174A73 !important; }
    [data-testid="stMainBlockContainer"] p,
    [data-testid="stMainBlockContainer"] label { color: #174A73; }
    .stButton > button, .stFormSubmitButton > button {
        background: #174A73; color: white; border-radius: 14px;
        min-height: 55px; width: 100%; border: none;
    }
    .stButton > button p, .stFormSubmitButton > button p {
        color: white !important;
    }
    [data-testid="stFileUploader"] {
        background: #FFFFFF; padding: 15px; border-radius: 14px;
        border: 1px solid #D2E5F5;
    }
    </style>
    ''', unsafe_allow_html=True)

    st.title('💙 Bienvenido a ECHO')
    st.write('Configura ECHO para el adulto mayor que recibirá asistencia y acompañamiento. Puedes completar este proceso como familiar o cuidador.')
    st.caption('Los datos del adulto mayor no tienen que coincidir con los del titular de la cuenta.')

    if st.session_state.get('onboarding_uid') != uid:
        for clave in ('onboarding_paso', 'onboarding_datos', 'onboarding_familia'):
            st.session_state.pop(clave, None)
        st.session_state.onboarding_uid = uid

    paso = st.session_state.setdefault('onboarding_paso', 1)
    datos = st.session_state.setdefault('onboarding_datos', {})
    familia = st.session_state.setdefault('onboarding_familia', [])
    st.progress(paso / 4)
    st.caption(f'Paso {paso} de 4')

    # PASO 1: INFORMACIÓN DEL ADULTO MAYOR
    if paso == 1:
        st.header('👤 Información del adulto mayor')
        st.write('Introduce los datos de la persona que utilizará ECHO para recibir asistencia, no los del titular de la cuenta, salvo que sea la misma persona.')
        nombre = st.text_input('Nombre completo del adulto mayor', value=datos.get('nombre', ''), placeholder='Ejemplo: María Rodríguez')
        lugar = st.text_input('Lugar de residencia del adulto mayor', value=datos.get('lugar', ''), placeholder='Ejemplo: Mi hogar en Caguas')
        if st.button('Continuar →'):
            if not nombre.strip() or not lugar.strip():
                st.warning('Completa el nombre y el lugar de residencia del adulto mayor.')
            else:
                datos['nombre'] = nombre.strip()
                datos['lugar'] = lugar.strip()
                st.session_state.onboarding_paso = 2
                st.rerun()

    # PASO 2: INFORMACIÓN DEL CUIDADOR
    elif paso == 2:
        st.header('🤝 Cuidador principal')
        st.write('Introduce los datos de la persona de confianza responsable de asistir al adulto mayor. Si tú eres su cuidador principal, escribe tus propios datos.')
        familiar = st.text_input('Nombre completo del cuidador principal', value=datos.get('familiar', ''))
        telefono = st.text_input('Número de teléfono del cuidador principal', value=datos.get('telefono', ''), placeholder='787-000-0000')
        if st.button('Continuar →'):
            if not familiar.strip() or not telefono.strip():
                st.warning('Completa el nombre y el teléfono del cuidador principal.')
            else:
                datos['familiar'] = familiar.strip()
                datos['telefono'] = telefono.strip()
                st.session_state.onboarding_paso = 3
                st.rerun()

    # PASO 3: SERES QUERIDOS
    elif paso == 3:
        st.header('❤️ Seres queridos del adulto mayor')
        st.write(f'Añade personas importantes en la vida de {datos["nombre"]}, para ayudarle a reconocerlas y recordar quiénes son.')
        st.caption('Selecciona el parentesco desde la perspectiva del adulto mayor. Por ejemplo, si eres su nieto, selecciona Nieto/a.')
        with st.form('agregar_familiar', clear_on_submit=True):
            nombre_familiar = st.text_input('Nombre completo del ser querido')
            parentesco = st.selectbox('Parentesco con el adulto mayor', ['Madre', 'Padre', 'Hijo/a', 'Nieto/a', 'Esposo/a', 'Hermano/a', 'Amigo/a', 'Cuidador/a', 'Otro'])
            foto = st.file_uploader('Fotografía del ser querido (opcional)', type=['jpg', 'jpeg', 'png', 'webp'])
            permiso = st.checkbox('Tengo autorización para guardar los datos y, si corresponde, la fotografía de esta persona.')
            agregar = st.form_submit_button('Añadir ser querido')
        if agregar:
            if not nombre_familiar.strip():
                st.warning('Escribe el nombre del ser querido.')
            elif not permiso:
                st.warning('Confirma que tienes autorización para guardar esta información.')
            elif foto is not None and foto.size > 10485760:
                st.warning('La fotografía supera los 10 MB.')
            else:
                try:
                    foto_bytes = preparar_foto(foto) if foto is not None else None
                    familia.append({'id': str(uuid4()), 'nombre': nombre_familiar.strip(), 'parentesco': parentesco, 'foto': foto_bytes})
                    st.rerun()
                except Exception:
                    st.error('No se pudo procesar la imagen.')
        for persona in familia:
            with st.container(border=True):
                if persona['foto']:
                    st.image(persona['foto'], width=180)
                st.subheader(persona['nombre'])
                st.write(f'Parentesco con el adulto mayor: {persona["parentesco"]}')
                if st.button('Eliminar', key=f'eliminar_{persona["id"]}'):
                    familia.remove(persona)
                    st.rerun()
        if not familia:
            st.caption('Puedes continuar sin añadir seres queridos por ahora.')
        if st.button('Continuar →'):
            st.session_state.onboarding_paso = 4
            st.rerun()

    # PASO 4: CONFIRMAR Y GUARDAR
    elif paso == 4:
        st.header('✨ Revisar configuración')
        st.write('Verifica que los datos del adulto mayor y del cuidador sean correctos antes de guardar.')
        st.write('Nombre del adulto mayor:', datos['nombre'])
        st.write('Residencia del adulto mayor:', datos['lugar'])
        st.write('Nombre del cuidador principal:', datos['familiar'])
        st.write('Teléfono del cuidador principal:', datos['telefono'])
        st.write('Seres queridos añadidos:', len(familia))
        for persona in familia:
            st.write(f'{persona["nombre"]} — {persona["parentesco"]}')
        if st.button('Finalizar y entrar a ECHO'):
            try:
                with st.spinner('Guardando configuración...'):
                    perfil = {'user_id': uid, 'nombre': datos['nombre'], 'lugar': datos['lugar'], 'familiar': datos['familiar'], 'telefono': datos['telefono'], 'configuracion_completa': False}
                    supabase.table('echo_profiles').upsert(perfil).execute()
                    for persona in familia:
                        ruta = None
                        if persona['foto']:
                            ruta = f'{uid}/{persona["id"]}.jpg'
                            supabase.storage.from_('echo_photos').upload(path=ruta, file=persona['foto'], file_options={'content-type': 'image/jpeg', 'upsert': 'true'})
                        supabase.table('echo_family').upsert({'id': persona['id'], 'user_id': uid, 'nombre': persona['nombre'], 'parentesco': persona['parentesco'], 'foto_path': ruta}).execute()
                    supabase.table('echo_profiles').update({'configuracion_completa': True}).eq('user_id', uid).execute()
                for clave in ('onboarding_paso', 'onboarding_datos', 'onboarding_familia', 'onboarding_uid'):
                    st.session_state.pop(clave, None)
                st.rerun()
            except Exception:
                st.error('No se pudo guardar la configuración. Inténtalo nuevamente.')

    if paso > 1:
        if st.button('← Atrás'):
            st.session_state.onboarding_paso -= 1
            st.rerun()
    st.divider()
    if st.button('Cerrar sesión'):
        cerrar_sesion()
    return False
def mostrar_seres_queridos():

    supabase = servidor()

    st.subheader("❤️ Mis seres queridos")
    st.write("Estas son las personas importantes en tu vida.")

    try:
        usuario = supabase.auth.get_user().user
        uid = str(usuario.id)

        respuesta = (
            supabase.table("echo_family")
            .select("*")
            .eq("user_id", uid)
            .execute()
        )

        familiares = respuesta.data

        if not familiares:
            st.info("Todavía no hay seres queridos registrados.")
            return

        columnas = st.columns(2)

        for i, persona in enumerate(familiares):

            with columnas[i % 2]:

                with st.container(border=True):

                    if persona["foto_path"]:

                        try:
                            imagen = supabase.storage.from_(
                                "echo_photos"
                            ).download(persona["foto_path"])

                            st.image(
                                imagen,
                                use_container_width=True
                            )

                        except Exception:
                            st.warning("No se pudo cargar la fotografía.")

                    else:
                        st.caption("Sin fotografía")

                    st.subheader(persona["nombre"])
                    st.write(persona["parentesco"])

    except Exception:
        st.error("No se pudieron cargar los seres queridos.")