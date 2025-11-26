# 🤟 Traductor LSC - Lengua de Señas Colombiana

Sistema completo de reconocimiento y traducción de Lengua de Señas Colombiana (LSC) utilizando visión por computadora y reconocimiento de voz.

## 📋 Características

### 1. 👋 Saludos y Despedidas
Detecta gestos de saludos y despedidas mediante cámara web:
- **Saludos**: Hola, Buenos días, Buenas tardes, Buenas noches
- **Despedidas**: Adiós, Hasta luego
- **Cortesía**: Gracias, Por favor, Mucho gusto, Bien/OK

**Tecnologías**: MediaPipe Hands + MediaPipe Pose para detección precisa con contexto corporal

### 2. 🔢 Números
Reconoce números del 0 al 10 en LSC con síntesis de voz.

### 3. 🔤 Abecedario
Reconocimiento de letras del abecedario en LSC.

### 4. 🎤 Reconocimiento por Audio
Escucha comandos de voz y muestra el video/GIF de la seña correspondiente.

## 🚀 Instalación

### Requisitos Previos
- Python 3.12+
- Webcam
- Micrófono (para reconocimiento por audio)

### Dependencias
```bash
pip install mediapipe opencv-python numpy
pip install gtts pygame
pip install SpeechRecognition Pillow pyaudio
```

## 💻 Uso

### Interfaz Principal
Ejecuta la interfaz gráfica principal:
```bash
python backend/interfaz_principal.py
```

### Módulos Individuales

**Saludos y Despedidas:**
```bash
python backend/saludos_despedidas.py
```

**Números:**
```bash
python backend/numeros.py
```

**Reconocimiento por Audio:**
```bash
python backend/reconocimiento.py
```

## 🎮 Controles

- **ESC**: Salir de cualquier detector
- **Ctrl+C**: Detener el programa en terminal

## 📁 Estructura del Proyecto

```
TraductorLSC/
├── backend/
│   ├── interfaz_principal.py    # Interfaz gráfica principal
│   ├── saludos_despedidas.py    # Detector de saludos/despedidas
│   ├── numeros.py               # Detector de números
│   ├── reconocimiento.py        # Reconocimiento por audio
│   ├── traductor.py             # Traductor del abecedario
│   ├── voz.py                   # Módulo de síntesis de voz
│   └── gestos_lsc.py            # Gestos básicos LSC
└── videos/                      # Videos/GIFs de señas
    └── *.mp4, *.gif
```

## 🎯 Gestos Detectados

### Saludos y Despedidas (10 gestos)
| Gesto | Detección | Características |
|-------|-----------|-----------------|
| HOLA | Movimiento | 2-4 oscilaciones horizontales |
| ADIÓS | Movimiento | 3+ oscilaciones o alta velocidad |
| BUENOS DÍAS | Estático + Pose | Mano abierta arriba, brazo extendido |
| BUENAS TARDES | Movimiento | Movimiento circular a altura de pecho |
| BUENAS NOCHES | Estático + Pose | Puño cerrado cerca de cabeza |
| HASTA LUEGO | Movimiento | Movimiento largo unidireccional |
| BIEN/OK | Estático | Pulgar arriba |
| GRACIAS | Dos manos | Manos juntas bajando |
| MUCHO GUSTO | Dos manos | Dos puños movimiento vertical |
| POR FAVOR | Dos manos | Movimiento circular con manos apiladas |

## ⚙️ Optimizaciones

- **Detección rápida**: 3 frames de confirmación
- **Sistema de bloqueo**: Evita re-detecciones durante 2 segundos
- **Análisis multimodal**: Ángulos, orientación, velocidad y contexto corporal
- **Doble cámara**: MediaPipe Hands + Pose para mayor precisión

## 🤝 Contribuciones

Las contribuciones son bienvenidas. Por favor:
1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/NuevaSeña`)
3. Commit tus cambios (`git commit -m 'Añadir nueva seña'`)
4. Push a la rama (`git push origin feature/NuevaSeña`)
5. Abre un Pull Request

## 📝 Licencia

Este proyecto está bajo la Licencia MIT.

## 👥 Autores

- BEOWULFK - Desarrollo principal

## 🙏 Agradecimientos

- MediaPipe de Google por la librería de detección de manos y pose
- Comunidad LSC por la documentación de señas
- OpenCV por las herramientas de visión por computadora
