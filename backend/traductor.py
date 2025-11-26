import cv2
import mediapipe as mp

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils


# ----------- UTILIDADES -------------

def dedo_extendido(hand, tip, pip):
    """Retorna True si el dedo está extendido (punta arriba del PIP)."""
    return hand.landmark[tip].y < hand.landmark[pip].y

def distancia(a, b):
    return abs(a.x - b.x) + abs(a.y - b.y)


# ----------- DETECTOR DE LETRAS -------------

def detectar_letra(hand):

    # Estado de dedos
    pulgar = hand.landmark[4].x > hand.landmark[3].x
    indice  = dedo_extendido(hand, 8, 6)
    medio   = dedo_extendido(hand, 12, 10)
    anular  = dedo_extendido(hand, 16, 14)
    menique = dedo_extendido(hand, 20, 18)

    fingers = [pulgar, indice, medio, anular, menique]

    # ========================
    #         A
    # ========================
    if fingers == [False, False, False, False, False]:
        return "A"

    # ========================
    #         B
    # ========================
    if fingers == [False, True, True, True, True]:
        return "B"

    # ========================
    #         C  (curva)
    # ========================
    if pulgar and not indice and not medio and not anular and not menique:
        return "C"

    # ========================
    #         D
    # ========================
    if fingers == [False, True, False, False, False]:
        return "D"

    # ========================
    #         F
    # ========================
    if indice and pulgar and not medio and not anular and not menique:
        return "F"

    # ========================
    #         G (índice semi-flexionado)
    # ========================
    if indice and not medio and not anular and not menique and not pulgar:
        return "G"

    # ========================
    #         H (índice + medio)
    # ========================
    if not pulgar and indice and medio and not anular and not menique:
        return "H"

    # ========================
    #         I (solo meñique)
    # ========================
    if menique and not indice and not medio and not anular and not pulgar:
        return "I"

    # ========================
    #         K (índice + medio + pulgar)
    # ========================
    if pulgar and indice and medio and not anular and not menique:
        return "K"

    # ========================
    #         L
    # ========================
    if indice and not medio and not anular and not menique and pulgar:
        return "L"

    # ========================
    #         M
    # ========================
    if not indice and not medio and not anular and not menique and not pulgar:
        return "M"

    # ========================
    #         N
    # ========================
    if not indice and not medio and not anular and not menique and pulgar:
        return "N"

    # ========================
    #         O (circular)
    # ========================
    if distancia(hand.landmark[4], hand.landmark[8]) < 0.05:
        return "O"

    # ========================
    #         Q
    # ========================
    if not indice and not medio and not anular and not menique and pulgar:
        return "Q"

    # ========================
    #         R (índice cruza medio → aproximación: ambos extendidos)
    # ========================
    if indice and medio and not anular and not menique and not pulgar:
        return "R"

    # ========================
    #         T (solo medio + anular + meñique)
    # ========================
    if not indice and medio and anular and menique and not pulgar:
        return "T"

    # ========================
    #         U (índice + meñique)
    # ========================
    if indice and menique and not medio and not anular and not pulgar:
        return "U"

    # ========================
    #         V (índice + medio)
    # ========================
    if indice and medio and not anular and not menique and not pulgar:
        return "V"

    # ========================
    #         W (índice + medio + anular)
    # ========================
    if indice and medio and anular and not menique and not pulgar:
        return "W"

    return ""


# ----------- PROGRAMA PRINCIPAL -------------

cap = cv2.VideoCapture(0)

with mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.6
) as hands:

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        resultado = hands.process(rgb)

        letra = ""

        if resultado.multi_hand_landmarks:
            for hand_landmarks in resultado.multi_hand_landmarks:

                letra = detectar_letra(hand_landmarks)

                mp_drawing.draw_landmarks(
                    frame, hand_landmarks, mp_hands.HAND_CONNECTIONS
                )

        cv2.putText(frame, f"Letra: {letra}", (30, 70),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.6, (0, 255, 0), 3)

        cv2.imshow("Traductor LSC - Abecedario", frame)

        if cv2.waitKey(1) & 0xFF == 27:
            break

cap.release()
cv2.destroyAllWindows()