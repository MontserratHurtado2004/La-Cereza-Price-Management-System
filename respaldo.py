#A este le jalan los bnolos pero sin caja 
import customtkinter as ctk
from tkinter import messagebox, ttk
from PIL import Image, ImageTk
import pandas as pd
from math import ceil
import tempfile
import os
import subprocess
import sys
from datetime import datetime
import fdb

# ===== CONFIGURACIÓN DE RED =====
SERVIDOR = "Server"
RUTA_EN_SERVIDOR = r"c:\program files x86\common files\aspel\sistemas aspel\sae8.00\empresa01\datos\SAE80Empre01.FDB"
FB_CLIENT = r"C:\Program Files\Firebird\Firebird_2_5\bin\fbclient.dll"
FB_USER = "SYSDBA"
FB_PASSWORD = "masterkey"

# Sintaxis CORRECTA para Firebird en red
FDB_PATH = f"{SERVIDOR}/3050:{RUTA_EN_SERVIDOR}"

print("🔄 CONFIGURACIÓN FIREBIRD:")
print("Servidor:", SERVIDOR)
print("Ruta en servidor:", RUTA_EN_SERVIDOR)
print("Cadena conexión Firebird:", FDB_PATH)

class PriceCheckerT1(ctk.CTk):
    def __init__(self, on_return_login=None):
        super().__init__()
        self.on_return_login = on_return_login
        self.title("Buscador y Cotizador")
        self.geometry("1400x800")
        self.update_idletasks()
        w, h = 1400, 800
        x = (self.winfo_screenwidth() - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.configure(bg="#f2f2f2")
        self.resizable(True, True)
        self.protocol("WM_DELETE_WINDOW", self.volver)

        # Conexión a la base de datos
        self.conn = None
        self.df_products = []
        self.barcodes_dict = {}
        self.connect_to_db()

        # Variables para seguimiento
        self.last_added_product_id = None
        self.last_added_time = None

        # Variables para lazy loading
        self.current_results = []
        self.displayed_indices = set()
        self.results_per_page = 25

        # Variables para detección de código de barras
        self.barcode_buffer = ""
        self.last_key_time = 0

        self.sales_history = []

        self.setup_ui()

    def setup_ui(self):
        """Configura la interfaz con ADAPTACIÓN COMPLETA Y ACOPLAMIENTO PERFECTO"""
        # ===== BARRA SUPERIOR AZUL =====
        top_bar = ctk.CTkFrame(self, fg_color="#1e73be", height=70)
        top_bar.pack(fill="x", side="top")

        try:
            img_logo = Image.open("logo.png")
            self.logo_img = ctk.CTkImage(light_image=img_logo, dark_image=img_logo, size=(80, 80))
            ctk.CTkLabel(top_bar, image=self.logo_img, text="").pack(side="left", padx=(20,10), pady=10)
        except:
            ctk.CTkLabel(top_bar, text="LOGO", font=("Segoe UI", 18, "bold"),
                         text_color="white").pack(side="left", padx=(20,10), pady=10)

        ctk.CTkLabel(top_bar, text="Dulcería la Cereza, endulza tu vida.",
                     font=("Segoe UI", 24, "bold"), text_color="white").pack(side="left", padx=(10,20))

        ctk.CTkButton(top_bar, text="Lista de precios",
                      fg_color="#0d5aa7", hover_color="#0b4a8a",
                      command=self.abrir_lista_precios).pack(side="right", padx=20, pady=10)

        # ===== CONTENEDOR PRINCIPAL DEBAJO DE LA BARRA AZUL =====
        main_container = ctk.CTkFrame(self, fg_color="#f2f2f2")
        main_container.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Configurar grid para paneles principales CON EXPANSIÓN COMPLETA
        main_container.grid_columnconfigure(0, weight=1)  # Panel izquierdo
        main_container.grid_columnconfigure(1, weight=1)  # Panel derecho
        main_container.grid_rowconfigure(0, weight=1)     # Fila única

        # ===== PANEL IZQUIERDO: BUSCADOR =====
        left = ctk.CTkFrame(main_container, fg_color="#e6f0ff", corner_radius=10)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        # Configurar grid del panel izquierdo CON EXPANSIÓN COMPLETA
        left.grid_rowconfigure(0, weight=0)  # Header
        left.grid_rowconfigure(1, weight=0)  # Controles
        left.grid_rowconfigure(2, weight=1)  # Resultados (EXPANDE)
        left.grid_columnconfigure(0, weight=1)

        # Header del buscador
        search_header = ctk.CTkFrame(left, fg_color="#1e73be", corner_radius=8)
        search_header.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 5))
        ctk.CTkLabel(search_header, text="🔍 BUSCADOR DE PRODUCTOS", font=("Segoe UI", 16, "bold"), 
                    text_color="white").pack(pady=8)

        # Controles de búsqueda
        controls_frame = ctk.CTkFrame(left, fg_color="#e6f0ff")
        controls_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=5)
        controls_frame.grid_columnconfigure(0, weight=1)

        self.search_var = ctk.StringVar()
        entry = ctk.CTkEntry(controls_frame, textvariable=self.search_var,
                             placeholder_text="Descripción, código o línea", 
                             height=40, font=("Segoe UI", 12))
        entry.grid(row=0, column=0, sticky="ew", pady=5)
        entry.bind("<Return>", lambda e: self.do_search())
        entry.bind("<KeyRelease>", self.on_search_key_release)

        self.search_mode = ctk.StringVar(value="descripcion")
        modes = [("Descripción","descripcion"), ("Código","codigo"), ("Línea","linea")]
        mode_frame = ctk.CTkFrame(controls_frame, fg_color="#e6f0ff")
        mode_frame.grid(row=1, column=0, sticky="w", pady=5)
        for text, val in modes:
            ctk.CTkRadioButton(mode_frame, text=text, variable=self.search_mode, value=val,
                              font=("Segoe UI", 11)).pack(side="left", padx=10)

        # Frame de resultados - CON ADAPTACIÓN Y ACOPLAMIENTO COMPLETO
        results_container = ctk.CTkFrame(left, fg_color="#e6f0ff")
        results_container.grid(row=2, column=0, sticky="nsew", padx=10, pady=(5, 10))
        results_container.grid_rowconfigure(0, weight=1)
        results_container.grid_columnconfigure(0, weight=1)

        self.results_frame = ctk.CTkScrollableFrame(results_container, fg_color="#e6f0ff")
        self.results_frame.grid(row=0, column=0, sticky="nsew")

        # ===== PANEL DERECHO: COTIZACIÓN =====
        right = ctk.CTkFrame(main_container, fg_color="white", corner_radius=10)
        right.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        # Configurar grid del panel derecho CON EXPANSIÓN COMPLETA
        right.grid_rowconfigure(0, weight=0)  # Barra superior cotización
        right.grid_rowconfigure(1, weight=0)  # Encabezado tabla
        right.grid_rowconfigure(2, weight=1)  # Items del carrito (EXPANDE)
        right.grid_rowconfigure(3, weight=0)  # Total
        right.grid_columnconfigure(0, weight=1)

        # ===== BARRA SUPERIOR DE COTIZACIÓN (INMEDIATAMENTE DEBAJO DE BARRA AZUL) =====
        top_cotizacion_frame = ctk.CTkFrame(right, fg_color="#2c3e50", height=60, corner_radius=8)
        top_cotizacion_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 5))
        top_cotizacion_frame.grid_propagate(False)
        top_cotizacion_frame.grid_columnconfigure(0, weight=1)
        top_cotizacion_frame.grid_columnconfigure(1, weight=0)
        top_cotizacion_frame.grid_columnconfigure(2, weight=0)
        top_cotizacion_frame.grid_columnconfigure(3, weight=0)

        # Título de cotización
        ctk.CTkLabel(top_cotizacion_frame, text="🛒 COTIZACIÓN ACTUAL", 
                    font=("Segoe UI", 18, "bold"), text_color="white").grid(row=0, column=0, padx=15, pady=10, sticky="w")

        # Cliente
        ctk.CTkLabel(top_cotizacion_frame, text="Cliente:", 
                    font=("Segoe UI", 12, "bold"), text_color="white").grid(row=0, column=1, padx=5, pady=10)
        
        self.cliente_var = ctk.StringVar()
        cliente_entry = ctk.CTkEntry(top_cotizacion_frame, textvariable=self.cliente_var,
                                   placeholder_text="Nombre del cliente", 
                                   width=200, height=35, font=("Segoe UI", 11))
        cliente_entry.grid(row=0, column=2, padx=5, pady=10)

        # Checkbox bolos
        self.bolos_enabled = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(top_cotizacion_frame, text="Hacer bolos", variable=self.bolos_enabled, 
                       command=self.bolos_trigger, font=("Segoe UI", 11),
                       text_color="white", fg_color="#3498db").grid(row=0, column=3, padx=10, pady=10)

        # ===== ENCABEZADO TABLA COTIZACIÓN =====
        header_frame = ctk.CTkFrame(right, fg_color="#1e73be", height=35)
        header_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 5))
        header_frame.grid_propagate(False)
        
        # Grid perfectamente alineado para el header
        header_frame.grid_columnconfigure(0, weight=0, minsize=100)  # Unidades
        header_frame.grid_columnconfigure(1, weight=1, minsize=200)  # Descripción
        header_frame.grid_columnconfigure(2, weight=0, minsize=100)  # Precio
        header_frame.grid_columnconfigure(3, weight=0, minsize=100)  # Total
        header_frame.grid_columnconfigure(4, weight=0, minsize=80)   # Acciones

        ctk.CTkLabel(header_frame, text="UNIDADES", anchor="center", 
                    font=("Segoe UI", 12, "bold"), text_color="white").grid(row=0, column=0, padx=2, sticky="ew")
        ctk.CTkLabel(header_frame, text="DESCRIPCIÓN", anchor="center", 
                    font=("Segoe UI", 12, "bold"), text_color="white").grid(row=0, column=1, padx=2, sticky="ew")
        ctk.CTkLabel(header_frame, text="PRECIO", anchor="center", 
                    font=("Segoe UI", 12, "bold"), text_color="white").grid(row=0, column=2, padx=2, sticky="ew")
        ctk.CTkLabel(header_frame, text="TOTAL", anchor="center", 
                    font=("Segoe UI", 12, "bold"), text_color="white").grid(row=0, column=3, padx=2, sticky="ew")
        ctk.CTkLabel(header_frame, text="ACCIONES", anchor="center", 
                    font=("Segoe UI", 12, "bold"), text_color="white").grid(row=0, column=4, padx=2, sticky="ew")

        # ===== CONTENEDOR DE ITEMS DEL CARRITO - CON EXPANSIÓN COMPLETA =====
        items_container = ctk.CTkFrame(right, fg_color="white")
        items_container.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0, 10))
        items_container.grid_rowconfigure(0, weight=1)
        items_container.grid_columnconfigure(0, weight=1)

        self.items_frame = ctk.CTkScrollableFrame(items_container, fg_color="white")
        self.items_frame.grid(row=0, column=0, sticky="nsew")

        # ===== BARRA INFERIOR CON TOTAL Y BOTONES =====
        bottom_frame = ctk.CTkFrame(right, fg_color="#ecf0f1", height=70)
        bottom_frame.grid(row=3, column=0, sticky="ew", padx=10, pady=10)
        bottom_frame.grid_propagate(False)
        bottom_frame.grid_columnconfigure(0, weight=1)
        bottom_frame.grid_columnconfigure(1, weight=0)

        # Total a la izquierda
        total_container = ctk.CTkFrame(bottom_frame, fg_color="transparent")
        total_container.grid(row=0, column=0, sticky="w", padx=20, pady=10)
        
        self.total_label = ctk.CTkLabel(total_container, text="$0.00", 
                                       font=("Segoe UI", 24, "bold"), text_color="#1e73be")
        self.total_label.pack(anchor="w")
        
        ctk.CTkLabel(total_container, text="Total de la cotización", 
                    font=("Segoe UI", 11), text_color="#7f8c8d").pack(anchor="w")

        # Botones a la derecha
        buttons_container = ctk.CTkFrame(bottom_frame, fg_color="transparent")
        buttons_container.grid(row=0, column=1, sticky="e", padx=20, pady=10)
        
        ctk.CTkButton(buttons_container, text="🗑️ LIMPIAR", command=self.clear_cart,
                     fg_color="#e74c3c", hover_color="#c0392b", font=("Segoe UI", 12, "bold"),
                     width=120, height=35).pack(side="left", padx=5)
        
        ctk.CTkButton(buttons_container, text="📤 EXPORTAR", command=self.export_to_excel,
                     fg_color="#27ae60", hover_color="#219a52", font=("Segoe UI", 12, "bold"),
                     width=120, height=35).pack(side="left", padx=5)

        # Inicializar variables
        self.cart = []
        self.fake_db = self.load_real_db()
        self.bolos_cantidad = 1
        self.bolos_piezas = 10

        # Configurar eventos para lazy loading y redimensionamiento
        self.results_frame._parent_canvas.bind("<Configure>", self.on_results_scroll)
        self.bind("<Configure>", self.on_window_resize)

    def on_window_resize(self, event=None):
        """Maneja el redimensionamiento de la ventana para ADAPTACIÓN COMPLETA"""
        if event and event.widget == self:
            self.update_idletasks()

    # ===== MÉTODOS DE BASE DE DATOS =====
    def connect_to_db(self):
        try:
            print(f"🔗 Conectando a la base de datos SAE...")
            
            self.conn = fdb.connect(
                dsn=FDB_PATH,
                user=FB_USER,
                password=FB_PASSWORD,
                charset='UTF8',
                fb_library_name=FB_CLIENT
            )
            cur = self.conn.cursor()
            
            print("✅ CONEXIÓN EXITOSA A FIREBIRD")
            
            # CONSULTA CORREGIDA - Código de CVE_ALTER y Línea de LIN_PROD
            query = """
            SELECT 
                COALESCE(c.CVE_ALTER, i.CVE_ART) as CODIGO,
                i.DESCR as DESCRIPCION, 
                i.LIN_PROD as LINEA,
                COALESCE(p.PRECIO, 0) as PRECIO,
                COALESCE(c.CVE_ALTER, i.CVE_ART) as CODIGO_BARRAS
            FROM INVE01 i
            LEFT JOIN PRECIO_X_PROD01 p ON i.CVE_ART = p.CVE_ART
            LEFT JOIN CVES_ALTER01 c ON i.CVE_ART = c.CVE_ART
            WHERE (p.CVE_PRECIO = 1 OR p.CVE_PRECIO IS NULL)
            AND i.STATUS <> 'B'
            """
            
            cur.execute(query)
            rows = cur.fetchall()
            cols = [d[0] for d in cur.description]
            self.df_products = [dict(zip(cols, row)) for row in rows]
            
            # Procesar precios
            for p in self.df_products:
                try:
                    p["PRECIO"] = float(p["PRECIO"])
                except:
                    p["PRECIO"] = 0.0
            
            print(f"✅ Cargados {len(self.df_products)} productos")
            
            # Crear diccionario de códigos de barras
            self.barcodes_dict = {}
            for product in self.df_products:
                if product.get("CODIGO_BARRAS") and product["CODIGO_BARRAS"] != product["CODIGO"]:
                    self.barcodes_dict[product["CODIGO_BARRAS"]] = product["CODIGO"]
            
            print(f"✅ Cargados {len(self.barcodes_dict)} códigos de barras")
                
        except Exception as e:
            print(f"❌ Error al conectar con Firebird: {str(e)}")
            messagebox.showerror("Error de Conexión", 
                               f"No se pudo conectar a la base de datos:\n{str(e)}")
            self.df_products = []

    def load_real_db(self):
        """Carga los productos desde la base de datos real"""
        real_db = []
        for p in self.df_products:
            # Extraer información de empaque
            bolsas_por_caja = 1
            piezas_por_bolsa = 1
            
            descripcion = p.get("DESCRIPCION", "")
            
            # Buscar patrones como "10/20"
            import re
            patron = r'(\d+)/(\d+)'
            coincidencias = re.findall(patron, descripcion)
            if coincidencias:
                ultimo = coincidencias[-1]
                bolsas_por_caja = int(ultimo[0])
                piezas_por_bolsa = int(ultimo[1])
            
            piezas_por_caja = bolsas_por_caja * piezas_por_bolsa
            precio_por_caja = p.get("PRECIO", 0.0) * piezas_por_caja
            
            producto = {
                "codigo": p.get("CODIGO", ""),
                "descripcion": p.get("DESCRIPCION", ""),
                "precio": p.get("PRECIO", 0.0),
                "precio_caja": precio_por_caja,
                "bolsas_por_caja": bolsas_por_caja,
                "piezas_por_bolsa": piezas_por_bolsa,
                "piezas_por_caja": piezas_por_caja,
                "linea": p.get("LINEA", ""),
                "codigo_barras": p.get("CODIGO_BARRAS", p.get("CODIGO", ""))
            }
            real_db.append(producto)
        
        print(f"✅ Base de datos local cargada con {len(real_db)} productos")
        return real_db

    # ===== MÉTODOS DE BÚSQUEDA Y CÓDIGO DE BARRAS =====
    def on_search_key_release(self, event):
        """Maneja la entrada de código de barras"""
        current_time = datetime.now().timestamp() * 1000
        
        if current_time - self.last_key_time > 100:
            self.barcode_buffer = ""
        
        if event.char and event.char.isprintable():
            self.barcode_buffer += event.char
        
        self.last_key_time = current_time
        
        if len(self.barcode_buffer) >= 8:
            self.after(50, self.check_barcode_complete)

    def check_barcode_complete(self):
        """Verifica si se completó un código de barras"""
        current_time = datetime.now().timestamp() * 1000
        
        if (current_time - self.last_key_time > 50 and 
            self.barcode_buffer and 
            len(self.barcode_buffer) >= 8):
            
            barcode = self.barcode_buffer.strip()
            print(f"🔍 Código de barras detectado: {barcode}")
            
            product_found = self.find_product_by_barcode(barcode)
            
            if product_found:
                self.add_to_cart_by_barcode(product_found)
                self.barcode_buffer = ""
                if self.search_mode.get() == "codigo":
                    self.search_var.set("")
            
            self.barcode_buffer = ""

    def find_product_by_barcode(self, barcode):
        """Busca producto por código de barras"""
        barcode = barcode.strip()
        
        if barcode in self.barcodes_dict:
            product_code = self.barcodes_dict[barcode]
            return next((p for p in self.fake_db if p["codigo"] == product_code), None)
        
        return next((p for p in self.fake_db if p.get("codigo_barras", "") == barcode), None)

    def add_to_cart_by_barcode(self, product):
        """Agrega producto a la cotización automáticamente"""
        for item in self.cart:
            if item["producto"]["codigo"] == product["codigo"]:
                item["cantidad"] += 1
                self.last_added_product_id = product["codigo"]
                self.last_added_time = datetime.now()
                self.refresh_cart()
                return
        
        self.cart.append({"producto": product, "cantidad": 1})
        self.last_added_product_id = product["codigo"]
        self.last_added_time = datetime.now()
        self.refresh_cart()

    def do_search(self):
        """Realiza búsqueda de productos"""
        query = self.search_var.get().strip()
        mode = self.search_mode.get()
        
        # Limpiar resultados anteriores
        for widget in self.results_frame.winfo_children():
            widget.destroy()
        
        if not query:
            return
            
        query_lower = query.lower()
        results = []
        
        if mode == "descripcion":
            results = [p for p in self.fake_db if query_lower in p["descripcion"].lower()]
        elif mode == "codigo":
            results = [p for p in self.fake_db if query_lower in p["codigo"].lower()]
        elif mode == "linea":
            results = [p for p in self.fake_db if p.get("linea","").lower() == query_lower]
        
        if not results:
            no_results_frame = ctk.CTkFrame(self.results_frame, fg_color="#f8f9fa", height=60)
            no_results_frame.pack(fill="x", padx=5, pady=10)
            no_results_frame.pack_propagate(False)
            ctk.CTkLabel(no_results_frame, text=f"🔍 No se encontraron productos para: '{query}'", 
                        text_color="#7f8c8d", font=("Segoe UI", 12)).pack(expand=True)
            return
        
        self.current_results = results
        self.displayed_indices.clear()
        self.load_more_results()

    def load_more_results(self):
        """Carga más resultados"""
        start_idx = len(self.displayed_indices)
        end_idx = min(start_idx + self.results_per_page, len(self.current_results))
        
        for i in range(start_idx, end_idx):
            if i not in self.displayed_indices:
                self.add_result_row(self.current_results[i], i)
                self.displayed_indices.add(i)

    def on_results_scroll(self, event=None):
        """Detecta scroll para cargar más resultados"""
        canvas = self.results_frame._parent_canvas
        if canvas.yview()[1] >= 0.8:
            if len(self.displayed_indices) < len(self.current_results):
                self.load_more_results()

    def add_result_row(self, product, index):
        """Agrega una fila de resultado CON ADAPTACIÓN COMPLETA AL TAMAÑO"""
        frame = ctk.CTkFrame(self.results_frame, fg_color="white", height=45)
        frame.pack(fill="x", padx=5, pady=2)
        frame.pack_propagate(False)
        
        # Configurar grid para ADAPTACIÓN COMPLETA
        frame.grid_columnconfigure(0, weight=1)  # Descripción expandible
        frame.grid_columnconfigure(1, weight=0)  # Precio fijo
        frame.grid_columnconfigure(2, weight=0)  # Botón fijo
        
        # Descripción del producto - SE ADAPTA AL ANCHO DISPONIBLE
        desc_text = f'{product["codigo"]} - {product["descripcion"]}'
        desc_label = ctk.CTkLabel(frame, text=desc_text, anchor="w", 
                                font=("Segoe UI", 11), text_color="#2c3e50")
        desc_label.grid(row=0, column=0, padx=10, pady=5, sticky="ew")
        
        # Precio
        precio_label = ctk.CTkLabel(frame, text=f'${product["precio"]:.2f}', 
                                  font=("Segoe UI", 11, "bold"), text_color="#1e73be",
                                  width=80)
        precio_label.grid(row=0, column=1, padx=5, pady=5)
        
        # Botón + para agregar manualmente
        add_btn = ctk.CTkButton(frame, text="+", width=40, height=35,
                              command=lambda p=product: self.add_product_by_click(p),
                              font=("Segoe UI", 14, "bold"),
                              fg_color="#27ae60", hover_color="#219a52",
                              corner_radius=6)
        add_btn.grid(row=0, column=2, padx=10, pady=5)

    def add_product_by_click(self, product):
        """Agrega producto al hacer clic en el botón +"""
        self.search_var.set("")  # Limpiar búsqueda
        self.add_product_direct(product)

    def add_product_direct(self, product):
        """Agrega producto directamente sin búsqueda"""
        for item in self.cart:
            if item["producto"]["codigo"] == product["codigo"]:
                item["cantidad"] += 1
                self.last_added_product_id = product["codigo"]
                self.last_added_time = datetime.now()
                self.refresh_cart()
                return
        
        self.cart.append({"producto": product, "cantidad": 1})
        self.last_added_product_id = product["codigo"]
        self.last_added_time = datetime.now()
        self.refresh_cart()

    def refresh_cart(self):
        """Actualiza el carrito con ADAPTACIÓN COMPLETA AL TAMAÑO"""
        for w in self.items_frame.winfo_children():
            w.destroy()

        total = 0
        for item in self.cart:
            p = item["producto"]
            frame = ctk.CTkFrame(self.items_frame, fg_color="white", height=45)
            frame.pack(fill="x", pady=2, padx=5)
            frame.pack_propagate(False)
            
            # Configurar grid para ADAPTACIÓN COMPLETA
            frame.grid_columnconfigure(0, weight=0, minsize=100)  # Unidades
            frame.grid_columnconfigure(1, weight=1, minsize=200)  # Descripción
            frame.grid_columnconfigure(2, weight=0, minsize=100)  # Precio
            frame.grid_columnconfigure(3, weight=0, minsize=100)  # Total
            frame.grid_columnconfigure(4, weight=0, minsize=80)   # Acciones

            qty_var = ctk.IntVar(value=item["cantidad"])
            
            def update_qty(var=qty_var, i=item):
                new_qty = var.get()
                if new_qty <= 0:
                    self.cart.remove(i)
                    self.refresh_cart()
                else:
                    i["cantidad"] = new_qty
                    self.refresh_cart()

            # Controles de cantidad
            qty_frame = ctk.CTkFrame(frame, fg_color="transparent", width=100)
            qty_frame.grid(row=0, column=0, padx=2, sticky="w")
            qty_frame.grid_propagate(False)
            
            ctk.CTkButton(qty_frame, text="-", width=25, height=25,
                         command=lambda: qty_var.set(max(qty_var.get()-1,0)) or update_qty(),
                         fg_color="#e74c3c", hover_color="#c0392b",
                         font=("Segoe UI", 10, "bold")).pack(side="left", padx=1)
            
            qty_entry = ctk.CTkEntry(qty_frame, textvariable=qty_var, width=40, height=25,
                                   font=("Segoe UI", 10), justify="center")
            qty_entry.pack(side="left", padx=1)
            qty_entry.bind("<Return>", lambda e, var=qty_var, i=item: update_qty(var,i))
            
            ctk.CTkButton(qty_frame, text="+", width=25, height=25,
                         command=lambda: qty_var.set(qty_var.get()+1) or update_qty(),
                         fg_color="#27ae60", hover_color="#219a52",
                         font=("Segoe UI", 10, "bold")).pack(side="left", padx=1)

            # Descripción - SE ADAPTA AL ANCHO DISPONIBLE
            desc_text = p["descripcion"]
            desc_label = ctk.CTkLabel(frame, text=desc_text, anchor="w", 
                                    font=("Segoe UI", 10), text_color="#2c3e50")
            desc_label.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
            
            # Precios
            ctk.CTkLabel(frame, text=f"${p['precio']:.2f}", width=100, anchor="center", 
                        font=("Segoe UI", 10), text_color="#7f8c8d").grid(row=0, column=2, padx=2)
            
            total_item = p["precio"] * item["cantidad"]
            ctk.CTkLabel(frame, text=f"${total_item:.2f}", width=100, anchor="center", 
                        font=("Segoe UI", 10, "bold"), text_color="#2c3e50").grid(row=0, column=3, padx=2)
            
            # Botón eliminar
            ctk.CTkButton(frame, text="✕", width=30, height=30,
                         command=lambda i=item: self.remove_item(i),
                         fg_color="#95a5a6", hover_color="#7f8c8d",
                         font=("Segoe UI", 10, "bold"),
                         corner_radius=6).grid(row=0, column=4, padx=5)
            
            total += total_item

        self.total_label.configure(text=f"${total:.2f}")

    def remove_item(self, item):
        self.cart.remove(item)
        self.refresh_cart()

    def clear_cart(self):
        self.cart.clear()
        self.refresh_cart()
        self.cliente_var.set("")

    # ===== MÉTODOS DE BOLOS =====
    def bolos_trigger(self):
        if self.bolos_enabled.get():
            self.open_bolos_dialog()

    def open_bolos_dialog(self):
        win = ctk.CTkToplevel(self)
        win.title("Bolos")
        self.centrar_ventana(win, 300, 200)
        win.grab_set()

        ctk.CTkLabel(win, text="Cantidad de bolos:").pack(pady=5)
        bolos_var = ctk.IntVar(value=self.bolos_cantidad)
        entry_bolos = ctk.CTkEntry(win, textvariable=bolos_var)
        entry_bolos.pack(pady=5)
        entry_bolos.focus()

        ctk.CTkLabel(win, text="Piezas por bolo:").pack(pady=5)
        piezas_var = ctk.IntVar(value=self.bolos_piezas)
        ctk.CTkEntry(win, textvariable=piezas_var).pack(pady=5)

        def aplicar():
            self.bolos_cantidad = bolos_var.get()
            self.bolos_piezas = piezas_var.get()
            for item in self.cart:
                producto = item["producto"]
                item["cantidad"] = ceil(self.bolos_cantidad * self.bolos_piezas / producto["piezas_por_bolsa"])
            self.refresh_cart()
            win.destroy()

        ctk.CTkButton(win, text="Aplicar", command=aplicar).pack(pady=10)
        win.bind("<Return>", lambda e: aplicar())

    # ===== MÉTODOS DE LISTA DE PRECIOS =====
    def abrir_lista_precios(self):
        """Abre ventana para lista de precios con MÁRGENES AMPLIOS"""
        win = ctk.CTkToplevel(self)
        win.title("Lista de Precios - Dulcería La Cereza")
        win.geometry("1200x750")
        self.center_popup(win, 1200, 750)
        win.grab_set()
        win.transient(self)
        win.configure(fg_color="#f8fbff")

        # Configurar grid principal
        win.grid_columnconfigure(0, weight=1)
        win.grid_rowconfigure(1, weight=1)

        # Header
        header_frame = ctk.CTkFrame(win, fg_color="#1e73be", height=80, corner_radius=0)
        header_frame.grid(row=0, column=0, sticky="ew", padx=0, pady=0)
        header_frame.grid_propagate(False)
        
        ctk.CTkLabel(header_frame, text="📋 LISTA COMPLETA DE PRECIOS", 
                    font=("Segoe UI", 20, "bold"), text_color="white").pack(expand=True)

        # Controles de búsqueda CON MÁRGENES AMPLIOS
        controls_frame = ctk.CTkFrame(win, fg_color="white", corner_radius=12)
        controls_frame.grid(row=1, column=0, sticky="nsew", padx=25, pady=25)
        controls_frame.grid_columnconfigure(0, weight=1)
        controls_frame.grid_rowconfigure(1, weight=1)

        # Controles superiores
        top_controls = ctk.CTkFrame(controls_frame, fg_color="transparent")
        top_controls.grid(row=0, column=0, sticky="ew", padx=20, pady=20)
        top_controls.grid_columnconfigure(1, weight=1)

        # Filtro por tipo
        ctk.CTkLabel(top_controls, text="Filtrar por:", 
                    font=("Segoe UI", 13, "bold"), text_color="#1e73be").grid(row=0, column=0, padx=15, pady=12, sticky="w")
        
        self.lista_filter_type = ctk.StringVar(value="todos")
        filter_combo = ctk.CTkComboBox(top_controls, 
                                     values=["Todos", "Línea", "Producto"],
                                     variable=self.lista_filter_type,
                                     width=150, 
                                     height=40,
                                     state="readonly",
                                     font=("Segoe UI", 12),
                                     command=self.filtrar_lista_precios)
        filter_combo.grid(row=0, column=1, padx=15, pady=12, sticky="w")

        # Campo de búsqueda
        ctk.CTkLabel(top_controls, text="Buscar:", 
                    font=("Segoe UI", 13, "bold"), text_color="#1e73be").grid(row=0, column=2, padx=15, pady=12, sticky="w")
        
        self.lista_search_var = ctk.StringVar()
        search_entry = ctk.CTkEntry(top_controls, textvariable=self.lista_search_var,
                                placeholder_text="Ingrese texto a buscar...", 
                                width=300,
                                height=40,
                                font=("Segoe UI", 12))
        search_entry.grid(row=0, column=3, padx=15, pady=12, sticky="ew")
        search_entry.bind("<KeyRelease>", lambda e: self.filtrar_lista_precios())

        # Botón mostrar todo
        ctk.CTkButton(top_controls, text="🔄 MOSTRAR TODO", 
                     command=self.mostrar_todo_lista_precios,
                     width=160, height=40,
                     font=("Segoe UI", 12, "bold"),
                     fg_color="#0d5aa7", hover_color="#0b4a8a").grid(row=0, column=4, padx=15, pady=12)

        # Frame para tabla
        table_container = ctk.CTkFrame(controls_frame, fg_color="transparent")
        table_container.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 20))
        table_container.grid_rowconfigure(0, weight=1)
        table_container.grid_columnconfigure(0, weight=1)

        # Crear Treeview
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", 
                    background="white",
                    foreground="#2c3e50",
                    rowheight=30,
                    fieldbackground="white",
                    borderwidth=0,
                    font=('Segoe UI', 10))
        style.configure("Treeview.Heading",
                    background="#1e73be",
                    foreground="white",
                    font=('Segoe UI', 11, 'bold'),
                    borderwidth=1,
                    relief="flat")
        style.map('Treeview', 
                 background=[('selected', '#1e73be')],
                 foreground=[('selected', 'white')])

        # Scrollbars
        tree_scroll_y = ttk.Scrollbar(table_container, orient="vertical")
        tree_scroll_y.grid(row=0, column=1, sticky="ns")

        tree_scroll_x = ttk.Scrollbar(table_container, orient="horizontal")
        tree_scroll_x.grid(row=1, column=0, sticky="ew")

        # Treeview
        self.lista_tree = ttk.Treeview(table_container, 
                                     yscrollcommand=tree_scroll_y.set,
                                     xscrollcommand=tree_scroll_x.set,
                                     selectmode="extended",
                                     height=18,
                                     style="Treeview")
        self.lista_tree.grid(row=0, column=0, sticky="nsew")

        tree_scroll_y.config(command=self.lista_tree.yview)
        tree_scroll_x.config(command=self.lista_tree.xview)

        # Definir columnas
        columns = ("Código", "Descripción", "Línea", "Bolsas/Caja", "Pzs/Bolsa", 
                  "Pzs/Caja", "Precio Pieza", "Precio Caja", "Código Barras")
        
        self.lista_tree['columns'] = columns

        # Formatear columnas
        self.lista_tree.column("#0", width=0, stretch=False)
        self.lista_tree.column("Código", anchor="w", width=120)
        self.lista_tree.column("Descripción", anchor="w", width=300)
        self.lista_tree.column("Línea", anchor="w", width=150)
        self.lista_tree.column("Bolsas/Caja", anchor="center", width=100)
        self.lista_tree.column("Pzs/Bolsa", anchor="center", width=100)
        self.lista_tree.column("Pzs/Caja", anchor="center", width=100)
        self.lista_tree.column("Precio Pieza", anchor="e", width=120)
        self.lista_tree.column("Precio Caja", anchor="e", width=120)
        self.lista_tree.column("Código Barras", anchor="w", width=150)

        # Crear headings
        self.lista_tree.heading("#0", text="", anchor="w")
        for col in columns:
            self.lista_tree.heading(col, text=col, anchor="center")

        # Botones de acción
        action_frame = ctk.CTkFrame(win, fg_color="transparent")
        action_frame.grid(row=2, column=0, sticky="ew", padx=25, pady=25)
        
        ctk.CTkButton(action_frame, text="📊 EXPORTAR A EXCEL", 
                     command=self.exportar_lista_precios_excel,
                     fg_color="#27ae60", hover_color="#219a52",
                     font=("Segoe UI", 13, "bold"), 
                     width=200, height=45, 
                     corner_radius=8).pack(side="left", padx=15)

        ctk.CTkButton(action_frame, text="❌ CERRAR", 
                     command=win.destroy,
                     font=("Segoe UI", 13, "bold"), 
                     width=120, height=45,
                     corner_radius=8,
                     fg_color="#95a5a6", hover_color="#7f8c8d").pack(side="right", padx=15)

        # Cargar datos iniciales
        self.mostrar_todo_lista_precios()

    def filtrar_lista_precios(self, event=None):
        """Filtra la lista de precios"""
        filter_type = self.lista_filter_type.get()
        search_text = self.lista_search_var.get().strip().lower()

        # Limpiar tabla
        for item in self.lista_tree.get_children():
            self.lista_tree.delete(item)

        productos_filtrados = []

        if filter_type == "todos" or not filter_type:
            productos_filtrados = self.fake_db
        elif filter_type == "Línea":
            if search_text:
                productos_filtrados = [p for p in self.fake_db 
                                     if search_text in p.get("linea", "").lower()]
            else:
                productos_filtrados = self.fake_db
        elif filter_type == "Producto":
            if search_text:
                productos_filtrados = [
                    p for p in self.fake_db 
                    if (search_text in p["codigo"].lower() or 
                        search_text in p["descripcion"].lower() or
                        search_text in p.get("codigo_barras", "").lower())
                ]
            else:
                productos_filtrados = self.fake_db

        # Insertar datos
        for producto in productos_filtrados:
            self.lista_tree.insert("", "end", values=(
                producto["codigo"],
                producto["descripcion"],
                producto["linea"],
                producto["bolsas_por_caja"],
                producto["piezas_por_bolsa"],
                producto["piezas_por_caja"],
                f"${producto['precio']:.2f}",
                f"${producto['precio_caja']:.2f}",
                producto.get("codigo_barras", "")
            ))

    def mostrar_todo_lista_precios(self):
        """Muestra todos los productos"""
        self.lista_filter_type.set("todos")
        self.lista_search_var.set("")
        self.filtrar_lista_precios()

    def exportar_lista_precios_excel(self):
        """Exporta la lista de precios a Excel"""
        items = self.lista_tree.get_children()
        productos_exportar = []
        
        for item in items:
            valores = self.lista_tree.item(item, "values")
            if valores:
                producto = next((p for p in self.fake_db if p["codigo"] == valores[0]), None)
                if producto:
                    productos_exportar.append(producto)
        
        if not productos_exportar:
            messagebox.showwarning("Advertencia", "No hay productos para exportar")
            return

        # Crear DataFrame
        df = pd.DataFrame([{
            "Código": p["codigo"],
            "Descripción": p["descripcion"],
            "Línea": p["linea"],
            "Bolsas por Caja": p["bolsas_por_caja"],
            "Piezas por Bolsa": p["piezas_por_bolsa"],
            "Piezas por Caja": p["piezas_por_caja"],
            "Precio por Pieza": p["precio"],
            "Precio por Caja": p["precio_caja"],
            "Código de Barras": p.get("codigo_barras", "")
        } for p in productos_exportar])
        
        df = df.sort_values(["Línea", "Código"])
        
        # Crear archivo temporal
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
        
        try:
            with pd.ExcelWriter(temp_file.name, engine='xlsxwriter') as writer:
                df.to_excel(writer, sheet_name="Lista de Precios", index=False, startrow=6)
                
                workbook = writer.book
                worksheet = writer.sheets["Lista de Precios"]
                
                # Formatos
                title_format = workbook.add_format({
                    'bold': True, 'font_size': 16, 'align': 'center', 'valign': 'vcenter',
                    'font_color': '#1e73be', 'font_name': 'Segoe UI'
                })
                header_format = workbook.add_format({
                    'bold': True, 'bg_color': '#1e73be', 'font_color': 'white', 'align': 'center',
                    'valign': 'vcenter', 'border': 1, 'font_size': 11, 'font_name': 'Segoe UI'
                })
                money_format = workbook.add_format({
                    'num_format': '$#,##0.00', 'font_size': 10, 'font_name': 'Segoe UI', 'border': 1, 'align': 'right'
                })
                number_format = workbook.add_format({
                    'num_format': '0', 'font_size': 10, 'font_name': 'Segoe UI', 'border': 1, 'align': 'center'
                })
                text_format = workbook.add_format({
                    'font_size': 10, 'font_name': 'Segoe UI', 'border': 1, 'text_wrap': True
                })

                # Configurar página
                worksheet.set_landscape()
                worksheet.set_paper(1)
                worksheet.set_margins(left=0.5, right=0.5, top=0.5, bottom=0.5)
                worksheet.center_horizontally()

                # Información
                worksheet.merge_range(0, 0, 0, 8, "DULCERÍA LA CEREZA", title_format)
                worksheet.merge_range(1, 0, 1, 8, "LISTA COMPLETA DE PRECIOS", title_format)
                worksheet.merge_range(2, 0, 2, 8, f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}", header_format)
                worksheet.merge_range(3, 0, 3, 8, f"Total de productos: {len(productos_exportar)}", header_format)

                # Ajustar anchos
                column_widths = [15, 40, 18, 15, 15, 15, 15, 15, 18]
                for i, width in enumerate(column_widths):
                    worksheet.set_column(i, i, width)
                
                # Escribir encabezados
                headers = list(df.columns.values)
                for col_num, header in enumerate(headers):
                    worksheet.write(5, col_num, header, header_format)
                
                # Escribir datos
                for row_num, row_data in enumerate(df.values):
                    for col_num, cell_value in enumerate(row_data):
                        if col_num in [3, 4, 5]:
                            worksheet.write(row_num + 6, col_num, cell_value, number_format)
                        elif col_num in [6, 7]:
                            worksheet.write(row_num + 6, col_num, cell_value, money_format)
                        else:
                            worksheet.write(row_num + 6, col_num, cell_value, text_format)
                
                worksheet.freeze_panes(6, 0)
                worksheet.autofilter(5, 0, 5 + len(df), len(df.columns)-1)
                
            self.abrir_archivo(temp_file.name)
            messagebox.showinfo("Éxito", "Lista de precios exportada exitosamente")
            
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo generar el archivo:\n{str(e)}")

    # ===== MÉTODOS DE EXPORTACIÓN MEJORADA =====
    def export_to_excel(self):
        if not self.cart:
            messagebox.showwarning("Aviso", "No hay productos en la cotización")
            return
        cliente = self.cliente_var.get().strip()
        if not cliente:
            messagebox.showwarning("Aviso", "Ingrese el nombre del cliente")
            return

        # Preparar datos
        data = []
        total_general = 0
        for item in self.cart:
            p = item["producto"]
            precio_total = p["precio"] * item["cantidad"]
            total_general += precio_total
            
            data.append({
                "Código": p["codigo"],
                "Descripción": p["descripcion"],
                "Cantidad": item["cantidad"],
                "Precio Unitario": p["precio"],
                "Precio Total": precio_total
            })
            self.sales_history.append({
                "codigo": p["codigo"],
                "descripcion": p["descripcion"],
                "precio": p["precio"],
                "cantidad": item["cantidad"],
                "fecha": datetime.now()
            })

        # Crear DataFrame
        df = pd.DataFrame(data)
        
        # Crear archivo temporal
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
        
        try:
            with pd.ExcelWriter(temp_file.name, engine='xlsxwriter') as writer:
                workbook = writer.book
                worksheet = workbook.add_worksheet('Cotización')
                
                # ===== FORMATOS MEJORADOS =====
                title_format = workbook.add_format({
                    'bold': True, 
                    'font_size': 18, 
                    'align': 'center', 
                    'valign': 'vcenter',
                    'font_color': '#1e73be', 
                    'font_name': 'Segoe UI',
                    'bottom': 2,
                    'bottom_color': '#1e73be'
                })
                
                subtitle_format = workbook.add_format({
                    'bold': True,
                    'font_size': 12,
                    'align': 'center',
                    'valign': 'vcenter',
                    'font_color': '#2c3e50',
                    'font_name': 'Segoe UI'
                })
                
                client_format = workbook.add_format({
                    'bold': True,
                    'font_size': 11,
                    'font_color': '#2c3e50',
                    'font_name': 'Segoe UI'
                })
                
                header_format = workbook.add_format({
                    'bold': True, 
                    'bg_color': '#1e73be', 
                    'font_color': 'white', 
                    'align': 'center',
                    'valign': 'vcenter', 
                    'border': 1, 
                    'font_size': 10, 
                    'font_name': 'Segoe UI',
                    'text_wrap': True
                })
                
                money_format = workbook.add_format({
                    'num_format': '$#,##0.00', 
                    'font_size': 9, 
                    'font_name': 'Segoe UI', 
                    'border': 1, 
                    'align': 'right'
                })
                
                number_format = workbook.add_format({
                    'num_format': '#,##0', 
                    'font_size': 9, 
                    'font_name': 'Segoe UI', 
                    'border': 1, 
                    'align': 'center'
                })
                
                text_format = workbook.add_format({
                    'font_size': 9, 
                    'font_name': 'Segoe UI', 
                    'border': 1, 
                    'text_wrap': True,
                    'valign': 'vcenter'
                })
                
                total_format = workbook.add_format({
                    'bold': True,
                    'font_size': 12,
                    'font_color': '#1e73be',
                    'font_name': 'Segoe UI',
                    'border': 1,
                    'align': 'right'
                })
                
                total_value_format = workbook.add_format({
                    'bold': True,
                    'font_size': 12,
                    'num_format': '$#,##0.00',
                    'font_color': '#1e73be',
                    'font_name': 'Segoe UI',
                    'border': 1,
                    'align': 'right'
                })

                # ===== CONFIGURACIÓN DE PÁGINA =====
                worksheet.set_landscape()
                worksheet.set_paper(9)
                worksheet.set_margins(left=0.5, right=0.3, top=0.5, bottom=0.5)
                worksheet.fit_to_pages(1, 1)
                worksheet.center_horizontally()

                # ===== ENCABEZADO =====
                worksheet.merge_range('A1:E1', 'DULCERÍA LA CEREZA', title_format)
                worksheet.merge_range('A2:E2', 'COTIZACIÓN COMERCIAL', subtitle_format)
                
                worksheet.merge_range('A3:E3', f'Cliente: {cliente.upper()}', client_format)
                worksheet.write('A4', f'Fecha: {datetime.now().strftime("%d/%m/%Y")}', text_format)
                worksheet.write('B4', f'Hora: {datetime.now().strftime("%H:%M")}', text_format)
                
                worksheet.merge_range('A5:E5', '', title_format)

                # ===== TABLA DE PRODUCTOS =====
                headers = ["Código", "Descripción", "Cantidad", "Precio Unitario", "Precio Total"]
                column_widths = [12, 45, 12, 15, 15]
                
                for col_num, header in enumerate(headers):
                    worksheet.write(5, col_num, header, header_format)
                    worksheet.set_column(col_num, col_num, column_widths[col_num])
                
                start_row = 6
                for row_num, row_data in enumerate(df.values):
                    for col_num, cell_value in enumerate(row_data):
                        if col_num == 2:
                            worksheet.write(row_num + start_row, col_num, cell_value, number_format)
                        elif col_num in [3, 4]:
                            worksheet.write(row_num + start_row, col_num, cell_value, money_format)
                        else:
                            worksheet.write(row_num + start_row, col_num, cell_value, text_format)
                
                # ===== TOTALES =====
                total_row = start_row + len(df) + 1
                worksheet.merge_range(total_row, 0, total_row, 3, 'TOTAL GENERAL:', total_format)
                worksheet.write(total_row, 4, total_general, total_value_format)
                
                # ===== PIE DE PÁGINA =====
                footer_row = total_row + 2
                worksheet.merge_range(footer_row, 0, footer_row, 4, 
                                    '** Los precios están sujetos a cambio sin previo aviso **', 
                                    subtitle_format)
                
                worksheet.merge_range(footer_row + 1, 0, footer_row + 1, 4, 
                                    '** Esta cotización tiene validez de 15 días **', 
                                    text_format)
                
                worksheet.set_row(0, 25)
                worksheet.set_row(1, 20)
                worksheet.set_row(5, 25)
                for i in range(len(df)):
                    worksheet.set_row(start_row + i, 20)

            self.abrir_archivo(temp_file.name)
            messagebox.showinfo("Éxito", "Cotización exportada exitosamente")
            
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo generar la cotización:\n{str(e)}")

    # ===== MÉTODOS AUXILIARES =====
    def centrar_ventana(self, ventana, ancho, alto):
        ventana.update_idletasks()
        x = (ventana.winfo_screenwidth() - ancho) // 2
        y = (ventana.winfo_screenheight() - alto) // 2
        ventana.geometry(f"{ancho}x{alto}+{x}+{y}")

    def center_popup(self, win, w, h):
        x = (win.winfo_screenwidth() - w) // 2
        y = (win.winfo_screenheight() - h) // 2
        win.geometry(f"{w}x{h}+{x}+{y}")

    def abrir_archivo(self, path):
        if sys.platform == "win32":
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.call(["open", path])
        else:
            subprocess.call(["xdg-open", path])

    def volver(self):
        if self.conn:
            self.conn.close()
        self.destroy()
        if self.on_return_login:
            self.on_return_login()


if __name__ == "__main__":
    app = PriceCheckerT1()
    app.mainloop()