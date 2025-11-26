import cv2
import mediapipe as mp
import math
import time
from collections import deque

mp_hands = mp.solutions.hands
mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles

# Historial de posiciones para detectar movimientos (REDUCIDO para mayor velocidad)
historial_mano_derecha = deque(maxlen=15)  # Reducido de 30 a 15 para detección más rápida
historial_mano_izquierda = deque(maxlen=15)
historial_dos_manos = deque(maxlen=15)  # Para gestos con ambas manos

def dedo_extendido(hand, tip, pip):
    """Verifica si un dedo está extendido comparando la punta con el nudillo"""
    return hand.landmark[tip].y < hand.landmark[pip].y

def distancia(a, b):
    """Calcula la distancia euclidiana entre dos puntos"""
    return math.hypot(a.x - b.x, a.y - b.y)

def detectar_movimiento_horizontal(historial, umbral=0.012):
    """Detecta si hay movimiento horizontal (izquierda-derecha) - MÁS RÁPIDO"""
    if len(historial) < 5:  # Reducido de 15 a 5 para detección más rápida
        return False, 0
    
    # Calcular cambios en X
    cambios_x = []
    for i in range(1, len(historial)):
        cambio = historial[i][0] - historial[i-1][0]
        cambios_x.append(cambio)
    
    # Detectar oscilaciones (cambios de dirección)
    oscilaciones = 0
    for i in range(1, len(cambios_x)):
        if cambios_x[i] * cambios_x[i-1] < 0:  # Cambio de signo
            oscilaciones += 1
    
    # Calcular rango de movimiento
    x_coords = [pos[0] for pos in historial]
    rango_x = max(x_coords) - min(x_coords)
    
    return (oscilaciones >= 1 and rango_x > umbral), rango_x  # Reducido de 2 a 1 oscilación

def detectar_movimiento_vertical(historial, umbral=0.012):
    """Detecta si hay movimiento vertical (arriba-abajo) - MÁS RÁPIDO"""
    if len(historial) < 5:  # Reducido de 15 a 5
        return False, 0
    
    # Calcular cambios en Y
    cambios_y = []
    for i in range(1, len(historial)):
        cambio = historial[i][1] - historial[i-1][1]
        cambios_y.append(cambio)
    
    # Detectar oscilaciones
    oscilaciones = 0
    for i in range(1, len(cambios_y)):
        if cambios_y[i] * cambios_y[i-1] < 0:
            oscilaciones += 1
    
    # Calcular rango de movimiento
    y_coords = [pos[1] for pos in historial]
    rango_y = max(y_coords) - min(y_coords)
    
    return (oscilaciones >= 1 and rango_y > umbral), rango_y  # Reducido de 2 a 1 oscilación

def mano_abierta(hand):
    """Verifica si la mano está abierta (todos los dedos extendidos)"""
    indice = dedo_extendido(hand, 8, 6)
    medio = dedo_extendido(hand, 12, 10)
    anular = dedo_extendido(hand, 16, 14)
    meñique = dedo_extendido(hand, 20, 18)
    return indice and medio and anular and meñique

