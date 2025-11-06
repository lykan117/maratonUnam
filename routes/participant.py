import random
import os # <-- ¡LA CORRECCIÓN ESTÁ AQUÍ! Faltaba esta línea
import datetime
from flask import (
    Blueprint, render_template, request, session, redirect, url_for, flash, g,
    current_app, send_from_directory
)
from functools import wraps
from app import mongo, mail 
from bson.objectid import ObjectId
from pymongo import ReturnDocument
from flask_mail import Message 
from werkzeug.utils import secure_filename

participant_bp = Blueprint('participant', __name__, url_prefix='/participant')


def allowed_file(filename):
    """Verifica si la extensión del archivo es permitida."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if g.user is None: 
            flash('Debes iniciar sesión para acceder a esta página.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


def generate_folio():
    counters = mongo.db.counters
    result = counters.find_one_and_update(
        {'_id': 'marathon_folio'},
        {'$inc': {'sequence_value': 1}},
        upsert=True, 
        return_document=ReturnDocument.AFTER 
    )
    if not result:
        print("Error: No se pudo obtener la secuencia de folio atómicamente.")
        return str(random.randint(1000, 9999))
    new_sequence_number = result['sequence_value']
    folio = f"{new_sequence_number:04d}" 
    return folio


def send_registration_email(recipient, data, profile_url):
    try:
        subject = f"Confirmación de Registro - Maratón IIMAS 2026 - Folio {data['folio']}"
        body = f"""¡Felicidades, {data['nombre']}!

        Tu folio de registro es: *{data['folio']}*

        Estás inscrito en la Carrera Atlética IIMAS – 50 años/Aniversario.

        El siguiente paso es realizar tu pago, que puedes
        efectuar de cualquiera de las siguientes formas:

        1️⃣ Pago en línea:
        A través de la Tienda en Línea de la UNAM:
        https://www.tiendaenlinea.unam.mx

        2️⃣ Referencia bancaria
        (Esta información tengo que checarla).

        3️⃣ Pago presencial:
        En las instalaciones del IIMAS, edificio C, Departamento
        de Presupuesto, con Adriana Isabel Arteaga,
        de lunes a viernes de 9:00 a 14:30 hrs.
        Se aceptan tarjetas de débito, crédito o efectivo.

        💡 Importante:
        No olvides subir tu comprobante de pago en el sistema de
        registro:
        👉 https://www.iimas.unam.mx/50aniversario/carrera_atletica
