import customtkinter as ctk
from tkinter import messagebox
from PIL import Image, ImageTk
import fdb
import re
import sys
import os
from datetime import datetime

# ===== FUNCIÓN PARA MANEJAR RUTAS CON PYINSTALLER =====
def resource_path(relative_path):
    """Obtiene la ruta absoluta al recurso, funciona para dev y para PyInstaller"""
    try:
        # PyInstaller crea una carpeta temporal y almacena la ruta en _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    
    return os.path.join(base_path, relative_path)

# Configuración de conexión a Firebird
SERVIDOR = "Server"
RUTA_EN_SERVIDOR = r"c:\program files (x86)\common files\aspel\sistemas aspel\sae8.00\empresa01\datos\SAE80Empre01.FDB"
FB_CLIENT = r"C:\Program Files\Firebird\Firebird_2_5\bin\fbclient.dll"
FB_USER = "SYSDBA"
FB_PASSWORD = "masterkey"

# Sintaxis CORRECTA para Firebird en red
FDB_PATH = f"{SERVIDOR}/3050:{RUTA_EN_SERVIDOR}"

# Configurar tema de customtkinter
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

class PriceCheckerT3(ctk.CTk):
    def __init__(self, on_return_login=None):
        super().__init__()
        self.title("Dulcería La Cereza - Verificador de Precios")
        self.on_return_login = on_return_login

        # Pantalla completa con estilo moderno
        self.attributes("-fullscreen", True)
        self.configure(fg_color="#e6f7ff")
        self.bind("<Escape>", self.volver)

        # Variables para detección de código de barras
        self.barcode_buffer = ""
        self.last_key_time = 0

        # Fuentes personalizadas
        self.title_font = ("Arial", 36, "bold")
        self.subtitle_font = ("Arial", 20)
        self.product_font = ("Arial", 28, "bold")
        self.price_font = ("Arial", 24, "bold")
        self.button_font = ("Arial", 16, "bold")

        # Configurar grid principal para expansión completa
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)  # Barra superior
        self.grid_rowconfigure(1, weight=1)  # Contenido principal

        # ========= BARRA SUPERIOR =========
        top_bar = ctk.CTkFrame(self, fg_color="#1e73be", height=80, corner_radius=0)
        top_bar.grid(row=0, column=0, sticky="ew", padx=0, pady=0)
        top_bar.grid_propagate(False)
        top_bar.grid_columnconfigure(1, weight=1)

        # Logo con funcionalidad de refresh
        try:
            logo_path = resource_path("logo.png")
            print(f"🔍 Intentando cargar logo desde: {logo_path}")
            img_logo = Image.open(logo_path)
            self.logo_img = ctk.CTkImage(light_image=img_logo, dark_image=img_logo, size=(60, 60))
            self.logo_btn = ctk.CTkButton(top_bar, image=self.logo_img, text="", 
                                        command=self.refresh_system,
                                        fg_color="transparent", hover_color="#0d5aa7",
                                        width=60, height=60)
            self.logo_btn.grid(row=0, column=0, padx=(20, 10), pady=10, sticky="w")
            print("✅ Logo cargado exitosamente")
        except Exception as e:
            print(f"❌ Error cargando logo: {e}")
            self.logo_btn = ctk.CTkButton(top_bar, text="🔄", font=("Arial", 16, "bold"),
                        text_color="white", command=self.refresh_system,
                        fg_color="transparent", hover_color="#0d5aa7",
                        width=60, height=60)
            self.logo_btn.grid(row=0, column=0, padx=(20, 10), pady=10, sticky="w")

        # Título principal
        ctk.CTkLabel(top_bar, 
                    text="Dulcería La Cereza - Verificador de Precios",
                    font=("Arial", 22, "bold"),
                    text_color="white").grid(row=0, column=1, padx=20, pady=10, sticky="w")

        # ========= CONTENIDO PRINCIPAL =========
        main_container = ctk.CTkFrame(self, fg_color="transparent")
        main_container.grid(row=1, column=0, sticky="nsew", padx=40, pady=20)
        main_container.grid_columnconfigure(0, weight=1)
        main_container.grid_rowconfigure(0, weight=0)  # Sección búsqueda
        main_container.grid_rowconfigure(1, weight=1)  # Sección resultados

        # ========= SECCIÓN DE BÚSQUEDA =========
        search_section = ctk.CTkFrame(main_container, fg_color="transparent")
        search_section.grid(row=0, column=0, sticky="ew", pady=(0, 30))
        search_section.grid_columnconfigure(0, weight=1)

        # Título principal
        ctk.CTkLabel(search_section,
                    text="Verificador de Precios",
                    font=self.title_font,
                    text_color="#2c5282").grid(row=0, column=0, pady=(0, 10))

        # Subtítulo
        ctk.CTkLabel(search_section,
                    text="Escanea el código de barras o ingresa el código manualmente",
                    font=self.subtitle_font,
                    text_color="#4a5568").grid(row=1, column=0, pady=(0, 30))

        # Contenedor para entrada y botón
        input_container = ctk.CTkFrame(search_section, fg_color="transparent")
        input_container.grid(row=2, column=0, sticky="ew", pady=10)
        input_container.grid_columnconfigure(0, weight=1)
        input_container.grid_columnconfigure(1, weight=0)

        # Entrada de código
        self.entry_barcode = ctk.CTkEntry(input_container,
                                        height=60,
                                        font=("Arial", 20),
                                        placeholder_text="Ingresar código de barras...",
                                        corner_radius=12,
                                        border_width=2,
                                        fg_color="white",
                                        border_color="#63b3ed",
                                        text_color="#2d3748",
                                        placeholder_text_color="#a0aec0")
        self.entry_barcode.grid(row=0, column=0, padx=(0, 15), sticky="ew")
        self.entry_barcode.bind("<Return>", self.handle_enter_key)
        # DETECTOR DE CÓDIGO DE BARRAS
        self.entry_barcode.bind("<KeyRelease>", self.on_key_release)

        # Botón Buscar
        self.search_btn = ctk.CTkButton(input_container,
                                        text="🔍 BUSCAR",
                                        font=self.button_font,
                                        width=150,
                                        height=60,
                                        fg_color="#4299e1",
                                        hover_color="#3182ce",
                                        text_color="white",
                                        corner_radius=12,
                                        border_width=2,
                                        border_color="#2b6cb0",
                                        command=self.show_product_info)
        self.search_btn.grid(row=0, column=1, padx=(0, 0), sticky="ew")

        # ========= SECCIÓN DE RESULTADOS =========
        self.results_section = ctk.CTkFrame(main_container, fg_color="transparent")
        self.results_section.grid(row=1, column=0, sticky="nsew", pady=(0, 20))
        self.results_section.grid_columnconfigure(0, weight=1)
        self.results_section.grid_rowconfigure(0, weight=1)

        # Tarjeta de producto (inicialmente oculta)
        self.product_card = ctk.CTkFrame(self.results_section,
                                        fg_color="white",
                                        corner_radius=20,
                                        border_width=3,
                                        border_color="#90cdf4")
        self.product_card.grid(row=0, column=0, sticky="nsew", padx=20)
        self.product_card.grid_propagate(False)
        self.product_card.grid_columnconfigure(0, weight=1)
        self.product_card.grid_rowconfigure(0, weight=1)

        # Contenido de la tarjeta de producto
        card_content = ctk.CTkFrame(self.product_card, fg_color="transparent")
        card_content.grid(row=0, column=0, sticky="nsew", padx=30, pady=30)
        card_content.grid_columnconfigure(0, weight=1)
        card_content.grid_rowconfigure(1, weight=1)  # Espacio para precios

        # Nombre del producto
        self.lbl_name = ctk.CTkLabel(card_content,
                                    text="",
                                    font=self.product_font,
                                    text_color="#2c5282",
                                    wraplength=1000,
                                    justify="center")
        self.lbl_name.grid(row=0, column=0, pady=(0, 30))

        # Contenedor para precios
        prices_container = ctk.CTkFrame(card_content, fg_color="transparent")
        prices_container.grid(row=1, column=0, sticky="nsew")
        prices_container.grid_columnconfigure(0, weight=1)

        # Precio por bolsa
        self.lbl_price_bag = ctk.CTkLabel(prices_container,
                                        text="",
                                        font=self.price_font,
                                        text_color="#2b6cb0")
        self.lbl_price_bag.grid(row=0, column=0, pady=15)

        # Precio por caja
        self.lbl_price_box = ctk.CTkLabel(prices_container,
                                        text="",
                                        font=self.price_font,
                                        text_color="#2c5282")
        self.lbl_price_box.grid(row=1, column=0, pady=15)

        # Información adicional
        self.lbl_info = ctk.CTkLabel(prices_container,
                                    text="",
                                    font=("Arial", 18),
                                    text_color="#718096")
        self.lbl_info.grid(row=2, column=0, pady=20)

        # Inicialmente ocultar la tarjeta de resultados
        self.product_card.grid_remove()

        # ===== Temporizador para borrar producto automáticamente =====
        self.clear_product_job = None

        # Estado de conexión
        self.connection = None
        self.df_products = []
        self.barcodes_dict = {}
        self.connect_to_database()

        # Hacer focus en la entrada
        self.after(100, lambda: self.entry_barcode.focus())

    def get_product_info(self, barcode):
        """Obtiene información del producto - USANDO LA MISMA LÓGICA QUE PRICECHECKERT2"""
        if not self.connection:
            messagebox.showerror("Error", "No hay conexión a la base de datos")
            return None

        try:
            # PRIMERO: Buscar en el diccionario de códigos de barras (igual que PriceCheckerT2)
            barcode = barcode.strip()
            
            # 1. Buscar en diccionario de códigos de barras
            if barcode in self.barcodes_dict:
                product_code = self.barcodes_dict[barcode]
                print(f"🔍 Encontrado en diccionario: {barcode} -> {product_code}")
                product = self.get_product_by_code(product_code)
                if product:
                    return product
            
            # 2. Buscar directamente por código de barras en la base de datos
            print(f"🔍 Buscando directamente por código de barras: {barcode}")
            product_direct = self.get_product_by_barcode_direct(barcode)
            if product_direct:
                print(f"✅ Encontrado por búsqueda directa")
                return product_direct
                
            # 3. Buscar por código normal (por si el código escaneado es igual a la clave)
            print(f"🔍 Buscando por código normal: {barcode}")
            product_by_code = self.get_product_by_code(barcode)
            if product_by_code:
                print(f"✅ Encontrado por código normal")
                return product_by_code
                
            print(f"❌ Código {barcode} no encontrado en ninguna búsqueda")
            return None
            
        except Exception as e:
            print(f"Error en búsqueda: {e}")
            import traceback
            print(traceback.format_exc())
            return None

    def get_product_by_barcode_direct(self, barcode):
        """Busca producto directamente por código de barras en la base de datos"""
        try:
            cursor = self.connection.cursor()
            
            query = """
            SELECT 
                i.CVE_ART,
                i.DESCR,
                i.LIN_PROD,
                c.CVE_ALTER
            FROM CVES_ALTER01 c
            JOIN INVE01 i ON c.CVE_ART = i.CVE_ART
            WHERE c.CVE_ALTER = ? AND i.STATUS <> 'B'
            """
            
            cursor.execute(query, (barcode,))
            result = cursor.fetchone()
            
            if result:
                return self.process_product_result(result)
            return None
            
        except Exception as e:
            print(f"Error en búsqueda directa por código de barras: {e}")
            return None

    def get_product_by_code(self, code):
        """Busca producto por código (CVE_ART) en la base de datos"""
        try:
            cursor = self.connection.cursor()
            
            query = """
            SELECT 
                i.CVE_ART,
                i.DESCR,
                i.LIN_PROD,
                i.CVE_ART as CVE_ALTER
            FROM INVE01 i
            WHERE i.CVE_ART = ? AND i.STATUS <> 'B'
            """
            
            cursor.execute(query, (code,))
            result = cursor.fetchone()
            
            if result:
                return self.process_product_result(result)
            return None
            
        except Exception as e:
            print(f"Error en búsqueda por código: {e}")
            return None

    def process_product_result(self, result):
        """Procesa el resultado de la consulta y devuelve el producto formateado"""
        cve_art, descr, lin_prod, cve_alter = result
        
        precio_base_por_bolsa = self.get_product_price(cve_art)
        cve_esqimpu = self.get_tax_scheme(cve_art)
        precio_final_por_bolsa = self.apply_taxes_and_discount(precio_base_por_bolsa, cve_esqimpu)
        
        bolsas_por_caja, piezas_por_bolsa, total_piezas = self.extract_package_info(descr)
        
        if bolsas_por_caja:
            precio_final_caja = precio_final_por_bolsa * bolsas_por_caja
            info_empaque = f"{bolsas_por_caja} bolsas × {piezas_por_bolsa} piezas por bolsa = {total_piezas} unidades totales"
        else:
            precio_final_caja = precio_final_por_bolsa
            info_empaque = "Producto individual (1 bolsa)"
            bolsas_por_caja = 1
            piezas_por_bolsa = 1
            total_piezas = 1
        
        return {
            'clave': cve_art,
            'nombre': descr,
            'linea': lin_prod,
            'precio_base_por_bolsa': precio_base_por_bolsa,
            'precio_final_por_bolsa': precio_final_por_bolsa,
            'precio_final_caja': precio_final_caja,
            'codigo_barras': cve_alter,
            'info_empaque': info_empaque,
            'bolsas_por_caja': bolsas_por_caja,
            'piezas_por_bolsa': piezas_por_bolsa,
            'total_piezas': total_piezas,
            'cve_esqimpu': cve_esqimpu
        }

    def handle_enter_key(self, event):
        """MANEJA LA TECLA ENTER - LIMPIEZA INMEDIATA"""
        code = self.entry_barcode.get().strip()
        if not code:
            messagebox.showwarning("Aviso", "Por favor ingresa un código de barras")
            return "break"
        
        # ⭐⭐ ELIMINAR EL CÓDIGO INMEDIATAMENTE - PRIMERA ACCIÓN ⭐⭐
        self.entry_barcode.delete(0, "end")
        self.update_idletasks()  # Forzar actualización visual inmediata
        
        # Realizar búsqueda
        self.search_and_show_product(code)
        
        return "break"  # Prevenir comportamiento por defecto

    def on_key_release(self, event):
        """DETECTA CÓDIGO DE BARRAS Y LO ELIMINA INMEDIATAMENTE"""
        current_time = datetime.now().timestamp() * 1000
        
        # Si ha pasado mucho tiempo entre teclas, reiniciar buffer
        if current_time - self.last_key_time > 100:
            self.barcode_buffer = ""
        
        # Agregar caracter al buffer si es imprimible
        if event.char and event.char.isprintable():
            self.barcode_buffer += event.char
        
        self.last_key_time = current_time
        
        # Si el buffer tiene suficiente longitud (código de barras completo)
        if len(self.barcode_buffer) >= 8:
            self.after(10, self.process_complete_barcode)

    def process_complete_barcode(self):
        """PROCESA EL CÓDIGO DE BARRAS COMPLETO - LIMPIEZA INMEDIATA"""
        current_time = datetime.now().timestamp() * 1000
        
        # Verificar que sea un código de barras completo (sin teclas recientes)
        if (current_time - self.last_key_time > 50 and 
            self.barcode_buffer and 
            len(self.barcode_buffer) >= 8):
            
            barcode = self.barcode_buffer.strip()
            print(f"🔍 Código de barras detectado: {barcode}")
            
            # ⭐⭐ ELIMINAR EL CÓDIGO DE BARRAS INMEDIATAMENTE - PRIMERA ACCIÓN ⭐⭐
            self.entry_barcode.delete(0, "end")
            self.update_idletasks()  # Forzar actualización visual inmediata
            
            # Limpiar buffer
            self.barcode_buffer = ""
            
            # Buscar y mostrar el producto
            self.search_and_show_product(barcode)

    def search_and_show_product(self, barcode):
        """Busca y muestra el producto automáticamente"""
        # Mostrar indicador de carga
        self.entry_barcode.configure(state="disabled")
        self.search_btn.configure(state="disabled", text="Buscando...")
        self.update_idletasks()

        try:
            # Buscar producto en la base de datos
            product_info = self.get_product_info(barcode)
            
            if product_info:
                # Mostrar la tarjeta de resultados
                self.product_card.grid()
                
                # Actualizar información del producto
                self.lbl_name.configure(text=product_info['nombre'])
                
                # Formatear precios finales
                precio_bolsa = f"💰 Precio por Bolsa: ${product_info['precio_final_por_bolsa']:,.2f}"
                precio_caja = f"📦 Precio por Caja: ${product_info['precio_final_caja']:,.2f}"
                
                self.lbl_price_bag.configure(text=precio_bolsa)
                self.lbl_price_box.configure(text=precio_caja)
                self.lbl_info.configure(text=product_info['info_empaque'])
                
                print(f"✅ Producto encontrado: {product_info['nombre']}")
                
            else:
                # Mostrar mensaje de error en la tarjeta
                self.product_card.grid()
                self.lbl_name.configure(text="❌ Producto no encontrado")
                self.lbl_price_bag.configure(text="")
                self.lbl_price_box.configure(text="")
                self.lbl_info.configure(text="Verifica el código e intenta nuevamente")
                print(f"❌ No se encontró producto para: {barcode}")

            # Configurar temporizador para limpiar resultados
            if self.clear_product_job:
                self.after_cancel(self.clear_product_job)
            
            self.clear_product_job = self.after(5000, self.clear_product_display)

        except Exception as e:
            messagebox.showerror("Error", f"Error al buscar producto: {str(e)}")
            print(f"❌ Error en búsqueda: {e}")
        
        finally:
            # Restaurar estado normal de los controles
            self.entry_barcode.configure(state="normal")
            self.search_btn.configure(state="normal", text="🔍 BUSCAR")
            # El campo ya está limpio y listo para el próximo escaneo

    def refresh_system(self):
        """Refresca todo el sistema como si se hubiera reiniciado sesión"""
        print("🔄 Refrescando sistema PriceCheckerT3...")
        
        # Mostrar mensaje de carga
        loading_window = ctk.CTkToplevel(self)
        loading_window.title("Actualizando")
        loading_window.geometry("300x150")
        self.centrar_ventana(loading_window, 300, 150)
        loading_window.transient(self)
        loading_window.grab_set()
        loading_window.resizable(False, False)
        
        ctk.CTkLabel(loading_window, text="🔄 Actualizando precios...", 
                    font=("Arial", 14, "bold")).pack(pady=20)
        
        progress = ctk.CTkProgressBar(loading_window, width=250)
        progress.pack(pady=10)
        progress.set(0)
        
        # Actualizar en segundo plano
        def actualizar():
            try:
                # Cerrar conexión anterior si existe
                if self.connection:
                    self.connection.close()
                
                progress.set(0.3)
                
                # Reconectar a la base de datos
                self.connect_to_database()
                progress.set(0.6)
                
                # Limpiar búsqueda y resultados
                self.entry_barcode.delete(0, "end")
                self.clear_product_display()
                
                progress.set(0.9)
                
                # Forzar actualización de la interfaz
                self.update_idletasks()
                
                progress.set(1.0)
                
                loading_window.destroy()
                messagebox.showinfo("✅ Actualizado", "Sistema refrescado exitosamente.\nPrecios actualizados.")
                
            except Exception as e:
                loading_window.destroy()
                messagebox.showerror("❌ Error", f"No se pudo actualizar el sistema:\n{str(e)}")
        
        # Ejecutar actualización después de un breve delay
        self.after(100, actualizar)

    def centrar_ventana(self, ventana, ancho, alto):
        """Centra una ventana en la pantalla"""
        ventana.update_idletasks()
        x = (ventana.winfo_screenwidth() - ancho) // 2
        y = (ventana.winfo_screenheight() - alto) // 2
        ventana.geometry(f"{ancho}x{alto}+{x}+{y}")

    def connect_to_database(self):
        """Conecta a la base de datos Firebird"""
        try:
            # Configurar el cliente de Firebird
            fdb.load_api(FB_CLIENT)
            
            # Conectar a la base de datos
            self.connection = fdb.connect(
                dsn=FDB_PATH,
                user=FB_USER,
                password=FB_PASSWORD,
                charset='UTF8'
            )
            print("✅ Conexión exitosa a la base de datos")
            
            # Cargar productos
            self.load_products()
            
        except Exception as e:
            print(f"❌ Error conectando a la base de datos: {e}")
            messagebox.showerror("Error de Conexión", 
                               f"No se pudo conectar a la base de datos:\n{str(e)}")

    def load_products(self):
        """Carga los productos desde la base de datos"""
        try:
            cursor = self.connection.cursor()
            
            query = """
            SELECT DISTINCT
                i.CVE_ART,
                i.DESCR as DESCRIPCION, 
                i.LIN_PROD as LINEA,
                COALESCE(p.PRECIO, 0) as PRECIO,
                c.CVE_ALTER as CODIGO_BARRAS,
                i.CVE_ESQIMPU
            FROM INVE01 i
            LEFT JOIN PRECIO_X_PROD01 p ON i.CVE_ART = p.CVE_ART AND p.CVE_PRECIO = 1
            LEFT JOIN CVES_ALTER01 c ON i.CVE_ART = c.CVE_ART
            WHERE i.STATUS <> 'B'
            AND (c.CVE_ALTER IS NOT NULL OR i.CVE_ART IS NOT NULL)
            """
            
            cursor.execute(query)
            rows = cursor.fetchall()
            cols = [d[0] for d in cursor.description]
            self.df_products = [dict(zip(cols, row)) for row in rows]
            
            # Crear diccionario de códigos de barras para búsqueda rápida
            self.barcodes_dict = {}
            barcodes_with_data = 0
            
            for product in self.df_products:
                codigo_barras = product.get("CODIGO_BARRAS")
                if codigo_barras and str(codigo_barras).strip():  # Verifica que no esté vacío
                    self.barcodes_dict[str(codigo_barras).strip()] = product["CVE_ART"]
                    barcodes_with_data += 1
            
            print(f"✅ Cargados {len(self.df_products)} productos para búsqueda rápida")
            print(f"✅ Cargados {len(self.barcodes_dict)} códigos de barras")
            print(f"📊 Productos con códigos de barras: {barcodes_with_data}")
            
            # DEBUG: Mostrar algunos códigos de barras cargados
            if self.barcodes_dict:
                sample_barcodes = list(self.barcodes_dict.keys())[:5]
                print(f"🔍 Muestra de códigos cargados: {sample_barcodes}")
            else:
                print("⚠️  ADVERTENCIA: No se cargaron códigos de barras en el diccionario")
                
        except Exception as e:
            print(f"❌ Error cargando productos: {str(e)}")
            import traceback
            print(traceback.format_exc())
            self.df_products = []
            self.barcodes_dict = {}

    def get_tax_scheme(self, clave_articulo):
        """Obtiene el esquema de impuestos (CVE_ESQIMPU) del producto"""
        try:
            cursor = self.connection.cursor()
            query = "SELECT CVE_ESQIMPU FROM INVE01 WHERE CVE_ART = ?"
            cursor.execute(query, (clave_articulo,))
            result = cursor.fetchone()
            
            if result and result[0]:
                return int(result[0])
            else:
                return 1
                
        except Exception as e:
            print(f"Error obteniendo esquema de impuestos: {e}")
            return 1

    def apply_taxes_and_discount(self, precio_base, cve_esqimpu):
        """Aplica impuestos y descuento según el esquema de impuestos"""
        if cve_esqimpu == 1:
            precio_con_impuesto = precio_base
        elif cve_esqimpu == 2:
            precio_con_impuesto = precio_base * 1.16
        elif cve_esqimpu == 3:
            precio_con_impuesto = precio_base * 1.08
        else:
            precio_con_impuesto = precio_base
        
        precio_final = precio_con_impuesto * 0.98
        return precio_final

    def extract_package_info(self, descripcion):
        """Extrae información de empaque del formato 'numero_bolsas/numero_piezas' de la descripción"""
        pattern = r'(\d+)\s*/\s*(\d+)'
        match = re.search(pattern, descripcion)
        
        if match:
            bolsas_por_caja = int(match.group(1))
            piezas_por_bolsa = int(match.group(2))
            total_piezas = bolsas_por_caja * piezas_por_bolsa
            return bolsas_por_caja, piezas_por_bolsa, total_piezas
        
        return None, None, None

    def get_product_price(self, clave_articulo):
        """Obtiene el precio del artículo desde la tabla PRECIO_X_PROD01"""
        try:
            cursor = self.connection.cursor()
            
            query = """
            SELECT PRECIO 
            FROM PRECIO_X_PROD01 
            WHERE CVE_ART = ? 
            ORDER BY CVE_PRECIO
            """
            
            cursor.execute(query, (clave_articulo,))
            result = cursor.fetchone()
            
            if result and result[0]:
                return float(result[0])
            else:
                query_fallback = "SELECT ULT_COSTO FROM INVE01 WHERE CVE_ART = ?"
                cursor.execute(query_fallback, (clave_articulo,))
                result_fallback = cursor.fetchone()
                
                if result_fallback and result_fallback[0]:
                    return float(result_fallback[0])
                else:
                    return 0.0
                    
        except Exception as e:
            print(f"Error obteniendo precio: {e}")
            return 0.0

    def show_product_info(self):
        """Muestra la información del producto encontrado (búsqueda manual)"""
        code = self.entry_barcode.get().strip()
        if not code:
            messagebox.showwarning("Aviso", "Por favor ingresa un código de barras")
            return

        # Mostrar indicador de carga
        self.entry_barcode.configure(state="disabled")
        self.search_btn.configure(state="disabled", text="Buscando...")
        self.update_idletasks()

        try:
            # ⭐⭐ ELIMINAR EL CÓDIGO INMEDIATAMENTE - PRIMERA ACCIÓN ⭐⭐
            self.entry_barcode.delete(0, "end")

            # Buscar producto en la base de datos
            product_info = self.get_product_info(code)
            
            if product_info:
                # Mostrar la tarjeta de resultados
                self.product_card.grid()
                
                # Actualizar información del producto
                self.lbl_name.configure(text=product_info['nombre'])
                
                # Formatear precios finales
                precio_bolsa = f"💰 Precio por Bolsa: ${product_info['precio_final_por_bolsa']:,.2f}"
                precio_caja = f"📦 Precio por Caja: ${product_info['precio_final_caja']:,.2f}"
                
                self.lbl_price_bag.configure(text=precio_bolsa)
                self.lbl_price_box.configure(text=precio_caja)
                self.lbl_info.configure(text=product_info['info_empaque'])
                
                print(f"✅ Producto encontrado: {product_info['nombre']}")
                
            else:
                # Mostrar mensaje de error en la tarjeta
                self.product_card.grid()
                self.lbl_name.configure(text="❌ Producto no encontrado")
                self.lbl_price_bag.configure(text="")
                self.lbl_price_box.configure(text="")
                self.lbl_info.configure(text="Verifica el código e intenta nuevamente")
                print(f"❌ No se encontró producto para: {code}")

            # Configurar temporizador para limpiar resultados
            if self.clear_product_job:
                self.after_cancel(self.clear_product_job)
            
            self.clear_product_job = self.after(5000, self.clear_product_display)

        except Exception as e:
            messagebox.showerror("Error", f"Error al buscar producto: {str(e)}")
            print(f"❌ Error en búsqueda: {e}")
        
        finally:
            # Restaurar estado normal de los controles
            self.entry_barcode.configure(state="normal")
            self.search_btn.configure(state="normal", text="🔍 BUSCAR")
            self.entry_barcode.focus_set()

    def clear_product_display(self):
        """Limpia la pantalla de resultados"""
        self.product_card.grid_remove()
        self.lbl_name.configure(text="")
        self.lbl_price_bag.configure(text="")
        self.lbl_price_box.configure(text="")
        self.lbl_info.configure(text="")
        self.clear_product_job = None

    def volver(self, event=None):
        """Regresa al login"""
        if self.connection:
            self.connection.close()
            print("🔌 Conexión a BD cerrada")
            
        self.destroy()
        if self.on_return_login:
            self.on_return_login()

    def __del__(self):
        """Destructor para cerrar conexión"""
        if hasattr(self, 'connection') and self.connection:
            self.connection.close()


if __name__ == "__main__":
    app = PriceCheckerT3()
    app.mainloop()