import customtkinter as ctk
from tkinter import messagebox
from PIL import Image
import pandas as pd
import styles as st
import os
import sys

# ===== FUNCIÓN PARA MANEJAR RUTAS CON PYINSTALLER =====
def resource_path(relative_path):
    """Obtiene la ruta absoluta al recurso, funciona para dev y para PyInstaller"""
    try:
        # PyInstaller crea una carpeta temporal y almacena la ruta en _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    
    return os.path.join(base_path, relative_path)

# Importar las ventanas de cada tipo
from price_checker_t1 import PriceCheckerT1
from price_checker_t2 import PriceCheckerT2
from price_checker_t3 import PriceCheckerT3


class LoginApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Inicio de Sesión - Dulcerías La Cereza")

        # === Centrar ventana ===
        window_width = 350
        window_height = 400
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = int((screen_width / 2) - (window_width / 2))
        y = int((screen_height / 2) - (window_height / 2))
        self.geometry(f"{window_width}x{window_height}+{x}+{y}")

        self.configure(bg=st.BG_COLOR)

        # === Tarjeta central ===
        self.card = ctk.CTkFrame(self, corner_radius=15,
                                 fg_color=st.CARD_COLOR, width=400, height=450)
        self.card.place(relx=0.5, rely=0.5, anchor="center")

        # Logo - CORREGIDO PARA PYINSTALLER
        try:
            # Usar resource_path para obtener la ruta correcta
            logo_path = resource_path("logo.png")
            print(f"🔍 Intentando cargar logo desde: {logo_path}")
            img = Image.open(logo_path)
            self.logo = ctk.CTkImage(light_image=img, dark_image=img, size=(100, 100))
            ctk.CTkLabel(self.card, image=self.logo, text="").grid(row=0, column=0, columnspan=2, pady=(20, 10))
            print("✅ Logo cargado exitosamente en login")
        except Exception as e:
            print(f"❌ Error cargando logo en login: {e}")
            ctk.CTkLabel(self.card, text="🍒", font=("Arial", 40),
                         text_color="gray").grid(row=0, column=0, columnspan=2, pady=(20, 10))

        ctk.CTkLabel(self.card, text="Inicio de Sesión",
                     font=st.FONT_LOGIN_TITLE, text_color=st.TEXT_COLOR_TITLE).grid(row=1, column=0, columnspan=2, pady=(0, 20))

        # Usuario
        ctk.CTkLabel(self.card, text="Usuario",
                     font=st.FONT_LOGIN_LABEL, text_color=st.TEXT_COLOR_TITLE,
                     anchor="w").grid(row=2, column=0, columnspan=2, padx=20, sticky="w")
        self.entry_user = ctk.CTkEntry(self.card, width=250, placeholder_text="Escribe tu usuario")
        self.entry_user.grid(row=3, column=0, columnspan=2, padx=20, pady=(0, 15))
        self.entry_user.bind("<Return>", lambda e: self.login())

        # Contraseña
        ctk.CTkLabel(self.card, text="Contraseña",
                     font=st.FONT_LOGIN_LABEL, text_color=st.TEXT_COLOR_TITLE,
                     anchor="w").grid(row=4, column=0, columnspan=2, padx=20, sticky="w")
        self.entry_pass = ctk.CTkEntry(self.card, width=250, placeholder_text="Escribe tu contraseña", show="*")
        self.entry_pass.grid(row=5, column=0, columnspan=2, padx=20, pady=(0, 20))
        self.entry_pass.bind("<Return>", lambda e: self.login())

        # Botón login
        ctk.CTkButton(self.card, text="Iniciar Sesión", font=st.FONT_BUTTON,
                      fg_color=st.BUTTON_COLOR, hover_color=st.BUTTON_HOVER, text_color="white",
                      corner_radius=10, command=self.login).grid(row=6, column=0, columnspan=2, pady=(0, 20))

        # Verificar archivos al inicio
        self.verificar_archivos()
        self.table_users()

    def verificar_archivos(self):
        """Verifica que todos los archivos necesarios existan"""
        archivos_necesarios = ['usuarios.xlsx', 'logo.png', 'styles.py']
        
        print("🔍 Verificando archivos...")
        for archivo in archivos_necesarios:
            # Usar resource_path para verificar existencia
            ruta_archivo = resource_path(archivo)
            if os.path.exists(ruta_archivo):
                print(f"✅ {archivo} - ENCONTRADO en: {ruta_archivo}")
            else:
                print(f"❌ {archivo} - NO ENCONTRADO en: {ruta_archivo}")
        
        # Si estamos en un ejecutable PyInstaller
        if getattr(sys, 'frozen', False):
            print("📦 Ejecutando desde .exe")
            print(f"📁 Directorio actual: {os.getcwd()}")
            print(f"📁 Directorio ejecutable: {os.path.dirname(sys.executable)}")
            try:
                print(f"📁 Directorio _MEIPASS: {sys._MEIPASS}")
            except:
                print("📁 _MEIPASS no disponible")

    def table_users(self):
        """Carga los usuarios desde Excel con manejo robusto de rutas"""
        try:
            # Usar resource_path para buscar el archivo de usuarios
            ruta_usuarios = resource_path('usuarios.xlsx')
            
            if os.path.exists(ruta_usuarios):
                df = pd.read_excel(ruta_usuarios)
                print(f"📁 Usuarios cargados desde: {ruta_usuarios}")
            else:
                # Si no se encuentra, crear archivo de usuarios por defecto
                print("📝 Creando archivo de usuarios por defecto...")
                self.crear_usuarios_por_defecto()
                # Intentar cargar nuevamente
                ruta_usuarios = resource_path('usuarios.xlsx')
                if os.path.exists(ruta_usuarios):
                    df = pd.read_excel(ruta_usuarios)
                    print("✅ Archivo de usuarios creado automáticamente")
                else:
                    # Si aún no existe, crear DataFrame vacío
                    print("⚠️ No se pudo crear archivo de usuarios, usando datos por defecto")
                    usuarios_por_defecto = {
                        'Usuario': ['admin', 'usuario1', 'usuario2', 'vendedor', 'gerente'],
                        'Contraseña': ['123', '456', '789', '111', '222'],
                        'Tipo': ['1', '2', '3', '2', '1']
                    }
                    df = pd.DataFrame(usuarios_por_defecto)
            
            self.users_list = {
                row["Usuario"]: {
                    "password": str(row["Contraseña"]),
                    "tipo": str(row["Tipo"])
                }
                for _, row in df.iterrows()
            }
            print(f"✅ {len(self.users_list)} usuarios cargados correctamente")
            
        except Exception as e:
            print(f"❌ Error al cargar usuarios: {str(e)}")
            # Crear usuarios por defecto en memoria si hay error
            self.crear_usuarios_en_memoria()
            messagebox.showwarning("Advertencia", 
                                 f"No se pudo cargar el archivo de usuarios.\nSe usarán usuarios por defecto.\nError: {str(e)}")

    def crear_usuarios_por_defecto(self):
        """Crea un archivo de usuarios por defecto si no existe"""
        try:
            usuarios_por_defecto = {
                'Usuario': ['admin', 'usuario1', 'usuario2', 'vendedor', 'gerente'],
                'Contraseña': ['123', '456', '789', '111', '222'],
                'Tipo': ['1', '2', '3', '2', '1']
            }
            df = pd.DataFrame(usuarios_por_defecto)
            
            # Usar resource_path para determinar dónde guardar
            ruta_guardado = resource_path('usuarios.xlsx')
            df.to_excel(ruta_guardado, index=False)
            print(f"📝 Archivo de usuarios creado en: {ruta_guardado}")
        except Exception as e:
            print(f"❌ Error al crear archivo de usuarios: {str(e)}")
            # Si no se puede crear el archivo, usar datos en memoria
            self.crear_usuarios_en_memoria()

    def crear_usuarios_en_memoria(self):
        """Crea usuarios por defecto en memoria si no se puede acceder al archivo"""
        usuarios_por_defecto = {
            'admin': {'password': '123', 'tipo': '1'},
            'usuario1': {'password': '456', 'tipo': '2'},
            'usuario2': {'password': '789', 'tipo': '3'},
            'vendedor': {'password': '111', 'tipo': '2'},
            'gerente': {'password': '222', 'tipo': '1'}
        }
        self.users_list = usuarios_por_defecto
        print("📝 Usuarios cargados en memoria por defecto")

    def login(self):
        user = self.entry_user.get().strip()
        password = self.entry_pass.get().strip()

        if not user or not password:
            messagebox.showwarning("Advertencia", "Por favor complete ambos campos")
            return

        if user in self.users_list and password == self.users_list[user]["password"]:
            tipo = self.users_list[user]["tipo"]
            messagebox.showinfo("Correcto", f"Bienvenido {user}")
            self.destroy()

            # abrir ventana según el tipo de usuario
            def volver_login():
                app = LoginApp()
                app.mainloop()

            if tipo == "1":
                app = PriceCheckerT1(on_return_login=volver_login)
                app.mainloop()
            elif tipo == "2":
                app = PriceCheckerT2(on_return_login=volver_login)
                app.mainloop()
            elif tipo == "3":
                app = PriceCheckerT3(on_return_login=volver_login)
                app.mainloop()
            else:
                messagebox.showerror("Error", f"Tipo de usuario desconocido: {tipo}")
        else:
            messagebox.showerror("Error", "Usuario o contraseña incorrectos")


if __name__ == "__main__":
    app = LoginApp()
    app.mainloop()