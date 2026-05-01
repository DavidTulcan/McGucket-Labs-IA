from app import db
from datetime import datetime

class SesionChat(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(100), nullable=False, default="Nueva Conversación")
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)
    # Relación: Una sesión tiene muchos mensajes
    mensajes = db.relationship('Mensaje', backref='sesion', lazy=True, cascade="all, delete-orphan")

class Mensaje(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sesion_id = db.Column(db.Integer, db.ForeignKey('sesion_chat.id'), nullable=False) # Llave foránea
    rol = db.Column(db.String(50), nullable=False)
    contenido = db.Column(db.Text, nullable=False)
    fecha = db.Column(db.DateTime, default=datetime.utcnow)