from app import app

if __name__ == '__main__':
    # Arrancamos el servidor en modo debug para que los cambios se reflejen al guardar
    app.run(debug=True, port=5000)