import tkinter as tk
from tkinter import ttk
import subprocess
import os
import sys

class InterfazPrincipalLSC:
    def __init__(self, root):
        self.root = root
        self.root.title("Traductor LSC - Lengua de Señas Colombiana")
        self.root.geometry("800x900")
        self.root.configure(bg="#1e1e2e")
        
        # Centrar ventana
        self.centrar_ventana()
        
        # Variables
        self.proceso_activo = None
        
        # Crear interfaz
        self.crear_interfaz()
    
    def centrar_ventana(self):
        """Centrar la ventana en la pantalla"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def crear_interfaz(self):
        """Crear todos los elementos de la interfaz"""
        
        # Header
        header_frame = tk.Frame(self.root, bg="#2e3440", height=100)
        header_frame.pack(fill="x", pady=(0, 20))
        
        titulo = tk.Label(
            header_frame,
            text="🤟 TRADUCTOR LSC 🤟",
            font=("Arial", 28, "bold"),
            bg="#2e3440",
            fg="#88c0d0"
        )
        titulo.pack(pady=20)
        
        subtitulo = tk.Label(
            header_frame,
            text="Lengua de Señas Colombiana",
            font=("Arial", 14),
            bg="#2e3440",
            fg="#d8dee9"
        )
        subtitulo.pack()
        
        # Container principal
        main_container = tk.Frame(self.root, bg="#1e1e2e")
        main_container.pack(expand=True, fill="both", padx=40, pady=20)
        
        # Instrucciones
        instrucciones = tk.Label(
            main_container,
            text="Selecciona una opción para comenzar:",
            font=("Arial", 16),
            bg="#1e1e2e",
            fg="#eceff4"
        )
        instrucciones.pack(pady=(0, 30))
        
        # Frame de botones
        botones_frame = tk.Frame(main_container, bg="#1e1e2e")
        botones_frame.pack(expand=True)
        
        # Crear botones
        self.crear_boton_opcion(
            botones_frame,
            "👋 Saludos y Despedidas",
            "Detecta gestos de saludos y despedidas en LSC",
            "saludos_despedidas.py",
            "#88c0d0"
        ).pack(pady=15, fill="x")
        
        self.crear_boton_opcion(
            botones_frame,
            "🔢 Números",
            "Reconoce números del 0 al 10 en LSC",
            "numeros.py",
            "#a3be8c"
        ).pack(pady=15, fill="x")
        
        self.crear_boton_opcion(
            botones_frame,
            "� Abecedario",
            "Reconoce las letras del abecedario en LSC",
            "traductor.py",
            "#ebcb8b"
        ).pack(pady=15, fill="x")
        
        self.crear_boton_opcion(
            botones_frame,
            "🎤 Reconocimiento por Audio",
            "Reconocimiento de gestos LSC mediante audio",
            "reconocimiento.py",
            "#b48ead"
        ).pack(pady=15, fill="x")
        
        # Footer
        footer_frame = tk.Frame(self.root, bg="#2e3440", height=60)
        footer_frame.pack(fill="x", side="bottom")
        
        footer_text = tk.Label(
            footer_frame,
            text="💡 Presiona ESC en cualquier detector para salir",
            font=("Arial", 10),
            bg="#2e3440",
            fg="#d8dee9"
        )
        footer_text.pack(pady=15)
        
        # Botón de salir
        boton_salir = tk.Button(
            footer_frame,
            text="❌ Salir",
            font=("Arial", 11, "bold"),
            bg="#bf616a",
            fg="white",
            activebackground="#d08770",
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            command=self.cerrar_aplicacion,
            width=15,
            height=1
        )
        boton_salir.pack(pady=5)
    
    def crear_boton_opcion(self, parent, titulo, descripcion, archivo, color):
        """Crear un botón de opción estilizado"""
        
        # Frame contenedor del botón
        btn_frame = tk.Frame(parent, bg="#3b4252", relief="flat", borderwidth=2)
        
        # Frame interior con hover effect
        inner_frame = tk.Frame(btn_frame, bg="#3b4252")
        inner_frame.pack(fill="both", expand=True, padx=3, pady=3)
        
        # Título
        label_titulo = tk.Label(
            inner_frame,
            text=titulo,
            font=("Arial", 16, "bold"),
            bg="#3b4252",
            fg=color,
            anchor="w"
        )
        label_titulo.pack(fill="x", padx=20, pady=(15, 5))
        
        # Descripción
        label_desc = tk.Label(
            inner_frame,
            text=descripcion,
            font=("Arial", 11),
            bg="#3b4252",
            fg="#d8dee9",
            anchor="w"
        )
        label_desc.pack(fill="x", padx=20, pady=(0, 15))
        
        # Eventos de hover
        def on_enter(e):
            btn_frame.config(bg=color)
            inner_frame.config(bg="#434c5e")
            label_titulo.config(bg="#434c5e")
            label_desc.config(bg="#434c5e")
        
        def on_leave(e):
            btn_frame.config(bg="#3b4252")
            inner_frame.config(bg="#3b4252")
            label_titulo.config(bg="#3b4252")
            label_desc.config(bg="#3b4252")
        
        def on_click(e):
            self.ejecutar_detector(archivo)
        
        # Bind de eventos
        for widget in [btn_frame, inner_frame, label_titulo, label_desc]:
            widget.bind("<Enter>", on_enter)
            widget.bind("<Leave>", on_leave)
            widget.bind("<Button-1>", on_click)
            widget.config(cursor="hand2")
        
        return btn_frame
    
    def ejecutar_detector(self, archivo):
        """Ejecutar un detector específico"""
        ruta_backend = os.path.dirname(os.path.abspath(__file__))
        ruta_archivo = os.path.join(ruta_backend, archivo)
        
        if not os.path.exists(ruta_archivo):
            self.mostrar_error(f"No se encontró el archivo: {archivo}")
            return
        
        try:
            # Obtener el ejecutable de Python
            python_exe = sys.executable
            
            # Ejecutar el detector en una nueva ventana
            if os.name == 'nt':  # Windows
                subprocess.Popen([python_exe, ruta_archivo], 
                               creationflags=subprocess.CREATE_NEW_CONSOLE)
            else:  # Linux/Mac
                subprocess.Popen([python_exe, ruta_archivo])
            
            print(f"✅ Ejecutando: {archivo}")
            
        except Exception as e:
            self.mostrar_error(f"Error al ejecutar {archivo}: {str(e)}")
    
    def mostrar_error(self, mensaje):
        """Mostrar ventana de error"""
        error_window = tk.Toplevel(self.root)
        error_window.title("Error")
        error_window.geometry("400x150")
        error_window.configure(bg="#bf616a")
        error_window.resizable(False, False)
        
        # Centrar ventana de error
        error_window.update_idletasks()
        x = (error_window.winfo_screenwidth() // 2) - (200)
        y = (error_window.winfo_screenheight() // 2) - (75)
        error_window.geometry(f'400x150+{x}+{y}')
        
        label = tk.Label(
            error_window,
            text=mensaje,
            font=("Arial", 12),
            bg="#bf616a",
            fg="white",
            wraplength=350
        )
        label.pack(expand=True, pady=20)
        
        boton = tk.Button(
            error_window,
            text="Cerrar",
            font=("Arial", 11),
            bg="#d08770",
            fg="white",
            command=error_window.destroy,
            cursor="hand2",
            relief="flat"
        )
        boton.pack(pady=10)
    
    def cerrar_aplicacion(self):
        """Cerrar la aplicación"""
        self.root.quit()
        self.root.destroy()

def main():
    root = tk.Tk()
    app = InterfazPrincipalLSC(root)
    root.mainloop()

if __name__ == "__main__":
    main()