def obtener_posicion_relativa_cuerpo(hand, pose_landmarks):
    """
    Determina la posición de la mano relativa al cuerpo
    MEJORADO: Incluye distancia al cuerpo (Z-depth simulado) y zonas más precisas
    """
    if pose_landmarks is None:
        return None
    
    muneca_mano = hand.landmark[0]
    
    # Referencias del cuerpo
    nariz = pose_landmarks.landmark[0]
    hombro_izq = pose_landmarks.landmark[11]
    hombro_der = pose_landmarks.landmark[12]
    cadera_izq = pose_landmarks.landmark[23]
    cadera_der = pose_landmarks.landmark[24]
    oreja_izq = pose_landmarks.landmark[7]
    oreja_der = pose_landmarks.landmark[8]
    
    # Calcular centro del pecho y altura
    centro_hombros_y = (hombro_izq.y + hombro_der.y) / 2
    centro_hombros_x = (hombro_izq.x + hombro_der.x) / 2
    centro_cadera_y = (cadera_izq.y + cadera_der.y) / 2
    altura_torso = abs(centro_cadera_y - centro_hombros_y)
    
    # Calcular distancia a la nariz (proxy para profundidad Z)
    dist_nariz = distancia(muneca_mano, nariz)
    
    # Calcular distancia al centro del cuerpo (hombros)
    dist_centro_cuerpo = abs(muneca_mano.x - centro_hombros_x)
    
    # Zona de la cabeza más precisa (entre nariz y hombros)
    zona_cabeza_superior = muneca_mano.y < nariz.y + 0.05  # Muy cerca de la cara
    zona_cabeza_lateral = (muneca_mano.y < centro_hombros_y - altura_torso * 0.2) and not zona_cabeza_superior
    
    # Determinar si la mano está CERCA del cuerpo o LEJOS
    # Para webcam de baja calidad, usamos la distancia en X como referencia
    mano_cerca_cuerpo = dist_centro_cuerpo < 0.15  # Cerca del centro del cuerpo
    mano_lejos_cuerpo = dist_centro_cuerpo > 0.2   # Alejada del cuerpo (extendida)
    
    # Determinar posición relativa
    resultado = {
        'cerca_cara': dist_nariz < 0.12,  # Muy cerca de la cara
        'zona_cabeza_superior': zona_cabeza_superior,  # Arriba de la nariz
        'zona_cabeza_lateral': zona_cabeza_lateral,    # Al lado de la cabeza (orejas)
        'altura_cabeza': muneca_mano.y < centro_hombros_y - altura_torso * 0.3,
        'altura_pecho': centro_hombros_y <= muneca_mano.y <= centro_hombros_y + altura_torso * 0.5,
        'altura_cintura': muneca_mano.y > centro_hombros_y + altura_torso * 0.5,
        'lado_derecho': muneca_mano.x > centro_hombros_x,
        'distancia_nariz': dist_nariz,
        'distancia_centro': dist_centro_cuerpo,
        'mano_cerca_cuerpo': mano_cerca_cuerpo,  # Mano pegada al cuerpo
        'mano_lejos_cuerpo': mano_lejos_cuerpo   # Mano extendida hacia la cámara
    }
    
    return resultado

def detectar_gesto_dos_manos(hands_list, pose_landmarks, historial_dos):
    """
    Detecta gestos que requieren ambas manos
    """
    if len(hands_list) < 2:
        return None, 0
    
    mano1 = hands_list[0]
    mano2 = hands_list[1]
    
    # Obtener posiciones de las muñecas
    muneca1 = mano1.landmark[0]
    muneca2 = mano2.landmark[0]
    
    # Guardar posiciones
    historial_dos.append((muneca1.x, muneca1.y, muneca2.x, muneca2.y))
    
    if len(historial_dos) < 5:
        return None, 0
    
    # Calcular distancia entre manos
    dist_manos = distancia(muneca1, muneca2)
    
    # GRACIAS - Manos juntas frente al pecho (como rezar) y bajar (MEJORADO)
    manos_juntas = dist_manos < 0.18  # Aumentado de 0.15 a 0.18
    ambas_abiertas = mano_abierta(mano1) and mano_abierta(mano2)
    
    if manos_juntas and ambas_abiertas and len(historial_dos) >= 6:  # Reducido de 8 a 6
        inicio_y = (historial_dos[-6][1] + historial_dos[-6][3]) / 2
        fin_y = (historial_dos[-1][1] + historial_dos[-1][3]) / 2
        if fin_y > inicio_y + 0.04:  # Reducido de 0.05 a 0.04 (más sensible)
            return "GRACIAS 🙏", fin_y - inicio_y
    
    # MUCHO GUSTO - Manos como apretón (puños cerca) moviéndose arriba/abajo (MEJORADO)
    puño1 = not mano_abierta(mano1)
    puño2 = not mano_abierta(mano2)
    
    if puño1 and puño2 and dist_manos < 0.25 and len(historial_dos) >= 6:  # Distancia aumentada, frames reducidos
        mov_vert_h, rango_y = detectar_movimiento_vertical(
            [(p[1], p[3]) for p in historial_dos], umbral=0.03  # Reducido de 0.04 a 0.03
        )
        if mov_vert_h and rango_y > 0.05:  # Reducido de 0.06 a 0.05
            return "MUCHO GUSTO 🤝", rango_y
    
    # POR FAVOR - Manos abiertas, una sobre otra, círculos pequeños (MEJORADO)
    if ambas_abiertas and dist_manos < 0.30:  # Aumentado de 0.25 a 0.30
        mov_h, rango_x = detectar_movimiento_horizontal(
            [(p[0], p[1]) for p in historial_dos], umbral=0.025  # Reducido de 0.03
        )
        mov_v, rango_y = detectar_movimiento_vertical(
            [(p[0], p[1]) for p in historial_dos], umbral=0.025  # Reducido de 0.03
        )
        if mov_h and mov_v and 0.025 < rango_x < 0.12 and 0.025 < rango_y < 0.12:  # Rangos ajustados
            return "POR FAVOR 🙏", max(rango_x, rango_y)
    
    return None, 0

