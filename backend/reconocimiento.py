import speech_recognition as sr
from PIL import Image, ImageSequence
import os
import sys
import time
import numpy as np

# intento usar OpenCV para mostrar imagen en ventana controlada; si no está, se usa PIL.Image.show
try:
    import cv2
    _HAS_CV2 = True
except Exception:
    _HAS_CV2 = False

# Mapeo de comandos (incluye sinónimos) a archivos de GIF (ruta relativa a la carpeta videos/)
BASE_DIR = os.path.dirname(__file__)
VIDEOS_DIR = os.path.join(os.path.dirname(BASE_DIR), "videos")

comandos_map = {
    "hola": "hola.mp4",
    "adiós": "adios.mp4",
    "adios": "adios.mp4",
    "buenos días": "buenos_dias.mp4",
    "buenos dias": "buenos_dias.mp4",
    "buenas tardes": "buenas_tardes.mp4",
    "buenas noches": "buenas_noches.mp4",
    "gracias": "gracias.mp4",
    "por favor": "por_favor.mp4",
    "mucho gusto": "mucho_gusto.mp4",
    "bien": "bien.mp4",
    "hasta luego": "hasta_luego.mp4",
    # Números
    "cero": "0.mp4",
    "uno": "1.mp4",
    "dos": "2.mp4",
    "tres": "3.mp4",
    "cuatro": "4.mp4",
    "cinco": "5.mp4",
    "seis": "6.mp4",
    "siete": "7.mp4",
    "ocho": "8.mp4",
    "nueve": "9.mp4",
    "diez": "10.mp4",
}

def listar_microfonos():
    names = sr.Microphone.list_microphone_names()
    print("Micrófonos disponibles:")
    for i, name in enumerate(names):
        print(f"  [{i}] {name}")
    return names

def mostrar_video(ruta_archivo, repeticiones=2):
    """
    Muestra un video o GIF animado
    Soporta archivos .mp4, .avi, .gif
    """
    ruta = os.path.join(VIDEOS_DIR, ruta_archivo)
    if not os.path.isfile(ruta):
        print(f"❌ No se encontró el archivo: {ruta}")
        return
    
    extension = os.path.splitext(ruta_archivo)[1].lower()
    
    # Si es un GIF, usar PIL para extraer frames
    if extension == '.gif':
        try:
            gif = Image.open(ruta)
            frames = []
            durations = []
            
            for frame in ImageSequence.Iterator(gif):
                frame_rgb = frame.convert('RGB')
                frame_np = np.array(frame_rgb)
                frame_bgr = cv2.cvtColor(frame_np, cv2.COLOR_RGB2BGR)
                frames.append(frame_bgr)
                duration = frame.info.get('duration', 100)
                durations.append(duration)
            
            if not frames:
                print("❌ No se pudieron extraer frames del GIF")
                return
            
            window_name = "🤟 Seña LSC"
            cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
            cv2.resizeWindow(window_name, 800, 600)
            
            print(f"📺 Reproduciendo seña: {os.path.basename(ruta_archivo)}")
            
            for rep in range(repeticiones):
                for idx, frame in enumerate(frames):
                    cv2.imshow(window_name, frame)
                    delay = max(1, int(durations[idx]))
                    key = cv2.waitKey(delay)
                    if key == 27:  # ESC
                        cv2.destroyAllWindows()
                        return
            
            cv2.destroyAllWindows()
            print("✅ Reproducción completada")
            
        except Exception as e:
            print(f"❌ Error al mostrar el GIF: {e}")
            return
    
    # Si es un video (MP4, AVI, etc.), usar OpenCV VideoCapture
    else:
        try:
            cap = cv2.VideoCapture(ruta)
            
            if not cap.isOpened():
                print(f"❌ No se pudo abrir el video: {ruta}")
                return
            
            # Obtener información del video
            fps = cap.get(cv2.CAP_PROP_FPS)
            if fps == 0:
                fps = 30  # FPS por defecto
            
            delay = int(1000 / fps)  # Delay en milisegundos
            
            window_name = "🤟 Seña LSC"
            cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
            cv2.resizeWindow(window_name, 800, 600)
            
            print(f"📺 Reproduciendo seña: {os.path.basename(ruta_archivo)}")
            
            for rep in range(repeticiones):
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)  # Reiniciar al inicio
                
                while True:
                    ret, frame = cap.read()
                    if not ret:
                        break
                    
                    cv2.imshow(window_name, frame)
                    key = cv2.waitKey(delay)
                    
                    if key == 27:  # ESC
                        cap.release()
                        cv2.destroyAllWindows()
                        return
            
            cap.release()
            cv2.destroyAllWindows()
            print("✅ Reproducción completada")
            
        except Exception as e:
            print(f"❌ Error al reproducir el video: {e}")
            return

def escuchar_comando(device_index=None, timeout=5, phrase_time_limit=4):
    r = sr.Recognizer()
    mic_args = {}
    if device_index is not None:
        mic_args['device_index'] = device_index
    try:
        with sr.Microphone(**mic_args) as source:
            print("Calibrando ruido ambiente (1s)...")
            r.adjust_for_ambient_noise(source, duration=1)
            print("Escuchando...")
            audio = r.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
    except sr.WaitTimeoutError:
        print("Timeout esperando voz (silencio).")
        return None
    except Exception as e:
        print("Error accediendo al micrófono:", e)
        return None

    try:
        comando = r.recognize_google(audio, language='es-ES')
        comando = comando.lower().strip()
        print(f"Comando reconocido: {comando}")
        return comando
    except sr.UnknownValueError:
        print("No entendí el comando.")
        return None
    except sr.RequestError as e:
        print("Error de servicio de reconocimiento:", e)
        return None

def resolver_comando(texto):
    if texto is None:
        return None
    # buscar coincidencia exacta o que alguna clave esté contenida en el texto
    for key in comandos_map:
        if texto == key or key in texto:
            return comandos_map[key]
    return None

def main():
    print("=" * 60)
    print("🎤 RECONOCIMIENTO POR AUDIO - LSC")
    print("=" * 60)
    print("\nEste programa escucha tu voz y muestra la seña correspondiente")
    print("en Lengua de Señas Colombiana (LSC)\n")
    
    names = listar_microfonos()
    device_index = None
    if names:
        try:
            sel = input("\nElige índice de micrófono o ENTER para usar el predeterminado: ").strip()
            if sel != "":
                device_index = int(sel)
        except Exception:
            print("Selección inválida, usando predeterminado.")
    
    print("\n" + "=" * 60)
    print("💡 Comandos disponibles:")
    print("   - Saludos: hola, adiós, buenos días, buenas tardes, buenas noches")
    print("   - Cortesía: gracias, por favor, mucho gusto, bien, hasta luego")
    print("   - Números: cero, uno, dos, tres, cuatro, cinco, seis, siete, ocho, nueve, diez")
    print("\n🔴 Presiona Ctrl+C para salir")
    print("=" * 60 + "\n")
    
    try:
        while True:
            texto = escuchar_comando(device_index=device_index)
            ruta = resolver_comando(texto)
            if ruta:
                mostrar_video(ruta, repeticiones=2)
            else:
                if texto is not None:
                    print(f"⚠️  Comando '{texto}' no reconocido. Intenta con otro.")
    except KeyboardInterrupt:
        print("\n\n👋 Saliendo del programa...")
        try:
            if _HAS_CV2:
                cv2.destroyAllWindows()
        except Exception:
            pass

if __name__ == "__main__":
    main()