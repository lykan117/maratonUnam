import os
import secrets
import datetime
from datetime import timedelta, timezone # Importar timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, g
from werkzeug.security import generate_password_hash, check_password_hash
from bcrypt import hashpw, checkpw, gensalt
from bson.objectid import ObjectId


auth_bp = Blueprint('auth', __name__, template_folder='../templates/auth')


def send_recovery_email(email, token):
    """
    TODO: Implementar la lógica real de envío de correo aquí.
    Esto simula el envío del correo con el token de recuperación.
    """
    recovery_link = url_for('auth.reset_password', token=token, _external=True)
    print("---------------------------------------------------------")
    print(f"SIMULACIÓN DE CORREO DE RECUPERACIÓN ENVIADO A: {email}")
    print(f"TOKEN: {token}")
    print(f"ENLACE DE RECUPERACIÓN: {recovery_link}")
    print("---------------------------------------------------------")
    return True

@auth_bp.before_request
def check_session_expiry():
    """Verifica si la sesión ha expirado por inactividad (15 minutos)."""
    if 'user_id' in session and g.user:
        
        if 'last_activity' not in session:
            session.clear() 
            flash("Tu sesión fue invalidada. Por favor, inicia sesión de nuevo.", 'warning')
            return redirect(url_for('auth.login'))

        expiry_time = session['last_activity'] + timedelta(minutes=15)
       
        if datetime.datetime.now(datetime.timezone.utc) > expiry_time:
            session.clear()
            flash("Tu sesión ha expirado debido a 15 minutos de inactividad. Por favor, inicia sesión de nuevo.", 'warning')
            return redirect(url_for('auth.login'))
        
       
        session['last_activity'] = datetime.datetime.now(datetime.timezone.utc)
        session.modified = True


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if g.user:
        return redirect(url_for('participant.profile'))

    if request.method == 'POST':
        email = request.form.get('email').strip()
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        error = None

        if not email or not password or not confirm_password:
            error = "Todos los campos son obligatorios."
        elif password != confirm_password:
            error = "Las contraseñas no coinciden."
        elif len(password) < 8:
            error = "La contraseña debe tener al menos 8 caracteres."
        
        if error is None:
            if g.users.find_one({"email": email}):
                error = "El correo electrónico ya está registrado."
            else:
                password_bytes = password.encode('utf-8')
                hashed_password = hashpw(password_bytes, gensalt()).decode('utf-8')
                
                g.users.insert_one({
                    "email": email,
                    "password": hashed_password,
                    "is_admin": False
                })
                flash("Registro exitoso. Por favor, inicia sesión.", 'success')
                return redirect(url_for('auth.login'))

        if error:
            flash(error, 'error')

    return render_template('register.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if g.user:
        if g.user.get('is_admin'):
            return redirect(url_for('admin.dashboard'))
        return redirect(url_for('participant.profile'))

    if request.method == 'POST':
        email = request.form.get('email').strip()
        password = request.form.get('password')
        error = None
        
        user = g.users.find_one({"email": email})

        if user is None:
            error = "Usuario o contraseña incorrectos."
        elif not checkpw(password.encode('utf-8'), user['password'].encode('utf-8')):
            error = "Usuario o contraseña incorrectos."
        
        if error is None:
            session.clear()
            session['user_id'] = str(user['_id'])
            session.permanent = True

         
            session['last_activity'] = datetime.datetime.now(datetime.timezone.utc)
            
            if user.get('is_admin'):
                return redirect(url_for('admin.dashboard'))
            else:
                return redirect(url_for('participant.profile'))

        flash(error, 'error')

    return render_template('login.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    flash("Has cerrado sesión exitosamente.", 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email').strip()
        user = g.users.find_one({"email": email})

        if user:
            token = secrets.token_urlsafe(32)
            
          
            expiry = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)

            g.users.update_one(
                {"_id": user['_id']},
                {"$set": {"recovery_token": token, "recovery_token_expiry": expiry}}
            )

            send_recovery_email(email, token)
            
            flash("Si el correo está registrado, se ha enviado un enlace de recuperación.", 'success')
        else:
            flash("Si el correo está registrado, se ha enviado un enlace de recuperación.", 'success')
            
    return render_template('forgot_password.html')

@auth_bp.route('/reset_password/<token>', methods=['GET', 'POST'])
def reset_password(token):
 
    user = g.users.find_one({
        "recovery_token": token,
        "recovery_token_expiry": {"$gt": datetime.datetime.now(datetime.timezone.utc)}
    })

    if not user:
        flash("El enlace de recuperación es inválido o ha expirado.", 'error')
        return redirect(url_for('auth.forgot_password'))

    if request.method == 'POST':
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if password != confirm_password or len(password) < 8:
            flash("Las contraseñas no coinciden o son demasiado cortas (mínimo 8 caracteres).", 'error')
        else:
            password_bytes = password.encode('utf-8')
            hashed_password = hashpw(password_bytes, gensalt()).decode('utf-8')
            
            g.users.update_one(
                {"_id": user['_id']},
                {"$set": {"password": hashed_password}, 
                 "$unset": {"recovery_token": "", "recovery_token_expiry": ""}}
            )
            flash("Tu contraseña ha sido restablecida exitosamente. Por favor, inicia sesión.", 'success')
            return redirect(url_for('auth.login'))

    return render_template('reset_password.html', token=token)