import mimetypes
import base64
import PyPDF2
from io import BytesIO
# NUEVO: Importamos session y flash para el login
from flask import render_template, request, jsonify, redirect, url_for, session, flash 
from app import app, db
from app.modelos import SesionChat, Mensaje
from app.gemini_ia import obtener_respuesta_ia

# ==========================================
# 🌟 LOGICA DE LOGIN INSTITUCIONAL UPEC
# ==========================================

@app.route('/index') # Renombramos la ruta original temporalmente
def index_login():
    # Si ya está logueado, lo mandamos directo al chat
    if 'usuario_email' in session:
        return redirect(url_for('chat_workspace'))
    return render_template('index.html') # Carga la nueva pantalla de login

@app.route('/login', methods=['POST'])
def procesar_login():
    email = request.form.get('email')
    password = request.form.get('password') # Password simbólico, solo validamos dominio
    
    if not email:
        flash("Por favor, ingresa tu correo institucional.", "error")
        return redirect(url_for('index_login'))

    # 🛑 REGLA DE ORO: Solo terminologías @upec.edu.ec
    if not email.lower().endswith('@upec.edu.ec'):
        flash("Acceso denegado. Se requiere un correo institucional @upec.edu.ec (Ej: jonathan.tulcan@upec.edu.ec)", "error")
        return redirect(url_for('index_login'))

    # Si pasa la validación, creamos la sesión
    session['usuario_email'] = email.lower()
    session.permanent = True # La sesión dura aunque cierre el navegador
    flash(f"¡Bienvenido, {email.split('@')[0]}!", "success")
    return redirect(url_for('chat_workspace'))

@app.route('/logout')
def logout():
    session.pop('usuario_email', None) # Borramos la sesión
    return redirect(url_for('index_login'))

# ==========================================
# 💬 RUTAS DEL CHAT (Protegidas)
# ==========================================

# NUEVO: Decorador para proteger rutas
from functools import wraps
def requiere_login(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'usuario_email' not in session:
            flash("Debes iniciar sesión para acceder a la terminal.", "error")
            return redirect(url_for('index_login'))
        return f(*args, **kwargs)
    return decorated_function

# La ruta '/' principal ahora redirige al Workspace si está logueado
@app.route('/')
@requiere_login
def chat_workspace():
    ultima_sesion = SesionChat.query.order_by(SesionChat.fecha_creacion.desc()).first()
    if not ultima_sesion:
        nueva_sesion = SesionChat(titulo="Conversación Inicial")
        db.session.add(nueva_sesion)
        db.session.commit()
        return redirect(url_for('ver_chat', sesion_id=nueva_sesion.id))
    return redirect(url_for('ver_chat', sesion_id=ultima_sesion.id))

@app.route('/nuevo_chat')
@requiere_login
def nuevo_chat():
    nueva_sesion = SesionChat(titulo="Nueva Conversación")
    db.session.add(nueva_sesion)
    db.session.commit()
    return redirect(url_for('ver_chat', sesion_id=nueva_sesion.id))

@app.route('/chat/<int:sesion_id>')
@requiere_login
def ver_chat(sesion_id):
    sesiones = SesionChat.query.order_by(SesionChat.fecha_creacion.desc()).all()
    sesion_actual = SesionChat.query.get_or_404(sesion_id)
    mensajes_db = Mensaje.query.filter_by(sesion_id=sesion_id).order_by(Mensaje.fecha.asc()).all()
    historial = [{"rol": m.rol, "contenido": m.contenido} for m in mensajes_db]
    return render_template('chat.html', sesiones=sesiones, sesion_actual=sesion_actual, historial=historial)

@app.route('/enviar_mensaje', methods=['POST'])
@requiere_login # Protección también en el backend
def enviar_mensaje():
    datos = request.json
    mensaje_usuario = datos.get('mensaje')
    sesion_id = datos.get('sesion_id')
    archivo_b64 = datos.get('archivo_b64')
    nombre_archivo = datos.get('nombre_archivo')
    
    if not mensaje_usuario or not sesion_id:
        return jsonify({'error': 'Datos incompletos'}), 400
        
    archivo_bytes = None
    mime_type = None
    mensaje_oculto_ia = mensaje_usuario

    if archivo_b64 and nombre_archivo:
        archivo_bytes = base64.b64decode(archivo_b64)
        mime_type, _ = mimetypes.guess_type(nombre_archivo)

        if nombre_archivo.lower().endswith('.pdf'):
            try:
                lector = PyPDF2.PdfReader(BytesIO(archivo_bytes))
                texto_pdf = "".join([pagina.extract_text() for pagina in lector.pages])
                mensaje_oculto_ia = f"Documento adjunto '{nombre_archivo}':\n{texto_pdf[:4000]}\n\nPregunta del usuario: {mensaje_usuario}"
                archivo_bytes = None
            except Exception as e:
                print("Error procesando PDF:", e)
                mensaje_oculto_ia = mensaje_usuario

    sesion = SesionChat.query.get(sesion_id)
    if Mensaje.query.filter_by(sesion_id=sesion_id).count() == 0:
        nuevo_titulo = mensaje_usuario[:30] + "..." if len(mensaje_usuario) > 30 else mensaje_usuario
        sesion.titulo = nuevo_titulo
    else:
        nuevo_titulo = None
    
    db.session.add(Mensaje(sesion_id=sesion_id, rol='usuario', contenido=mensaje_usuario))
    db.session.commit()
    
    ultimos_mensajes = Mensaje.query.filter_by(sesion_id=sesion_id).order_by(Mensaje.id.desc()).limit(6).all()
    contexto_texto = "".join([f"{m.rol.upper()}: {m.contenido}\n" for m in reversed(ultimos_mensajes)])
        
    respuesta_ia = obtener_respuesta_ia(
        mensaje_usuario=mensaje_oculto_ia, 
        contexto_historial=contexto_texto,
        archivo_bytes=archivo_bytes,
        mime_type=mime_type
    )
    
    db.session.add(Mensaje(sesion_id=sesion_id, rol='ia', contenido=respuesta_ia))
    db.session.commit()
    
    return jsonify({'respuesta': respuesta_ia, 'nuevo_titulo': nuevo_titulo})

# MICROSERVICIO (Este lo dejamos libre si lo usas de API, o protégelo también si gustas)
@app.route('/api/v1/consultar', methods=['POST'])
def api_microservicio():
    datos = request.json
    pregunta = datos.get('pregunta')
    if not pregunta:
        return jsonify({"status": "error", "mensaje": "Falta la pregunta"}), 400
    respuesta = obtener_respuesta_ia(pregunta)
    return jsonify({"status": "success", "datos": {"pregunta": pregunta, "respuesta": respuesta}}), 200