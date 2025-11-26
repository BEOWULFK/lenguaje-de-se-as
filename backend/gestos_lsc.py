def gesto_A(hand):
    """
    Gesto A = puño completamente cerrado.
    Todos los dedos deben tener la punta por debajo del PIP.
    El pulgar también debe estar doblado.
    """
    lm = hand.landmark

    # (TIP -> PIP)
    dedos = {
        4: 3,   # pulgar (tip -> ip)
        8: 6,   # índice
        12: 10, # medio
        16: 14, # anular
        20: 18  # meñique
    }

    for tip, pip in dedos.items():
        if lm[tip].y < lm[pip].y:  # Si la punta está más arriba que el PIP → está extendido
            return False

    return True  # Todas las puntas están abajo
GESTOS = {
    "A": gesto_A
}
