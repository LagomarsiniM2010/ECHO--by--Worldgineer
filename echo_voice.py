import re
import unicodedata
import time
import streamlit as st

voice = st.components.v2.component('echo_voice', html='''<div class="panel"><strong>🎙️ ECHO Voice</strong><p id="status" role="status">Iniciando micrófono…</p><button id="start">Activar escucha</button> <button id="stop">Detener</button><p>La escucha se inicia automáticamente si autorizaste el micrófono en este navegador. Puedes detenerla en cualquier momento. El navegador puede procesar el audio externamente.</p></div>''', css=''' .panel{background:#E8F1F5;color:#174A73;padding:16px;border-radius:14px} button{background:#174A73;color:white;padding:12px;border:0;border-radius:9px;font-size:18px;cursor:pointer} p{margin:8px 0} button:disabled{opacity:.45} ''', js=r'''
export default function({parentElement,setTriggerValue}) {
 const start=parentElement.querySelector('#start'), stop=parentElement.querySelector('#stop'), status=parentElement.querySelector('#status');
 const SR=window.SpeechRecognition || window.webkitSpeechRecognition;
 let wanted=false, rec=null, timer=null, failures=0, lastError='', started=0;
 const storageKey='echo_voice_consent_v1';
 function saved(){try{return localStorage.getItem(storageKey)==='yes';}catch(e){return false;}}
 function save(value){try{localStorage.setItem(storageKey,value);}catch(e){}}
 function display(text){status.textContent=text;start.disabled=wanted || !SR;stop.disabled=!wanted;}
 function end(){save('no');wanted=false;clearTimeout(timer);if(rec){try{rec.abort()}catch(e){}}display('Micrófono desactivado');}
 function launch(){
   if(!wanted)return;
   const current=new SR();rec=current;current.lang='es-PR';current.continuous=true;current.interimResults=false;
   lastError='';started=Date.now();
   current.onstart=()=>{if(wanted && rec===current)display('Reconocimiento iniciado; esperando audio…');};
   current.onaudiostart=()=>{if(wanted){save('yes');display('🟢 Escuchando…');}};
   current.onaudioend=()=>{if(wanted)display('Audio interrumpido…');};
   current.onresult=e=>{if(!wanted || rec!==current)return; const parts=[];for(let i=e.resultIndex;i<e.results.length;i++){if(e.results[i].isFinal)parts.push(e.results[i][0].transcript);}if(parts.length){failures=0;setTriggerValue('phrase',{id:crypto.randomUUID(),text:parts.join(' ').slice(0,500)});}};
   current.onerror=e=>{if(!wanted || rec!==current)return;lastError=e.error;if(['not-allowed','service-not-allowed','audio-capture','language-not-supported'].includes(e.error)){wanted=false;display('Micrófono no disponible: '+e.error);}};
   current.onend=()=>{if(rec!==current || !wanted)return;
     if(Date.now()-started<5000 || (lastError && lastError!=='no-speech'))failures++;else failures=0;
     if(failures>=8){wanted=false;display('Escucha detenida: '+(lastError||'desconexiones repetidas')+'. Revisa el micrófono y activa nuevamente.');return;}
     const delay=Math.min(12000,350*Math.pow(2,failures));
     display('Reconectando… '+(lastError?'('+lastError+') ':'')+'Micrófono temporalmente inactivo.');
     timer=setTimeout(launch,delay);
   };
   try{current.start()}catch(e){wanted=false;display('No se pudo iniciar: '+e.name);}
 }
 function begin(){if(wanted || !SR)return;wanted=true;failures=0;display('Iniciando micrófono…');launch();}
 start.onclick=begin;stop.onclick=end;
 if(!SR)display('Navegador incompatible. Prueba Chrome.');
 else if(saved())begin();
 else display('Autoriza la escucha una vez para activar el inicio automático.');
 return ()=>{wanted=false;clearTimeout(timer);if(rec){try{rec.abort()}catch(e){}}};
}
''')

NECESIDADES={
 'caida':('Me caí y necesito ayuda',5), 'ayuda':('Necesito ayuda',5),
 'agua':('Necesito agua',3), 'comida':('Necesito comida',3),
 'miedo':('Tengo miedo y necesito compañía',4), 'bano':('Necesito ir al baño',4),
 'dolor':('Tengo dolor y necesito atención',5), 'confusion':('Estoy confundido y necesito compañía',4),
 'tristeza':('Estoy triste y necesito compañía',3), 'cansancio':('Necesito descansar',3)
}

def normalizar(texto):
    return ''.join(c for c in unicodedata.normalize('NFD', texto.lower()) if unicodedata.category(c)!='Mn')