"""
        msg = Message(subject, recipients=[recipient])
        msg.body = body
        mail.send(msg)
        print(f"Correo de confirmación enviado a {recipient}")
        return True
    except Exception as e:
        print(f"Error al enviar correo de confirmación a {recipient}: {e}")
        return False


@participant_bp.route('/register', methods=['GET', 'POST'])
@login_required
def register_marathon():
    user_id = g.user['_id'] 

    existing_registration = g.registrations.find_one({'user_id': user_id})
    if existing_registration:
        flash(f'Ya estás registrado con el folio: {existing_registration["folio"]}.', 'info')
        return redirect(url_for('participant.profile')) 

    if request.method == 'POST':
        form_data = request.form
        nombre = form_data.get('nombre')
        apellido = form_data.get('apellido')
        genero = form_data.get('genero')
        emergencia = form_data.get('emergencia')
        distancia = form_data.get('distancia')
        edad_str = form_data.get('edad')
        Tregistro = form_data.get('Tregistro')
        numeroE = form_data.get('numeroE')
        numeroT = form_data.get('numeroT')
        iimas = form_data.get('iimas')
        enfermedadesM = form_data.get('enfermedadesM')
        alergias = form_data.get('alergias')
        medicacion = form_data.get('medicacion')
        Tcamiseta = form_data.get('Tcamiseta')
        Cevento = form_data.get('Cevento')
        
 
        necesidades = form_data.get('necesidades') 
        
        acepto_terminos = form_data.get('acepto_terminos')
        acepto_privacidad = form_data.get('acepto_privacidad')
        user_email = g.user.get('email')
        error_message = None
        edad = None
        try:
            edad = int(edad_str) if edad_str and edad_str.isdigit() else None
        except ValueError:
            error_message = "Error en el formato de los campos numéricos (Edad)."
        
        required_fields = [
            nombre, apellido, genero, emergencia, distancia,
            Tregistro, Tcamiseta, Cevento,
            acepto_terminos, acepto_privacidad
        ]
        if not error_message and not edad:
            error_message = "La Edad es un campo numérico obligatorio."
        if not error_message and not all(required_fields):
            error_message = "Todos los campos obligatorios deben ser completados."

        if error_message:
            flash(error_message, 'error') 
           
            return render_template('participant/register_form.html', error=error_message, form_data=form_data)


        folio = generate_folio() 
        
      
        registration_data = { 
            'user_id': user_id, 
            'folio': folio,
            'nombre': nombre,
            'apellido': apellido,
            'email': user_email, 
            'edad': edad,
            'genero': genero,
            'emergencia': emergencia,
            'distancia': distancia,
            'iimas': iimas,
            'registro_tipo': Tregistro,
            'num_estudiante': numeroE,
            'num_trabajador': numeroT,
            'salud_info': {
                'enfermedades_medicas': enfermedadesM,
                'alergias': alergias,
                'medicacion_actual': medicacion,
            },
            'info_adicional': {
                'talla_camiseta': Tcamiseta,
                'como_se_entero': Cevento,
                'necesidades_especiales': necesidades,
            },
            'confirmacion': {
                'acepto_terminos': bool(acepto_terminos), 
                'acepto_privacidad': bool(acepto_privacidad),
            },
            'payment_status': 'En espera del Comprobante', 
            'registered_at': datetime.datetime.now() 
        }
        g.registrations.insert_one(registration_data)
        try:
            profile_url = url_for('participant.profile', _external=True)
            if send_registration_email(user_email, registration_data, profile_url):
                flash(f'¡Registro completado! Tu folio es: {folio}. Te hemos enviado un correo de confirmación.', 'success')
            else:
                flash(f'¡Registro completado! Tu folio es: {folio}. Hubo un error al enviar el correo, pero el registro se guardó.', 'warning')
        except Exception as e:
            print(f"Error crítico al intentar enviar correo: {e}")
            flash(f'¡Registro completado! Tu folio es: {folio}. Error al generar el enlace de correo.', 'warning')
        
        return redirect(url_for('participant.profile'))



    return render_template('participant/register_form.html', error=None, form_data={})



@participant_bp.route('/profile')
@login_required
def profile():
    user = g.user
    registration = g.registrations.find_one({'user_id': user['_id']})
    
    if registration:
        return render_template('participant/profile.html', user=user, registration=registration)
    else:
        flash('Aún no tienes un registro de maratón. ¡Regístrate ahora!', 'info')
        return redirect(url_for('participant.register_marathon'))


@participant_bp.route('/upload_proof', methods=['POST'])
@login_required
def upload_proof():
    user_id = g.user['_id']
    registration = g.registrations.find_one({'user_id': user_id})

    if not registration:
        flash('No se encontró tu registro para subir el archivo.', 'error')
        return redirect(url_for('participant.profile'))

    if 'payment_proof' not in request.files:
        flash('No se encontró la parte del archivo.', 'error')
        return redirect(url_for('participant.profile'))
    
    file = request.files['payment_proof']

    if file.filename == '':
        flash('No se seleccionó ningún archivo.', 'error')
        return redirect(url_for('participant.profile'))

    if file and allowed_file(file.filename):
        # Crear un nombre de archivo seguro y único (ej: FOLIO_timestamp_nombreoriginal.pdf)
        original_filename = secure_filename(file.filename)
        timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
        filename = f"{registration['folio']}_{timestamp}_{original_filename}"
        
    
        upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename) 
        
        try:
            
            file.save(upload_path)
            
           
            g.registrations.update_one(
                {'user_id': user_id},
                {'$set': {
                    'payment_status': 'Validacion Pendiente',
                    'upload_date': datetime.datetime.now(),
                    'payment_proof_path': filename 
                }}
            )
            flash('Comprobante de pago subido exitosamente. Pendiente de validación.', 'success')
        
        except Exception as e:
            flash(f'Error al guardar el archivo: {e}', 'error')

    else:
        flash('Tipo de archivo no permitido. Solo se aceptan PNG o PDF.', 'error')
        
    return redirect(url_for('participant.profile'))


# --- 5. Ruta de Descarga (LÓGICA REAL IMPLEMENTADA) ---
@participant_bp.route('/download_file/<filename>')
@login_required
def download_file(filename):
    # Seguridad: Asegurarse que el usuario solo pueda descargar SU propio archivo
    registration = g.registrations.find_one({
        'user_id': g.user['_id'],
        'payment_proof_path': filename
    })
    
    if not registration:
        flash('Archivo no encontrado o acceso denegado.', 'error')
        return redirect(url_for('participant.profile'))
        
    try:
        # Servir el archivo desde el directorio de UPLOADS
        # as_attachment=False (intenta mostrarlo en el navegador)
        # as_attachment=True (fuerza la descarga)
        return send_from_directory(
            current_app.config['UPLOAD_FOLDER'], 
            filename,
            as_attachment=False
        )
    except FileNotFoundError:
        flash('Error: El archivo no fue encontrado en el servidor.', 'error')
        return redirect(url_for('participant.profile'))