import os
import requests
import base64
from dotenv import load_dotenv
from google import genai
from google.genai import types # Necesario para enviar imágenes a Gemini
from groq import Groq
import cohere
from openai import OpenAI

# 1. Cargar las variables secretas
load_dotenv()

# 2. Inicializar todos los clientes
gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
cohere_client = cohere.Client(os.getenv("COHERE_API_KEY"))
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
hf_api_key = os.getenv("HF_API_KEY")

# ==========================================
# FUNCIONES INDIVIDUALES DE CADA MOTOR (SOLO TEXTO)
# ==========================================
def ask_gemini(prompt):
    res = gemini_client.models.generate_content(model='gemini-2.0-flash', contents=prompt)
    return res.text

def ask_groq(prompt):
    res = groq_client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model="llama-3.1-8b-instant"
    )
    return res.choices[0].message.content

def ask_openai(prompt):
    res = openai_client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model="gpt-4o-mini"
    )
    return res.choices[0].message.content

def ask_cohere(prompt):
    res = cohere_client.chat(message=prompt, model="command-r")
    return res.text

def ask_huggingface(prompt):
    # Usamos la API REST directa de Hugging Face para el modelo Mistral
    url = "https://api-inference.huggingface.co/models/mistralai/Mistral-7B-Instruct-v0.2"
    headers = {"Authorization": f"Bearer {hf_api_key}"}
    payload = {"inputs": f"[INST] {prompt} [/INST]"}
    response = requests.post(url, headers=headers, json=payload)
    response.raise_for_status()
    texto_generado = response.json()[0]['generated_text']
    return texto_generado.split('[/INST]')[-1].strip()


# ==========================================
# EL CONTROLADOR DE CASCADA (FALLBACK)
# ==========================================
def obtener_respuesta_ia(mensaje_usuario, contexto_historial="", archivo_bytes=None, mime_type=None):
    
    prompt_sistema = """Eres el asistente virtual experto de SDGHuertos (Sistema de Gestión de Huertos Urbanos). 
Tu misión es ayudar a gestionar parcelas, organizar a los horticultores y dar consejos técnicos sobre agricultura urbana. 
Debes responder de manera profesional, técnica pero accesible. Nunca te salgas de este personaje."""
    
    prompt_completo = f"{prompt_sistema}\n\n"
    if contexto_historial:
        prompt_completo += f"Historial de la conversación:\n{contexto_historial}\n\n"
    prompt_completo += f"Nuevo mensaje del usuario: {mensaje_usuario}"

    # 🌟 VISIÓN ARTIFICIAL CON TRIPLE ESCUDO (Gemini -> OpenAI -> Groq)
    if archivo_bytes and mime_type and mime_type.startswith('image/'):
        b64_image = base64.b64encode(archivo_bytes).decode('utf-8')
        
        try:
            print(f"👁️ Intentando Visión con Gemini para {mime_type}...")
            respuesta = gemini_client.models.generate_content(
                model='gemini-2.0-flash',
                contents=[
                    types.Part.from_bytes(data=archivo_bytes, mime_type=mime_type),
                    prompt_completo
                ]
            )
            return respuesta.text
        except Exception as e_gemini:
            print("⚠️ Gemini Visión falló. Activando respaldo OpenAI...")
            try:
                res = openai_client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt_completo},
                                {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64_image}"}}
                            ]
                        }
                    ]
                )
                return res.choices[0].message.content
            except Exception as e_openai:
                print("⚠️ OpenAI Visión también falló. Activando TRIPLE respaldo con Groq (Llama 3.2 Vision)...")
                try:
                    res_groq = groq_client.chat.completions.create(
                        model="llama-3.2-11b-vision-preview", # Modelo visual de Llama en Groq
                        messages=[
                            {
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": prompt_completo},
                                    {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64_image}"}}
                                ]
                            }
                        ]
                    )
                    return res_groq.choices[0].message.content
                except Exception as e_groq:
                    return "Error crítico: Los 3 motores visuales (Google, OpenAI y Groq) rechazaron la conexión por límite de cuota. ¡El apocalipsis! 💀"

    # ==========================================
    # RUTA PARA TEXTO PURO (LOS 5 MOTORES)
    # ==========================================
    motores = [
        ("Gemini", ask_gemini),
        ("Groq (Llama 3.1)", ask_groq),
        ("OpenAI (GPT-4o)", ask_openai),
        ("Cohere (Command-R)", ask_cohere),
        ("Hugging Face (Mistral)", ask_huggingface)
    ]
    
    for nombre_motor, funcion_motor in motores:
        try:
            print(f"🔄 Conectando con {nombre_motor}...")
            respuesta = funcion_motor(prompt_completo) 
            print(f"✅ ¡Éxito! Respuesta obtenida de {nombre_motor}.")
            return respuesta
        except Exception as e:
            print(f"⚠️ {nombre_motor} falló: {str(e)[:150]}...")

    return "Error crítico: Los 5 servidores de IA están fuera de servicio."

# ZONA DE PRUEBAS
if __name__ == "__main__":
    print("Iniciando Escudos al Máximo...\n")
    respuesta = obtener_respuesta_ia("Dime qué es un clúster de servidores en una frase.")
    print("\n🤖 RESPUESTA FINAL:")
    print(respuesta)