def detectar_movimiento_lsc(hand, historial, pose_landmarks=None, es_mano_derecha=True):
    """
    Detecta movimientos de saludos y despedidas en LSC (Lengua de Señas Colombiana)
    MEJORADO: Con detección de pose corporal y diferenciación entre manos
    """
    # Obtener posición de la muñeca
    muneca = hand.landmark[0]
    indice_punta = hand.landmark[8]
    medio_punta = hand.landmark[12]
    
    # Guardar posición actual
    historial.append((muneca.x, muneca.y, indice_punta.x, indice_punta.y))
    
    # Obtener contexto corporal
    pos_cuerpo = obtener_posicion_relativa_cuerpo(hand, pose_landmarks)
    
    # Estado de dedos
    indice = dedo_extendido(hand, 8, 6)
    medio = dedo_extendido(hand, 12, 10)
    anular = dedo_extendido(hand, 16, 14)
    meñique = dedo_extendido(hand, 20, 18)
    pulgar_ext = hand.landmark[4].x > hand.landmark[3].x
    
    # Necesitamos menos historial para detección más rápida
    if len(historial) < 3:
        return None, 0
    
    # Detectar movimientos con umbrales MÁS SENSIBLES
    mov_horizontal, rango_x = detectar_movimiento_horizontal(
        [(p[0], p[1]) for p in historial], umbral=0.03
    )
    mov_vertical, rango_y = detectar_movimiento_vertical(
        [(p[0], p[1]) for p in historial], umbral=0.03
    )
    
    # Calcular velocidad de movimiento (para detección más rápida)
    if len(historial) >= 2:
        vel_x = abs(historial[-1][0] - historial[-2][0])
        vel_y = abs(historial[-1][1] - historial[-2][1])
    else:
        vel_x = vel_y = 0
    
    # GESTOS DE UNA SOLA MANO (OPTIMIZADOS - más rápidos y distintos)
    
    # PRIORIDAD 1: HOLA - Mano abierta moviéndose de lado a lado (3-4 oscilaciones)
    # PUNTO CLAVE: Oscilaciones moderadas, altura hombro/pecho
    if mano_abierta(hand) and mov_horizontal:
        if len(historial) >= 8:
            # Contar oscilaciones en ventana pequeña para mayor velocidad
            cambios = 0
            for i in range(len(historial) - 6, len(historial) - 1):
                if i > 0:
                    dir_ant = historial[i][0] - historial[i-1][0]
                    dir_act = historial[i+1][0] - historial[i][0]
                    if dir_ant * dir_act < 0:
                        cambios += 1
            
            # HOLA: 2-4 oscilaciones, movimiento moderado
            if 2 <= cambios <= 4 and 0.05 < rango_x < 0.15:
                if pos_cuerpo and pos_cuerpo['altura_pecho']:
                    return "HOLA 👋", rango_x
                elif pos_cuerpo is None and 0.3 < muneca.y < 0.6:
                    return "HOLA 👋", rango_x
    
    # PRIORIDAD 2: ADIOS - Mano abierta agitando RÁPIDO (MEJORADO)
    # PUNTO CLAVE: 3+ oscilaciones O velocidad muy alta, rango mayor que HOLA
    if mano_abierta(hand) and len(historial) >= 6 and mov_horizontal:
        cambios_direccion = 0
        for i in range(len(historial) - 5, len(historial) - 1):
            if i > 0:
                dir_anterior = historial[i][0] - historial[i-1][0]
                dir_actual = historial[i+1][0] - historial[i][0]
                if dir_anterior * dir_actual < 0:
                    cambios_direccion += 1
        
        # ADIOS: 3+ oscilaciones (más fácil) O velocidad alta O rango grande
        # Diferenciado de HOLA por: más oscilaciones (>4), más velocidad, o más rango (>0.15)
        if (cambios_direccion >= 3 and rango_x > 0.07) or (vel_x > 0.012) or (cambios_direccion >= 5):
            # Evitar confusión con HOLA: debe tener más movimiento
            if cambios_direccion > 4 or rango_x > 0.15 or vel_x > 0.012:
                return "ADIOS 👋", rango_x
    
    # PRIORIDAD 3: BUENOS DIAS - Mano ABIERTA MUY ARRIBA (sobre la cabeza) con movimiento
    # PUNTO CLAVE: Mano abierta, altura cabeza SUPERIOR, mano LEJOS del cuerpo (extendida hacia arriba)
    if mano_abierta(hand):
        if pos_cuerpo:
            # Debe estar en zona cabeza SUPERIOR o muy arriba, y LEJOS del cuerpo
            if (pos_cuerpo['zona_cabeza_superior'] or pos_cuerpo['altura_cabeza']):
                # Verificar que la mano está extendida (no pegada al lado de la cabeza)
                if pos_cuerpo['mano_lejos_cuerpo'] or pos_cuerpo['distancia_centro'] > 0.15:
                    if (mov_horizontal or mov_vertical) and (rango_x > 0.04 or rango_y > 0.04):
                        return "BUENOS DIAS ☀️", max(rango_x, rango_y)
        elif pos_cuerpo is None and muneca.y < 0.25:
            # Sin detección de pose, usar solo altura
            if (mov_horizontal or mov_vertical) and (rango_x > 0.05 or rango_y > 0.05):
                return "BUENOS DIAS ☀️", max(rango_x, rango_y)
    
    # PRIORIDAD 4: BUENAS TARDES - Mano abierta en PECHO con círculos pequeños
    # PUNTO CLAVE: Movimiento circular (horizontal Y vertical), altura pecho, rangos específicos
    if mano_abierta(hand) and mov_horizontal and mov_vertical:
        if pos_cuerpo and pos_cuerpo['altura_pecho']:
            if 0.035 < rango_x < 0.12 and 0.035 < rango_y < 0.12:
                # Verificar que es circular (ambos movimientos similares)
                ratio = min(rango_x, rango_y) / max(rango_x, rango_y) if max(rango_x, rango_y) > 0 else 0
                if ratio > 0.5:  # Movimiento circular (no linear)
                    return "BUENAS TARDES 🌤️", max(rango_x, rango_y)
        elif pos_cuerpo is None and 0.35 < muneca.y < 0.65:
            if 0.035 < rango_x < 0.12 and 0.035 < rango_y < 0.12:
                ratio = min(rango_x, rango_y) / max(rango_x, rango_y) if max(rango_x, rango_y) > 0 else 0
                if ratio > 0.5:
                    return "BUENAS TARDES 🌤️", max(rango_x, rango_y)
    
    # PRIORIDAD 5: BUENAS NOCHES - Puño cerrado AL LADO de la cabeza (como almohada), estático
    # PUNTO CLAVE: Puño cerrado, zona LATERAL cabeza, CERCA del cuerpo, COMPLETAMENTE estático
    puño_cerrado = not indice and not medio and not anular and not meñique
    if puño_cerrado:
        if pos_cuerpo:
            # Debe estar en zona lateral de la cabeza Y CERCA del cuerpo (no extendida)
            if pos_cuerpo['zona_cabeza_lateral'] or (pos_cuerpo['altura_cabeza'] and pos_cuerpo['cerca_cara']):
                # Verificar que la mano está PEGADA al cuerpo (no extendida)
                if pos_cuerpo['mano_cerca_cuerpo'] or pos_cuerpo['distancia_nariz'] < 0.15:
                    # Debe estar COMPLETAMENTE quieto
                    if len(historial) >= 4:
                        mov_total = sum([abs(historial[i][0] - historial[i-1][0]) + 
                                        abs(historial[i][1] - historial[i-1][1]) 
                                        for i in range(1, len(historial))])
                        if mov_total < 0.08:  # Casi sin movimiento
                            return "BUENAS NOCHES 🌙", 0
        elif pos_cuerpo is None and muneca.y < 0.35:
            # Sin detección de pose, usar solo altura y movimiento
            if len(historial) >= 4:
                mov_total = sum([abs(historial[i][0] - historial[i-1][0]) + 
                                abs(historial[i][1] - historial[i-1][1]) 
                                for i in range(1, len(historial))])
                if mov_total < 0.08:
                    return "BUENAS NOCHES 🌙", 0
    
    # PRIORIDAD 6: HASTA LUEGO - Mano abierta moviéndose MUCHO en UNA dirección (MEJORADO)
    # PUNTO CLAVE: Movimiento unidireccional largo, sin retrocesos
    if mano_abierta(hand) and len(historial) >= 7:  # Reducido de 8 a 7
        inicio_x = historial[-7][0]
        fin_x = historial[-1][0]
        movimiento_lateral = fin_x - inicio_x
        
        # Movimiento continuo largo en una dirección (umbral reducido)
        if abs(movimiento_lateral) > 0.09:  # Reducido de 0.12 a 0.09
            # Verificar que NO retrocede
            retrocesos = 0
            for i in range(len(historial) - 6, len(historial) - 1):
                cambio = historial[i+1][0] - historial[i][0]
                if movimiento_lateral > 0 and cambio < -0.02:  # Más permisivo
                    retrocesos += 1
                elif movimiento_lateral < 0 and cambio > 0.02:
                    retrocesos += 1
            
            # Máximo 2 retrocesos pequeños permitidos (más permisivo)
            if retrocesos <= 2:
                return "HASTA LUEGO 👋", abs(movimiento_lateral)
    
    # PRIORIDAD 7: BIEN/OK - SOLO pulgar arriba (estático, diferente altura que BUENAS NOCHES)
    # PUNTO CLAVE: Pulgar arriba, estático, puede estar en cualquier altura
    pulgar_arriba = pulgar_ext and not indice and not medio and not anular and not meñique
    if pulgar_arriba and hand.landmark[4].y < hand.landmark[0].y - 0.04:
        # Sin movimiento (estático)
        if len(historial) >= 4:
            mov_total = sum([abs(historial[i][0] - historial[i-1][0]) + 
                            abs(historial[i][1] - historial[i-1][1]) 
                            for i in range(1, len(historial))])
            if mov_total < 0.06:  # Muy quieto
                return "BIEN/OK 👍", 0
    
    return None, 0

