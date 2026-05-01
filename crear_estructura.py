import os

# Definir la estructura de carpetas
carpetas = [
    "app/static/css",
    "app/static/js",
    "app/static/img",
    "app/templates"
]

# Definir los archivos a crear
archivos = [
    "app/__init__.py",
    "app/rutas.py",
    "app/gemini_ia.py",
    "app/templates/base.html",
    "app/templates/chat.html",
    ".env",
    ".gitignore",
    "requirements.txt",
    "run.py"
]

print("Iniciando la construcción del proyecto...\n")

# Crear carpetas
for carpeta in carpetas:
    os.makedirs(carpeta, exist_ok=True)
    print(f"📁 Carpeta lista: {carpeta}")

# Crear archivos vacíos
for archivo in archivos:
    with open(archivo, 'w') as f:
        pass 
    print(f"📄 Archivo listo: {archivo}")

print("\n¡Estructura creada con éxito, mister! 🚀")