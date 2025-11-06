from flask import Blueprint, render_template, request, redirect, url_for, flash, g, send_from_directory, current_app
from functools import wraps
from bson.objectid import ObjectId

admin_bp = Blueprint('admin', __name__, template_folder='../templates/admin')


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if g.user is None:
            flash("Acceso denegado. Por favor, inicie sesión.", 'warning')
            return redirect(url_for('auth.login'))
        if not g.user.get('is_admin'):
            flash("Permiso denegado. Solo para administradores.", 'error')
            return redirect(url_for('participant.profile'))
        return f(*args, **kwargs)
    return decorated_function



@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    
    status_filter = request.args.get('status', 'Validacion Pendiente')
    
    query = {}
    if status_filter != 'all':
        query['payment_status'] = status_filter

    registrations = g.registrations.find(query).sort([('registered_at', -1)])
    

    statuses = ['all', 'Pendiente', 'Validacion Pendiente', 'Aceptado', 'Rechazado']

    return render_template(
        'dashboard.html', 
        registrations=list(registrations),
        statuses=statuses,
        current_filter=status_filter
    )

@admin_bp.route('/validate/<registration_id>', methods=['POST'])
@admin_required
def validate_payment(registration_id):
    try:
        # Obtener la acción: 'accept' o 'reject'
        action = request.form.get('action')
        new_status = ""
        
        if action == 'Aceptado':
            new_status = 'Aceptado'
            flash_msg = f"Pago del registro {registration_id} ACEPTADO. El participante ha sido confirmado."
        elif action == 'Rechazado':
            new_status = 'Rechazado'
            flash_msg = f"Pago del registro {registration_id} RECHAZADO. El participante debe subir un nuevo comprobante."
        else:
            flash("Acción inválida.", 'error')
            return redirect(url_for('admin.dashboard'))

        # Actualizar el estado en la base de datos
        result = g.registrations.update_one(
            {"_id": ObjectId(registration_id)},
            {"$set": {"payment_status": new_status, "validated_by": g.user['email']}}
        )

        if result.modified_count == 1:
            flash(flash_msg, 'success')
        else:
            flash("Error: No se pudo actualizar el registro.", 'error')
            
    except Exception as e:
        flash(f"Error al validar el pago: {e}", 'error')

    return redirect(url_for('admin.dashboard', status='Validacion Pendiente'))

@admin_bp.route('/proof/<filename>')
@admin_required
def view_proof(filename):
    """Permite al administrador ver/descargar el comprobante de pago."""

    registration = g.registrations.find_one({"payment_proof_path": filename})
    
    if registration:
     
        return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)
    else:
        flash("Archivo no encontrado o acceso denegado.", 'error')
        return redirect(url_for('admin.dashboard'))