# Configuración de la cámara
# Intentar diferentes índices de cámara
cap = None
for i in range(3):
    temp_cap = cv2.VideoCapture(i)
    if temp_cap.isOpened():
        cap = temp_cap
        print(f"Cámara encontrada en índice {i}")
        break
    temp_cap.release()

if cap is None:
    print("Error: No se encontró ninguna cámara disponible")
    exit(1)

cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

# Variables para estabilizar la detección y visualización
ultimo_gesto = ""
contador_gesto = 0
FRAMES_CONFIRMACION = 3  # Reducido de 10 a 3 para detección MÁS RÁPIDA
tiempo_ultima_deteccion = 0  # Para mantener el gesto visible
TIEMPO_VISUALIZACION = 2.0  # Segundos que se muestra el gesto detectado

print("=" * 80)
print(" 🤟 DETECTOR MEJORADO - Lengua de Señas Colombiana (LSC) - 2 MANOS 🤟")
print("=" * 80)
print("\n🤲 GESTOS CON DOS MANOS (más precisos):\n")
print("  1. GRACIAS 🙏")
print("     → Junta ambas MANOS ABIERTAS frente al pecho (como rezar)")
print("     → Baja las manos juntas hacia adelante")
print("     ⚠️  MEJORADO: Más sensible, detecta movimientos más pequeños")
print()
print("  2. MUCHO GUSTO 🤝")
print("     → Ambas manos en PUÑO cerca una de otra (como apretón)")
print("     → Mueve ambas manos ARRIBA y ABAJO juntas")
print("     ⚠️  MEJORADO: Detecta con manos más separadas")
print()
print("  3. POR FAVOR 🙏")
print("     → Ambas manos ABIERTAS, una sobre otra en el pecho")
print("     → Haz pequeños CÍRCULOS con la mano de arriba")
print("     ⚠️  MEJORADO: Más sensible a movimientos circulares")
print()
print("=" * 80)
print("\n� GESTOS CON UNA MANO (muy diferentes entre sí):\n")
print("  4. HOLA �")
print("     → Mano ABIERTA a la altura del hombro")
print("     → Muévela de lado a lado SUAVEMENTE")
print()
print("  5. ADIOS 👋 [AGITAR MUY RÁPIDO]")
print("     → Mano ABIERTA")
print("     → AGITA MUY RÁPIDO de lado a lado (4+ cambios RÁPIDOS)")
print("     ⚠️  Debe ser RÁPIDO para diferenciarlo de HOLA")
print()
print("  6. BUENOS DIAS ☀️")
print("     → Mano ABIERTA MUY ARRIBA (sobre la cabeza)")
print("     → Brazo EXTENDIDO hacia arriba, muévela en cualquier dirección")
print("     ⚠️  IMPORTANTE: Brazo ESTIRADO hacia arriba (no pegado a la cabeza)")
print()
print("  7. BUENAS TARDES 🌤️")
print("     → Mano ABIERTA a la altura del PECHO")
print("     → Movimiento CIRCULAR (horizontal Y vertical al mismo tiempo)")
print()
print("  8. BUENAS NOCHES 🌙")
print("     → PUÑO CERRADO PEGADO al lado de tu cabeza (como almohada)")
print("     → Mantén la posición SIN MOVERTE")
print("     ⚠️  IMPORTANTE: Mano PEGADA a la cabeza (no extendida)")
print()
print("  9. HASTA LUEGO 👋")
print("     → Mano ABIERTA")
print("     → Muévela hacia UN SOLO LADO en línea recta (sin regresar)")
print()
print("  10. BIEN/OK �")
print("      → Solo PULGAR ARRIBA, otros dedos cerrados")
print("      → Mantén la posición SIN MOVERTE")
print()
print("=" * 80)
print("💡 CONSEJOS IMPORTANTES:")
print("   🟢 Verde = Mano derecha detectada")
print("   🔵 Cyan = Mano izquierda detectada")
print("   • Mantén TODO tu cuerpo en la cámara")
print("   • Haz movimientos DISTINTOS para cada gesto")
print("   • GRACIAS, MUCHO GUSTO y POR FAVOR usan DOS MANOS")
print("⌨️  Presiona ESC para salir")
print("=" * 80)
print()