# Frases directas: respuesta rápida sin gastar consultas de IA.
PATRONES = [
 ('caida', r'me (?:cai|he caido|acabo de caer|resbale|tropece|fui al suelo)|(?:estoy|quede) en el (?:piso|suelo)|no (?:me puedo levantar|puedo levantarme)|perdi el equilibrio'),
 ('ayuda', r'auxilio|socorro|ayuda|ayudame|ayudenme|necesito ayuda|necesito que (?:vengas|venga alguien|me ayudes|me ayuden)|no puedo respirar|me (?:ahogo|estoy ahogando)|no puedo hacerlo sol[oa]|ven a ayudarme'),
 ('dolor', r'me (?:duele|duelen|lastime|lesione|her[i])(?: mucho)?(?: .+)?|tengo (?:mucho )?dolor(?: .+)?|siento dolor(?: .+)?|me siento mal|me hice dano'),
 ('bano', r'(?:necesito|quiero|tengo que|me urge) (?:ir al bano|orinar|defecar|hacer (?:pipi|popo|caca))|(?:llevame|acompaname) al bano|tengo ganas de (?:orinar|hacer pipi|ir al bano)'),
 ('agua', r'(?:tengo|siento) (?:mucha )?sed|(?:necesito|quiero|dame|traeme|buscame) (?:un poco de |un vaso de |algo de )?agua|(?:quiero|necesito) (?:beber|tomar algo|hidratarme)|(?:dame|traeme) algo (?:de |para )?(?:tomar|beber)|tengo la (?:boca|garganta) seca|se me seco la boca'),
 ('comida', r'(?:tengo|siento) (?:mucha )?hambre|(?:quiero|necesito) (?:comer|merendar|desayunar|almorzar|cenar|comida)|(?:dame|traeme) algo (?:de |para )?comer|no he comido|tengo el estomago vacio'),
 ('miedo', r'tengo (?:mucho )?(?:miedo|temor)|estoy (?:muy )?(?:asustad[oa]|nervios[oa]|atemorizad[oa])|me siento (?:insegur[oa]|asustad[oa])|no quiero estar sol[oa]'),
 ('confusion', r'no (?:se|recuerdo) donde estoy|no reconozco (?:este lugar|este sitio|donde estoy)|estoy (?:perdid[oa]|confundid[oa]|desorientad[oa])'),
 ('tristeza', r'estoy (?:muy )?triste|me siento (?:sol[oa]|triste)|quiero llorar|necesito compania|extrano a mi familia'),
 ('cansancio', r'estoy (?:muy )?(?:cansad[oa]|agotad[oa]|fatigad[oa])|(?:quiero|necesito) (?:descansar|acostarme|dormir)|no tengo fuerzas|tengo mucho sueno'),
]

def detectar(texto):
    t = normalizar(texto).strip(' .,!¡¿?;:')
    # Solo frases completas y directas: las negaciones, relatos y frases
    # complejas se delegan al clasificador cuando el usuario lo autoriza.
    t = re.sub(r'^(?:echo[, ]+|por favor[, ]+|oye[, ]+)+', '', t)
    t = re.sub(r'[, ]+por favor$', '', t)
    if re.search(r'\b(?:pero|aunque|ayer|antes|dijo|dice|significa|ejemplo|si|cuando|nunca|tampoco)\b', t):
        return None
    for categoria, patron in PATRONES:
        if re.fullmatch(patron, t):
            return categoria
    return None

def escuchar(enviar, clasificar):
    usar_ia=st.checkbox('Activar comprensión inteligente de frases (OpenRouter gratuito)',key='echo_voice_ai',value=False)
    st.caption('Actívala con consentimiento: las frases no reconocidas se envían a un proveedor externo. Usa únicamente datos ficticios durante las pruebas.')
    result=voice(key='echo_voice_global',on_phrase_change=lambda:None)
    evento=result.phrase
    if not isinstance(evento,dict) or not evento.get('id') or evento['id']==st.session_state.get('echo_ultimo_evento'):
        return
    st.session_state.echo_ultimo_evento=evento['id']
    texto=str(evento.get('text',''))[:500]
    categoria=detectar(texto)
    if not texto.strip():
        return
    if not categoria and usar_ia:
        try:
            categoria=clasificar(texto)
        except Exception:
            st.warning('IA no disponible. Las palabras clave siguen funcionando.')
    if categoria not in NECESIDADES:
        st.caption('No se identificó una necesidad. Si necesitas ayuda, usa el botón de asistencia.')
        return
    st.caption('Necesidad detectada: '+categoria)
    mensaje, prioridad=NECESIDADES[categoria]
    prev=st.session_state.setdefault('echo_avisos_voz',{})
    if time.monotonic()-prev.get(categoria,-1000)<(10 if prioridad>=5 else 30):
        return
    if enviar('ECHO Voz: '+mensaje,prioridad):
        prev[categoria]=time.monotonic()
        from datetime import datetime
        from zoneinfo import ZoneInfo
        hora=datetime.now(ZoneInfo('America/Puerto_Rico')).strftime('%I:%M %p')
        st.session_state.historial.append(hora+' - Voz: '+mensaje)
    else:
        st.error('Alerta por voz no enviada. Utiliza otro medio para pedir ayuda.')
