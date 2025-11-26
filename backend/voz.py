import pygame
import tempfile
import os
from gtts import gTTS

# Inicialización de pygame para audio
try:
    pygame.mixer.init()
except Exception as e:
    print("⚠️ No se pudo inicializar pygame.mixer:", e)

def hablar(texto):
    try:
        print(f"🗣️ Hablando: {texto}")
        tts = gTTS(text=texto, lang='es')

        # Guardar en archivo temporal
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as fp:
            nombre = fp.name
            tts.save(nombre)

        # Reproducir con pygame
        pygame.mixer.music.load(nombre)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            pygame.time.Clock().tick(10)

        # Eliminar archivo temporal
        os.remove(nombre)

    except Exception as e:
        print("⚠️ Error al generar/reproducir voz:", e)

# Ejemplo de uso
if __name__ == "__main__":
    hablar("Hola, esto es una prueba de texto a voz.")