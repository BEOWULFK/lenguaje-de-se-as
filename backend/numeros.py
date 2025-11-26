import cv2
import mediapipe as mp
import threading
from gtts import gTTS
import tempfile
import pygame
import time
import os
import math

# === Constantes ===
STABLE_REQUIRED = 3
ABSENT_REQUIRED = 10
ANGLE_THRESH = 0.75
HAND_SIZE_MIN = 0.02

# === Inicialización MediaPipe ===
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

# === Inicialización pygame para audio ===
try:
    pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
except Exception as e:
    print("⚠️ No se pudo inicializar pygame.mixer:", e)

# === Variables de cierre ===
cerrar = False

# === Funciones de voz ===
def hablar_blocking(texto):
    try:
        tts = gTTS(text=texto, lang='es')
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as fp:
            nombre = fp.name
            tts.save(nombre)

        try:
            pygame.mixer.music.load(nombre)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                time.sleep(0.05)
        except Exception:
            try:
                os.startfile(nombre)
                time.sleep(1.0)
            except Exception:
                pass
        try:
            os.remove(nombre)
        except Exception:
            pass
    except Exception as e:
        print("⚠️ Error al generar/reproducir voz:", e)

def hablar_async(texto):
    t = threading.Thread(target=hablar_blocking, args=(texto,), daemon=True)
    t.start()

# === Utilidades geométricas ===
def distancia(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)

def angulo_cos(v1, v2):
    dot = v1[0]*v2[0] + v1[1]*v2[1]
    n1 = math.hypot(v1[0], v1[1])
    n2 = math.hypot(v2[0], v2[1])
    if n1 * n2 == 0:
        return 0
    return dot / (n1 * n2)

# === Detección de dedos levantados ===
def dedos_levantados(hand_landmarks, handedness_label):
    lm = hand_landmarks.landmark
    wrist = lm[0]
    middle_mcp = lm[9]
    index_mcp = lm[5]
    hand_size = max(distancia(wrist, middle_mcp), distancia(wrist, index_mcp))
    
    if hand_size < HAND_SIZE_MIN:
        return [0,0,0,0,0]

    vertical_thresh = hand_size * 0.22
    dist_tip_mcp_thresh = hand_size * 0.38
    angle_thresh = ANGLE_THRESH

    dedos = []
    fingers = [(8,6,5),(12,10,9),(16,14,13),(20,18,17)]
    for tip_id, pip_id, mcp_id in fingers:
        tip = lm[tip_id]
        pip = lm[pip_id]
        mcp = lm[mcp_id]

        cond_vertical = (pip.y - tip.y) > vertical_thresh and (mcp.y - tip.y) > (vertical_thresh*0.5)
        dist_tip_mcp = distancia(tip, mcp)
        cond_dist = dist_tip_mcp > dist_tip_mcp_thresh
        v1 = (tip.x - pip.x, tip.y - pip.y)
        v2 = (mcp.x - pip.x, mcp.y - pip.y)
        cond_angle = angulo_cos(v1,v2) > angle_thresh
        dedos.append(1 if cond_vertical or (cond_dist and cond_angle) else 0)

    # pulgar
    thumb_tip = lm[4]
    thumb_mcp = lm[2]
    v_thumb = (thumb_tip.x - thumb_mcp.x, thumb_tip.y - thumb_mcp.y)
    v_hand = (thumb_mcp.x - wrist.x, thumb_mcp.y - wrist.y)
    cos_ang = angulo_cos(v_thumb, v_hand)
    dist_ok = distancia(thumb_tip, thumb_mcp) > (hand_size * 0.15)
    dedos.insert(0, 1 if dist_ok and cos_ang > 0.5 else 0)

    return [1 if d>0 else 0 for d in dedos]

# === Función principal con interfaz y voz ===
def detectar_numero():
    global cerrar
    hands = mp_hands.Hands(max_num_hands=2, min_detection_confidence=0.7, min_tracking_confidence=0.5)
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    if not cap.isOpened():
        print("❌ No se pudo acceder a la camara")
        return

    # Variables de lógica estable
    ultimo_numero_hablado = None
    last_seen_number = None
    stable_count = 0
    absent_frames = 0

    # Callback del mouse para cerrar
    def click_event(event, x, y, flags, param):
        global cerrar
        if event == cv2.EVENT_LBUTTONDOWN:
            if 540 <= x <= 630 and 10 <= y <= 40:
                cerrar = True
    cv2.namedWindow("Traductor LSC - Numeros")
    cv2.setMouseCallback("Traductor LSC - Numeros", click_event)

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        frame = cv2.flip(frame,1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = hands.process(rgb)

        numero_total = 0
        texto = "Muestra una sena de numero"

        if result.multi_hand_landmarks:
            absent_frames = 0
            for hand_landmarks, handedness in zip(result.multi_hand_landmarks, result.multi_handedness):
                mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
                label = handedness.classification[0].label
                dedos = dedos_levantados(hand_landmarks, label)
                conteo_mano = sum(dedos)
                numero_total += conteo_mano

                # Mostrar número encima de cada mano
                x = int(hand_landmarks.landmark[0].x * frame.shape[1])
                y = int(hand_landmarks.landmark[0].y * frame.shape[0])
                cv2.putText(frame, str(conteo_mano), (x, y-20),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)

            numero_total = min(numero_total, 10)

            # Debounce por estabilidad
            if numero_total == last_seen_number:
                stable_count += 1
            else:
                stable_count = 1
                last_seen_number = numero_total

            if stable_count >= STABLE_REQUIRED and numero_total > 0:
                texto = f"Numero detectado: {numero_total}"

                # Voz: tomar directamente el número que se muestra en pantalla
                if numero_total != ultimo_numero_hablado:
                    ultimo_numero_hablado = numero_total
                    hablar_async(str(numero_total))
            else:
                texto = "Detectando..."
        else:
            absent_frames += 1
            if absent_frames >= ABSENT_REQUIRED:
                ultimo_numero_hablado = None
                last_seen_number = None
                stable_count = 0
            texto = "Muestra una sena de numero"

        # --- Interfaz visual ---
        cv2.rectangle(frame, (0,0), (640,50), (50,50,50), -1)
        cv2.putText(frame, "Traductor LSC - Numeros", (10,35),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)
        cv2.rectangle(frame, (540,10), (630,40), (0,0,255), -1)
        cv2.putText(frame, "CERRAR", (545,35), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 1)
        cv2.putText(frame, "Presiona ESC o CERRAR para salir", (10,470),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,255), 1)
        cv2.putText(frame, texto, (50,420), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0),3)

        cv2.imshow("Traductor LSC - Numeros", frame)

        # Salida
        if cerrar or cv2.waitKey(1) & 0xFF == 27:
            break
        if cv2.getWindowProperty("Traductor LSC - Numeros", cv2.WND_PROP_VISIBLE) < 1:
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    detectar_numero()
