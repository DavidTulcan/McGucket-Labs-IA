from flask import Flask
from flask_sqlalchemy import SQLAlchemy
import os

app = Flask(__name__)

# Configuración de la base de datos (SQLite local)
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, '..', 'historial_ia.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = os.getenv("FLASK_SECRET_KEY", "super_secreto_upec_12345")
# Inicializamos la base de datos
db = SQLAlchemy(app)
basedir = os.path.abspath(os.path.dirname(__file__))
# Importamos rutas y modelos al final para evitar bucles
from app import rutas, modelos

# Crear las tablas automáticamente antes de arrancar
with app.app_context():
    db.create_all()