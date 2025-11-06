from flask import Flask, session, redirect, url_for, flash, g
from flask_pymongo import PyMongo
from flask_mail import Mail 
from bcrypt import hashpw, gensalt 

import os
import secrets
from bson.objectid import ObjectId 
from datetime import timedelta


mongo = PyMongo()
mail = Mail() 

def create_initial_admin(users_collection):
    """Crea un usuario administrador por defecto si no existe."""
    admin_email = "admin@marathon.com"
    if users_collection.find_one({"email": admin_email}) is None:
        
      
        password_bytes = "Admin2025!".encode('utf-8')
        hashed_password = hashpw(password_bytes, gensalt()).decode('utf-8')
       
        users_collection.insert_one({
            "email": admin_email,
            "password": hashed_password, 
            "is_admin": True
        })
        print(f"--- ADMINISTRADOR CREADO: {admin_email} / Admin2025! ---")


def create_app():
   
    app = Flask(__name__)

    app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", secrets.token_hex(16))

    app.config["MONGO_URI"] = os.environ.get("MONGO_URI", "mongodb://marathon_mongodb:27017/marathondb") 
    app.config["UPLOAD_FOLDER"] = os.path.join(os.getcwd(), 'uploads')
    app.config["ALLOWED_EXTENSIONS"] = {'png', 'pdf'}


    app.config['MAIL_SERVER'] = os.environ.get('MAIL_SERVER', 'correo.iimas.unam.mx')
    app.config['MAIL_PORT'] = int(os.environ.get('MAIL_PORT', 465)) 
    app.config['MAIL_USE_SSL'] = os.environ.get('MAIL_USE_SSL', 'True').lower() in ['true', '1', 't']
    app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME', 'registro-carrera@iimas.unam.mx')
    app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD', 'k1LLLKbj35Um-7PK')
    app.config['MAIL_DEFAULT_SENDER'] = os.environ.get('MAIL_DEFAULT_SENDER', 'registro-carrera@iimas.unam.mx')
    

   
    app.config['SESSION_PERMANENT'] = True 
 
    app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=15)

    
    mongo.init_app(app)
    mail.init_app(app)

  
    if not os.path.exists(app.config["UPLOAD_FOLDER"]):
        os.makedirs(app.config["UPLOAD_FOLDER"])


    @app.before_request
    def setup_db():
        """Asegura que las colecciones estén disponibles antes de cada petición."""
      
        if 'db' not in g:
            g.db = mongo.db
            g.users = g.db.users
            g.registrations = g.db.registrations
            
        
            g.users.create_index("email", unique=True)
            g.registrations.create_index("folio", unique=True)
            
            create_initial_admin(g.users)

 
    @app.before_request
    def load_logged_in_user():
        """Carga la información del usuario en 'g' si está autenticado en la sesión."""
        user_id = session.get('user_id')
        if user_id is None:
            g.user = None
        else:
            try:
               
                user_object_id = ObjectId(user_id)
                g.user = g.users.find_one({"_id": user_object_id})
            except:
                g.user = None


    from routes.auth import auth_bp
    from routes.participant import participant_bp
    from routes.admin import admin_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(participant_bp, url_prefix='/participant')
    app.register_blueprint(admin_bp, url_prefix='/admin')

 
    @app.route('/')
    def home():
        """Ruta de la página de inicio."""
        return redirect(url_for('participant.profile')) 

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