with mp_hands.Hands(
    max_num_hands=2,  # Detectar hasta 2 manos
    min_detection_confidence=0.6,  # Reducido para webcam de baja calidad (0.7 -> 0.6)
    min_tracking_confidence=0.5,   # Reducido para mejor seguimiento (0.7 -> 0.5)
    model_complexity=0) as hands, \
     mp_pose.Pose(
    model_complexity=0,             # Modelo ligero para 30fps
    min_detection_confidence=0.5,
    min_tracking_confidence=0.4) as pose:  # Reducido para webcam baja calidad

    # Esperar un poco para que la cámara se inicialice
    time.sleep(1)
    
    intentos = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            intentos += 1
            if intentos > 5:
                print("No se puede acceder a la cámara después de varios intentos")
                break
            time.sleep(0.5)
            continue
        
        intentos = 0  # Resetear contador si lee correctamente

        # Voltear frame horizontalmente para efecto espejo
        frame = cv2.flip(frame, 1)
        
        # Optimización para webcam de baja calidad:
        # Reducir tamaño para procesamiento más rápido (opcional pero recomendado)
        # frame_small = cv2.resize(frame, (640, 360))  # Descomentar si hay lag
        
        # Convertir a RGB para MediaPipe
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Marcar el frame como no escribible para mejorar rendimiento
        rgb.flags.writeable = False
        
        # Procesar manos y pose
        res_hands = hands.process(rgb)
        res_pose = pose.process(rgb)
        
        # Marcar como escribible de nuevo
        rgb.flags.writeable = True

        gesto_actual = ""
        pose_landmarks = res_pose.pose_landmarks if res_pose else None
        
        # Verificar si estamos en periodo de bloqueo (mostrando un gesto)
        tiempo_actual_pre = time.time()
        en_periodo_bloqueo = (tiempo_actual_pre - tiempo_ultima_deteccion) < TIEMPO_VISUALIZACION and ultimo_gesto != ""

        # Dibujar pose del cuerpo (silueta ligera)
        if res_pose.pose_landmarks:
            mp_drawing.draw_landmarks(
                frame,
                res_pose.pose_landmarks,
                mp_pose.POSE_CONNECTIONS,
                landmark_drawing_spec=mp_drawing.DrawingSpec(color=(245, 117, 66), thickness=1, circle_radius=1),
                connection_drawing_spec=mp_drawing.DrawingSpec(color=(245, 66, 230), thickness=1)
            )

        # SOLO detectar nuevos gestos si NO estamos en periodo de bloqueo
        if res_hands.multi_hand_landmarks and not en_periodo_bloqueo:
            num_manos = len(res_hands.multi_hand_landmarks)
            
            # PRIORIDAD 1: Detectar gestos con DOS MANOS
            if num_manos == 2:
                gesto_dos_manos, _ = detectar_gesto_dos_manos(
                    res_hands.multi_hand_landmarks, 
                    pose_landmarks, 
                    historial_dos_manos
                )
                if gesto_dos_manos:
                    gesto_actual = gesto_dos_manos
            
            # Si no hay gesto de dos manos, detectar con una mano
            if not gesto_actual:
                for idx, hand in enumerate(res_hands.multi_hand_landmarks):
                    # Determinar si es mano derecha o izquierda
                    hand_label = res_hands.multi_handedness[idx].classification[0].label
                    es_derecha = hand_label == "Right"
                    
                    # Usar historial correspondiente
                    historial = historial_mano_derecha if es_derecha else historial_mano_izquierda
                    
                    movimiento, _ = detectar_movimiento_lsc(hand, historial, pose_landmarks, es_derecha)
                    if movimiento:
                        gesto_actual = movimiento
                        break  # Tomar el primer gesto detectado
                
            # Dibujar landmarks de las manos
            for idx, hand in enumerate(res_hands.multi_hand_landmarks):
                hand_label = res_hands.multi_handedness[idx].classification[0].label
                color = (0, 255, 0) if hand_label == "Right" else (0, 255, 255)  # Verde para derecha, cyan para izquierda
                
                mp_drawing.draw_landmarks(
                    frame, 
                    hand, 
                    mp_hands.HAND_CONNECTIONS,
                    mp_drawing.DrawingSpec(color=color, thickness=2, circle_radius=3),
                    mp_drawing.DrawingSpec(color=(255, 0, 0), thickness=2)
                )
        elif not en_periodo_bloqueo:
            # Limpiar historial si no hay mano detectada Y no estamos bloqueados
            historial_mano_derecha.clear()
            historial_mano_izquierda.clear()
            historial_dos_manos.clear()
        
        # Si estamos en periodo de bloqueo, limpiar historiales para la próxima detección
        if en_periodo_bloqueo:
            historial_mano_derecha.clear()
            historial_mano_izquierda.clear()
            historial_dos_manos.clear()
        
        # Variables para control de visualización
        tiempo_actual = time.time()
        gesto_mostrar = ""
        bloqueado = False  # Indica si estamos en periodo de bloqueo
        
        # Verificar si estamos en periodo de visualización (BLOQUEO)
        if (tiempo_actual - tiempo_ultima_deteccion) < TIEMPO_VISUALIZACION and ultimo_gesto != "":
            # BLOQUEADO: Mostrar el gesto sin aceptar nuevas detecciones
            gesto_mostrar = ultimo_gesto
            bloqueado = True
        else:
            # DESBLOQUEADO: Podemos detectar nuevos gestos
            if gesto_actual == ultimo_gesto and gesto_actual != "":
                contador_gesto += 1
            else:
                contador_gesto = 0
                ultimo_gesto = gesto_actual
            
            # Confirmar nuevo gesto si alcanza los frames necesarios
            if contador_gesto >= FRAMES_CONFIRMACION and gesto_actual != "":
                gesto_mostrar = ultimo_gesto
                tiempo_ultima_deteccion = tiempo_actual  # Iniciar nuevo periodo de visualización
                contador_gesto = 0  # Resetear contador
        
        # Dibujar información en pantalla
        # Fondo semi-transparente para el texto
        overlay = frame.copy()
        cv2.rectangle(overlay, (10, 10), (800, 150), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
        
        if gesto_mostrar:
            # Mostrar movimiento detectado en GRANDE y VERDE
            cv2.putText(frame, f"{gesto_mostrar}", (30, 75), 
                       cv2.FONT_HERSHEY_SIMPLEX, 2.0, (0, 255, 0), 4)
            
            # Calcular tiempo restante de visualización
            tiempo_restante = TIEMPO_VISUALIZACION - (tiempo_actual - tiempo_ultima_deteccion)
            if tiempo_restante > 0:
                cv2.putText(frame, f"({tiempo_restante:.1f}s)", (650, 75), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                
                # Mostrar indicador de BLOQUEADO
                if bloqueado:
                    cv2.putText(frame, "BLOQUEADO - Esperando...", (30, 130), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2)
        else:
            cv2.putText(frame, "Haz un movimiento...", (30, 60), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 0), 2)
        
        # Mostrar información de debug (posición de la mano)
        if res_hands.multi_hand_landmarks and pose_landmarks:
            hand = res_hands.multi_hand_landmarks[0]
            pos_info = obtener_posicion_relativa_cuerpo(hand, pose_landmarks)
            if pos_info:
                debug_text = ""
                if pos_info['zona_cabeza_superior']:
                    debug_text = "Zona: ARRIBA CABEZA"
                elif pos_info['zona_cabeza_lateral']:
                    debug_text = "Zona: LATERAL CABEZA"
                elif pos_info['altura_pecho']:
                    debug_text = "Zona: PECHO"
                
                if pos_info['mano_cerca_cuerpo']:
                    debug_text += " | CERCA"
                elif pos_info['mano_lejos_cuerpo']:
                    debug_text += " | EXTENDIDA"
                else:
                    debug_text += " | MEDIA"
                
                estado_mano = "ABIERTA" if mano_abierta(hand) else "CERRADA"
                debug_text += f" | {estado_mano}"
                
                cv2.putText(frame, debug_text, (30, 120), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (100, 200, 255), 2)
        
        # Mostrar indicadores de detección
        # Indicador de mano
        if res_hands.multi_hand_landmarks:
            cv2.circle(frame, (frame.shape[1] - 30, 30), 15, (0, 255, 0), -1)
            cv2.putText(frame, "Mano", (frame.shape[1] - 180, 40), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        else:
            cv2.circle(frame, (frame.shape[1] - 30, 30), 15, (0, 0, 255), -1)
            cv2.putText(frame, "Sin mano", (frame.shape[1] - 180, 40), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
        # Indicador de cuerpo
        if res_pose.pose_landmarks:
            cv2.circle(frame, (frame.shape[1] - 30, 70), 15, (0, 255, 0), -1)
            cv2.putText(frame, "Cuerpo", (frame.shape[1] - 180, 80), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        else:
            cv2.circle(frame, (frame.shape[1] - 30, 70), 15, (255, 165, 0), -1)
            cv2.putText(frame, "Sin cuerpo", (frame.shape[1] - 180, 80), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 165, 0), 2)

        # Mostrar instrucciones
        cv2.putText(frame, "Presiona ESC para salir", (30, frame.shape[0] - 20), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

        cv2.imshow("Detector LSC - Saludos y Despedidas", frame)
        
        # Salir con ESC
        if cv2.waitKey(1) & 0xFF == 27:
            break

cap.release()
cv2.destroyAllWindows()
print("\nPrograma finalizado")
