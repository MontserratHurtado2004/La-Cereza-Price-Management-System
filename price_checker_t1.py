import customtkinter as ctk
from tkinter import messagebox, ttk
from PIL import Image, ImageTk
import pandas as pd
from math import ceil
import tempfile
import os
import subprocess
import sys
from datetime import datetime, timedelta
import fdb
import re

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

        # Logo con funcionalidad de refresh
        try:
            img_logo = Image.open("logo.png")
            self.logo_img = ctk.CTkImage(light_image=img_logo, dark_image=img_logo, size=(80, 80))
            self.logo_btn = ctk.CTkButton(top_bar, image=self.logo_img, text="", 
                                        command=self.refresh_system,
                                        fg_color="transparent", hover_color="#0d5aa7",
                                        width=80, height=80)
            self.logo_btn.pack(side="left", padx=(20,10), pady=10)
        except:
            self.logo_btn = ctk.CTkButton(top_bar, text="🔄", font=("Segoe UI", 18, "bold"),
                        text_color="white", command=self.refresh_system,
                        fg_color="transparent", hover_color="#0d5aa7",
                        width=80, height=80)
            self.logo_btn.pack(side="left", padx=(20,10), pady=10)

        ctk.CTkLabel(top_bar, text="Dulcería la Cereza, endulza tu vida.",
                    font=("Segoe UI", 24, "bold"), text_color="white").pack(side="left", padx=(10,20))

        # Botones a la derecha
        buttons_right = ctk.CTkFrame(top_bar, fg_color="transparent")
        buttons_right.pack(side="right", padx=20, pady=10)
        
        # BOTÓN CORTE SEMANAL AGREGADO
        ctk.CTkButton(buttons_right, text="📊 Corte Semanal",
                    fg_color="#27ae60", hover_color="#219a52",
                    command=self.abrir_corte_semanal,
                    font=("Segoe UI", 12, "bold")).pack(side="right", padx=5)
        
        ctk.CTkButton(buttons_right, text="📋 Lista de precios",
                    fg_color="#0d5aa7", hover_color="#0b4a8a",
                    command=self.abrir_lista_precios,
                    font=("Segoe UI", 12, "bold")).pack(side="right", padx=5)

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
                             placeholder_text="Descripción o código", 
                             height=40, font=("Segoe UI", 12))
        entry.grid(row=0, column=0, sticky="ew", pady=5)
        entry.bind("<Return>", lambda e: self.do_search())
        entry.bind("<KeyRelease>", self.on_search_key_release)

        self.search_mode = ctk.StringVar(value="descripcion")
        modes = [("Descripción","descripcion"), ("Código","codigo")]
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
        top_cotizacion_frame.grid_columnconfigure(3, weight=0)  # COLUMNA PARA BOLOS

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

        # CHECKBOX BOLOS - ¡AQUÍ ESTÁ EL BOTÓN DE BOLOS!
        self.bolos_enabled = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(top_cotizacion_frame, text="🎁 Hacer bolos", variable=self.bolos_enabled, 
                       command=self.bolos_trigger, font=("Segoe UI", 11, "bold"),
                       text_color="white", fg_color="#3498db", hover_color="#2980b9").grid(row=0, column=3, padx=10, pady=10)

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
        bottom_frame = ctk.CTkFrame(right, fg_color="#ecf0f1", height=100)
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

    def refresh_system(self):
        """Refresca todo el sistema como si se hubiera reiniciado sesión"""
        print("🔄 Refrescando sistema...")
        
        # Mostrar mensaje de carga
        loading_window = ctk.CTkToplevel(self)
        loading_window.title("Actualizando")
        loading_window.geometry("300x150")
        self.centrar_ventana(loading_window, 300, 150)
        loading_window.transient(self)
        loading_window.grab_set()
        
        ctk.CTkLabel(loading_window, text="🔄 Actualizando precios...", 
                    font=("Segoe UI", 14, "bold")).pack(pady=20)
        
        progress = ctk.CTkProgressBar(loading_window, width=250)
        progress.pack(pady=10)
        progress.set(0)
        
        # Actualizar en segundo plano
        def actualizar():
            try:
                # Cerrar conexión anterior si existe
                if self.conn:
                    self.conn.close()
                
                progress.set(0.3)
                
                # Reconectar a la base de datos
                self.connect_to_db()
                progress.set(0.6)
                
                # Recargar productos
                self.fake_db = self.load_real_db()
                progress.set(0.9)
                
                # Limpiar búsqueda y carrito
                self.search_var.set("")
                self.cart.clear()
                self.refresh_cart()
                
                # Limpiar resultados de búsqueda
                for widget in self.results_frame.winfo_children():
                    widget.destroy()
                
                progress.set(1.0)
                
                loading_window.destroy()
                messagebox.showinfo("✅ Actualizado", "Sistema refrescado exitosamente.\nPrecios actualizados.")
                
            except Exception as e:
                loading_window.destroy()
                messagebox.showerror("❌ Error", f"No se pudo actualizar el sistema:\n{str(e)}")
        
        # Ejecutar actualización después de un breve delay
        self.after(100, actualizar)

    # ===== FUNCIÓN CORTE SEMANAL AGREGADA =====
    def abrir_corte_semanal(self):
        """Abre la ventana de corte semanal"""
        corte_window = ctk.CTkToplevel(self)
        corte_window.title("Corte Semanal - Dulcería La Cereza")
        corte_window.geometry("1000x700")
        self.centrar_ventana(corte_window, 1000, 700)
        corte_window.grab_set()
        corte_window.transient(self)
        
        # Configurar grid principal
        corte_window.grid_columnconfigure(0, weight=1)
        corte_window.grid_rowconfigure(1, weight=1)

        # Header
        header_frame = ctk.CTkFrame(corte_window, fg_color="#27ae60", height=80, corner_radius=0)
        header_frame.grid(row=0, column=0, sticky="ew", padx=0, pady=0)
        header_frame.grid_propagate(False)
        
        ctk.CTkLabel(header_frame, text="📊 CORTE SEMANAL", 
                    font=("Segoe UI", 20, "bold"), text_color="white").pack(expand=True)

        # Controles
        controls_frame = ctk.CTkFrame(corte_window, fg_color="white", corner_radius=12)
        controls_frame.grid(row=1, column=0, sticky="nsew", padx=25, pady=25)
        controls_frame.grid_columnconfigure(0, weight=1)
        controls_frame.grid_rowconfigure(1, weight=1)

        # Controles superiores
        top_controls = ctk.CTkFrame(controls_frame, fg_color="transparent")
        top_controls.grid(row=0, column=0, sticky="ew", padx=20, pady=20)
        top_controls.grid_columnconfigure(0, weight=1)
        top_controls.grid_columnconfigure(1, weight=0)

        # Fecha inicial
        ctk.CTkLabel(top_controls, text="Fecha inicial:", 
                    font=("Segoe UI", 13, "bold"), text_color="#27ae60").grid(row=0, column=0, padx=15, pady=12, sticky="w")
        
        # Fecha actual como default
        fecha_actual = datetime.now().strftime("%Y-%m-%d")
        self.fecha_inicio_var = ctk.StringVar(value=fecha_actual)
        fecha_inicio_entry = ctk.CTkEntry(top_controls, textvariable=self.fecha_inicio_var,
                                        placeholder_text="YYYY-MM-DD", 
                                        width=150,
                                        height=40,
                                        font=("Segoe UI", 12))
        fecha_inicio_entry.grid(row=0, column=1, padx=15, pady=12)

        # Fecha final
        ctk.CTkLabel(top_controls, text="Fecha final:", 
                    font=("Segoe UI", 13, "bold"), text_color="#27ae60").grid(row=1, column=0, padx=15, pady=12, sticky="w")
        
        # Fecha actual como default para fin también
        self.fecha_fin_var = ctk.StringVar(value=fecha_actual)
        fecha_fin_entry = ctk.CTkEntry(top_controls, textvariable=self.fecha_fin_var,
                                    placeholder_text="YYYY-MM-DD", 
                                    width=150,
                                    height=40,
                                    font=("Segoe UI", 12))
        fecha_fin_entry.grid(row=1, column=1, padx=15, pady=12)

        # Botón generar corte
        ctk.CTkButton(top_controls, text="📈 GENERAR CORTE", 
                     command=self.generar_corte_semanal,
                     width=160, height=40,
                     font=("Segoe UI", 12, "bold"),
                     fg_color="#27ae60", hover_color="#219a52").grid(row=1, column=2, padx=15, pady=12)

        # Frame para resultados
        results_frame = ctk.CTkFrame(controls_frame, fg_color="transparent")
        results_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 20))
        results_frame.grid_rowconfigure(0, weight=1)
        results_frame.grid_columnconfigure(0, weight=1)

        # Texto informativo
        info_text = ctk.CTkTextbox(results_frame, font=("Segoe UI", 12), wrap="word")
        info_text.grid(row=0, column=0, sticky="nsew")
        
        info_content = """
📊 CORTE SEMANAL - DULCERÍA LA CEREZA

Esta funcionalidad genera un reporte de ventas con la siguiente estructura:

• Cantidad vendida
• Clave del producto  
• Descripción del producto
• Precio de la bolsa
• Tipo de impuesto (1, 2, 3)

Para generar el corte:
1. Seleccione la fecha de inicio y fin
2. Haga clic en "GENERAR CORTE"
3. El sistema generará un reporte Excel

El Excel contendrá 3 hojas separadas:
- IEPS (Impuesto 3 - 8%): Top 500 productos más vendidos
- IVA (Impuesto 2 - 16%): Top 250 productos más vendidos  
- Sin Impuesto (Impuesto 1)
        """
        info_text.insert("1.0", info_content)
        info_text.configure(state="disabled")

        # Botones de acción
        action_frame = ctk.CTkFrame(corte_window, fg_color="transparent")
        action_frame.grid(row=2, column=0, sticky="ew", padx=25, pady=25)
        
        ctk.CTkButton(action_frame, text="❌ CERRAR", 
                     command=corte_window.destroy,
                     font=("Segoe UI", 13, "bold"), 
                     width=120, height=45,
                     corner_radius=8,
                     fg_color="#95a5a6", hover_color="#7f8c8d").pack(side="right", padx=15)

    def generar_corte_semanal(self):
        """Genera el corte semanal y exporta a Excel CON LA ESTRUCTURA EXACTA REQUERIDA"""
        fecha_inicio = self.fecha_inicio_var.get().strip()
        fecha_fin = self.fecha_fin_var.get().strip()
        
        if not fecha_inicio or not fecha_fin:
            messagebox.showwarning("Advertencia", "Por favor ingrese ambas fechas (inicio y fin)")
            return
        
        try:
            # Validar formato de fechas
            fecha_inicio_dt = datetime.strptime(fecha_inicio, "%Y-%m-%d")
            fecha_fin_dt = datetime.strptime(fecha_fin, "%Y-%m-%d")
            
            if fecha_fin_dt < fecha_inicio_dt:
                messagebox.showwarning("Advertencia", "La fecha final no puede ser anterior a la fecha inicial")
                return
            
            # Mostrar ventana de progreso
            progress_window = ctk.CTkToplevel(self)
            progress_window.title("Generando Corte Semanal")
            progress_window.geometry("400x200")
            self.centrar_ventana(progress_window, 400, 200)
            progress_window.transient(self)
            progress_window.grab_set()
            
            ctk.CTkLabel(progress_window, text="🔄 Generando corte semanal...", 
                        font=("Segoe UI", 14, "bold")).pack(pady=20)
            
            progress_bar = ctk.CTkProgressBar(progress_window, width=300)
            progress_bar.pack(pady=10)
            progress_bar.set(0)
            
            ctk.CTkLabel(progress_window, text="Consultando base de datos...", 
                        font=("Segoe UI", 11)).pack(pady=5)
            
            def ejecutar_corte():
                try:
                    progress_bar.set(0.2)
                    
                    # CONSULTA SIMPLIFICADA Y DIRECTA PARA OBTENER LOS DATOS EXACTOS
                    query_final = """
                    SELECT 
                        SUM(MINVE01.CANT) as CANTIDAD,
                        MINVE01.CVE_ART as CLAVE,
                        MAX(INVE01.DESCR) as DESCRIPCION,
                        MAX(MINVE01.PRECIO) as PRECIO_BOLSA,
                        MAX(INVE01.CVE_ESQIMPU) as TIPO_IMPUESTO
                    FROM MINVE01
                    INNER JOIN INVE01 ON MINVE01.CVE_ART = INVE01.CVE_ART
                    WHERE MINVE01.REFER IN (
                        SELECT CVE_DOC FROM FACTF01 
                        WHERE FECHA_DOC BETWEEN ? AND ? 
                        AND CVE_VEND <> '08'
                        AND STATUS <> 'C'
                        UNION
                        SELECT CVE_DOC FROM FACTV01 
                        WHERE FECHA_DOC BETWEEN ? AND ? 
                        AND CVE_VEND <> '08'
                        AND STATUS <> 'C'
                    )
                    GROUP BY MINVE01.CVE_ART
                    ORDER BY SUM(MINVE01.CANT) DESC
                    """
                    
                    cur = self.conn.cursor()
                    cur.execute(query_final, (fecha_inicio, fecha_fin, fecha_inicio, fecha_fin))
                    datos_finales = cur.fetchall()
                    columnas_finales = [d[0] for d in cur.description]
                    
                    progress_bar.set(0.8)
                    
                    if not datos_finales:
                        progress_window.destroy()
                        messagebox.showinfo("Sin datos", "No se encontraron ventas en el período seleccionado")
                        return
                    
                    print(f"📦 TOTAL PRODUCTOS ENCONTRADOS: {len(datos_finales)}")
                    
                    # Crear archivo Excel con la estructura EXACTA requerida
                    self.crear_excel_corte_estructura_exacta(
                        datos_finales, 
                        columnas_finales,
                        fecha_inicio, 
                        fecha_fin
                    )
                    
                    progress_bar.set(1.0)
                    progress_window.destroy()
                    
                    messagebox.showinfo("✅ Éxito", 
                                      f"Corte semanal generado exitosamente\n"
                                      f"Período: {fecha_inicio} a {fecha_fin}\n"
                                      f"Productos encontrados: {len(datos_finales)}")
                    
                except Exception as e:
                    progress_window.destroy()
                    messagebox.showerror("❌ Error", f"Error al generar el corte:\n{str(e)}")
                    print(f"Error detallado: {str(e)}")
                    import traceback
                    traceback.print_exc()
            
            # Ejecutar en segundo plano
            self.after(100, ejecutar_corte)
            
        except ValueError:
            messagebox.showerror("Error", "Formato de fecha inválido. Use YYYY-MM-DD")

    def crear_excel_corte_estructura_exacta(self, datos_finales, columnas_finales, fecha_inicio, fecha_fin):
        """Crea el archivo Excel con la estructura EXACTA requerida - 3 HOJAS SEPARADAS"""
        try:
            # Crear archivo temporal
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
            
            with pd.ExcelWriter(temp_file.name, engine='xlsxwriter') as writer:
                workbook = writer.book
                
                # ===== FORMATOS =====
                header_format = workbook.add_format({
                    'bold': True, 'bg_color': '#27ae60', 'font_color': 'white', 'align': 'center',
                    'valign': 'vcenter', 'border': 1, 'font_size': 11, 'font_name': 'Segoe UI'
                })
                
                money_format = workbook.add_format({
                    'num_format': '$#,##0.00', 'font_size': 10, 'font_name': 'Segoe UI', 'border': 1, 'align': 'right'
                })
                
                number_format = workbook.add_format({
                    'num_format': '#,##0', 'font_size': 10, 'font_name': 'Segoe UI', 'border': 1, 'align': 'center'
                })
                
                text_format = workbook.add_format({
                    'font_size': 10, 'font_name': 'Segoe UI', 'border': 1, 'text_wrap': True, 'valign': 'vcenter'
                })

                # ===== SEPARAR DATOS POR TIPO DE IMPUESTO =====
                datos_impuesto1 = [row for row in datos_finales if row[4] == 1]
                datos_impuesto2 = [row for row in datos_finales if row[4] == 2]
                datos_impuesto3 = [row for row in datos_finales if row[4] == 3]
                
                print(f"📊 PRODUCTOS POR TIPO DE IMPUESTO:")
                print(f"  - Impuesto 1 (Sin Impuesto): {len(datos_impuesto1)} productos")
                print(f"  - Impuesto 2 (IVA 16%): {len(datos_impuesto2)} productos") 
                print(f"  - Impuesto 3 (IEPS 8%): {len(datos_impuesto3)} productos")
                print(f"  - TOTAL: {len(datos_impuesto1) + len(datos_impuesto2) + len(datos_impuesto3)} productos")

                # ===== HOJA 1: IEPS (Impuesto 3 - 8%) - TOP 500 =====
                if datos_impuesto3:
                    worksheet_ieps = workbook.add_worksheet('IEPS')
                    
                    # ENCABEZADOS PARA IEPS - EMPIEZA DIRECTAMENTE CON LA TABLA
                    headers_ieps = [
                        'CANTIDAD', 'CLAVE', 'DESCRIPCION', 'PRECIO_BOLSA', 
                        'IMPUESTO_TOTAL', 'MITAD_CANTIDAD', 'IMPUESTO_MITAD'
                    ]
                    
                    # Escribir encabezados en la primera fila
                    for col_num, header in enumerate(headers_ieps):
                        worksheet_ieps.write(0, col_num, header, header_format)
                    
                    # **CORRECCIÓN DEFINITIVA: VERIFICAR QUE SOLO SE TOMEN 500**
                    # 1. Ordenar por CANTIDAD (columna 0) de mayor a menor
                    datos_ordenados_cantidad = sorted(datos_impuesto3, key=lambda x: x[0], reverse=True)
                    print(f"📈 IEPS - Producto más vendido: {datos_ordenados_cantidad[0][0]} unidades - {datos_ordenados_cantidad[0][1]}")
                    
                    # 2. **VERIFICAR Y LIMITAR EXACTAMENTE a 500 productos**
                    if len(datos_ordenados_cantidad) > 500:
                        datos_top_500 = datos_ordenados_cantidad[:500]
                        print(f"⚠️  IEPS: LIMITADO a 500 productos (de {len(datos_ordenados_cantidad)} encontrados)")
                    else:
                        datos_top_500 = datos_ordenados_cantidad
                        print(f"📈 IEPS: {len(datos_top_500)} productos (menos de 500 encontrados)")
                    
                    # 3. Ordenar A-Z por CLAVE (columna 1) SOLO los 500 seleccionados
                    datos_ieps_ordenados = sorted(datos_top_500, key=lambda x: x[1])
                    
                    print(f"📊 IEPS FINAL: {len(datos_ieps_ordenados)} productos en Excel")
                    
                    # Escribir datos con cálculos para IEPS (8%) - ¡CORREGIDO!
                    total_impuesto_ieps = 0
                    total_impuesto_mitad_ieps = 0
                    
                    for row_num, row_data in enumerate(datos_ieps_ordenados):
                        cantidad = row_data[0]
                        precio_bolsa = float(row_data[3]) if row_data[3] else 0
                        
                        # ===== ¡CÁLCULO CORRECTO! =====
                        total_venta = precio_bolsa * cantidad
                        impuesto_total = total_venta * 0.08  # ✅ 8% DEL TOTAL
                        mitad_cantidad = cantidad / 2
                        total_mitad = precio_bolsa * mitad_cantidad
                        impuesto_mitad = total_mitad * 0.08  # ✅ 8% DE LA MITAD
                        
                        total_impuesto_ieps += impuesto_total
                        total_impuesto_mitad_ieps += impuesto_mitad
                        
                        # Columna 1: CANTIDAD
                        worksheet_ieps.write(row_num + 1, 0, cantidad, number_format)
                        # Columna 2: CLAVE  
                        worksheet_ieps.write(row_num + 1, 1, row_data[1], text_format)
                        # Columna 3: DESCRIPCION
                        worksheet_ieps.write(row_num + 1, 2, row_data[2], text_format)
                        # Columna 4: PRECIO_BOLSA
                        worksheet_ieps.write(row_num + 1, 3, precio_bolsa, money_format)
                        # Columna 5: IMPUESTO_TOTAL
                        worksheet_ieps.write(row_num + 1, 4, impuesto_total, money_format)
                        # Columna 6: MITAD_CANTIDAD
                        worksheet_ieps.write(row_num + 1, 5, mitad_cantidad, number_format)
                        # Columna 7: IMPUESTO_MITAD
                        worksheet_ieps.write(row_num + 1, 6, impuesto_mitad, money_format)
                    
                    # Ajustar anchos de columnas para IEPS
                    column_widths_ieps = [12, 15, 50, 15, 15, 15, 15]
                    for i, width in enumerate(column_widths_ieps):
                        worksheet_ieps.set_column(i, i, width)
                    
                    # Agregar totales para IEPS
                    if datos_ieps_ordenados:
                        total_row = len(datos_ieps_ordenados) + 1
                        worksheet_ieps.write(total_row, 0, 'TOTAL', header_format)
                        worksheet_ieps.write(total_row, 4, total_impuesto_ieps, money_format)
                        worksheet_ieps.write(total_row, 6, total_impuesto_mitad_ieps, money_format)
                    
                    print(f"💰 IEPS - Total impuesto: ${total_impuesto_ieps:,.2f}")
                    print(f"💰 IEPS - Total mitad: ${total_impuesto_mitad_ieps:,.2f}")
                    
                    # Configurar página IEPS
                    worksheet_ieps.set_landscape()
                    worksheet_ieps.set_margins(left=0.5, right=0.5, top=0.5, bottom=0.5)
                    worksheet_ieps.freeze_panes(1, 0)

                # ===== HOJA 2: IVA (Impuesto 2 - 16%) - TOP 250 =====
                if datos_impuesto2:
                    worksheet_iva = workbook.add_worksheet('IVA')
                    
                    # ENCABEZADOS PARA IVA - EMPIEZA DIRECTAMENTE CON LA TABLA
                    headers_iva = [
                        'CANTIDAD', 'CLAVE', 'DESCRIPCION', 'PRECIO_BOLSA', 
                        'IMPUESTO_TOTAL', 'MITAD_CANTIDAD', 'IMPUESTO_MITAD'
                    ]
                    
                    # Escribir encabezados en la primera fila
                    for col_num, header in enumerate(headers_iva):
                        worksheet_iva.write(0, col_num, header, header_format)
                    
                    # **CORRECCIÓN DEFINITIVA: VERIFICAR QUE SOLO SE TOMEN 250**
                    # 1. Ordenar por CANTIDAD (columna 0) de mayor a menor
                    datos_ordenados_cantidad = sorted(datos_impuesto2, key=lambda x: x[0], reverse=True)
                    print(f"📈 IVA - Producto más vendido: {datos_ordenados_cantidad[0][0]} unidades - {datos_ordenados_cantidad[0][1]}")
                    
                    # 2. **VERIFICAR Y LIMITAR EXACTAMENTE a 250 productos**
                    if len(datos_ordenados_cantidad) > 250:
                        datos_top_250 = datos_ordenados_cantidad[:250]
                        print(f"⚠️  IVA: LIMITADO a 250 productos (de {len(datos_ordenados_cantidad)} encontrados)")
                    else:
                        datos_top_250 = datos_ordenados_cantidad
                        print(f"📈 IVA: {len(datos_top_250)} productos (menos de 250 encontrados)")
                    
                    # 3. Ordenar A-Z por CLAVE (columna 1) SOLO los 250 seleccionados
                    datos_iva_ordenados = sorted(datos_top_250, key=lambda x: x[1])
                    
                    print(f"📊 IVA FINAL: {len(datos_iva_ordenados)} productos en Excel")
                    
                    # Escribir datos con cálculos para IVA (16%) - ¡CORREGIDO!
                    total_impuesto_iva = 0
                    total_impuesto_mitad_iva = 0
                    
                    for row_num, row_data in enumerate(datos_iva_ordenados):
                        cantidad = row_data[0]
                        precio_bolsa = float(row_data[3]) if row_data[3] else 0
                        
                        # ===== ¡CÁLCULO CORRECTO! =====
                        total_venta = precio_bolsa * cantidad
                        impuesto_total = total_venta * 0.16  # ✅ 16% DEL TOTAL
                        mitad_cantidad = cantidad / 2
                        total_mitad = precio_bolsa * mitad_cantidad
                        impuesto_mitad = total_mitad * 0.16  # ✅ 16% DE LA MITAD
                        
                        total_impuesto_iva += impuesto_total
                        total_impuesto_mitad_iva += impuesto_mitad
                        
                        # Columna 1: CANTIDAD
                        worksheet_iva.write(row_num + 1, 0, cantidad, number_format)
                        # Columna 2: CLAVE  
                        worksheet_iva.write(row_num + 1, 1, row_data[1], text_format)
                        # Columna 3: DESCRIPCION
                        worksheet_iva.write(row_num + 1, 2, row_data[2], text_format)
                        # Columna 4: PRECIO_BOLSA
                        worksheet_iva.write(row_num + 1, 3, precio_bolsa, money_format)
                        # Columna 5: IMPUESTO_TOTAL
                        worksheet_iva.write(row_num + 1, 4, impuesto_total, money_format)
                        # Columna 6: MITAD_CANTIDAD
                        worksheet_iva.write(row_num + 1, 5, mitad_cantidad, number_format)
                        # Columna 7: IMPUESTO_MITAD
                        worksheet_iva.write(row_num + 1, 6, impuesto_mitad, money_format)
                    
                    # Ajustar anchos de columnas para IVA
                    column_widths_iva = [12, 15, 50, 15, 15, 15, 15]
                    for i, width in enumerate(column_widths_iva):
                        worksheet_iva.set_column(i, i, width)
                    
                    # Agregar totales para IVA
                    if datos_iva_ordenados:
                        total_row = len(datos_iva_ordenados) + 1
                        worksheet_iva.write(total_row, 0, 'TOTAL', header_format)
                        worksheet_iva.write(total_row, 4, total_impuesto_iva, money_format)
                        worksheet_iva.write(total_row, 6, total_impuesto_mitad_iva, money_format)
                    
                    print(f"💰 IVA - Total impuesto: ${total_impuesto_iva:,.2f}")
                    print(f"💰 IVA - Total mitad: ${total_impuesto_mitad_iva:,.2f}")
                    
                    # Configurar página IVA
                    worksheet_iva.set_landscape()
                    worksheet_iva.set_margins(left=0.5, right=0.5, top=0.5, bottom=0.5)
                    worksheet_iva.freeze_panes(1, 0)

                # ===== HOJA 3: SIN IMPUESTO (Impuesto 1) =====
                if datos_impuesto1:
                    worksheet_sin_impuesto = workbook.add_worksheet('Sin Impuesto')
                    
                    # ENCABEZADOS PARA SIN IMPUESTO - EMPIEZA DIRECTAMENTE CON LA TABLA
                    headers_sin_impuesto = [
                        'CANTIDAD', 'CLAVE', 'DESCRIPCION', 'PRECIO_BOLSA'
                    ]
                    
                    # Escribir encabezados en la primera fila
                    for col_num, header in enumerate(headers_sin_impuesto):
                        worksheet_sin_impuesto.write(0, col_num, header, header_format)
                    
                    # CORRECCIÓN: Ordenar A-Z por CLAVE (columna 1) - TODOS los productos
                    datos_sin_impuesto_ordenados = sorted(datos_impuesto1, key=lambda x: x[1])
                    
                    print(f"📊 Sin Impuesto: {len(datos_sin_impuesto_ordenados)} productos en Excel")
                    
                    # Escribir datos para Sin Impuesto
                    for row_num, row_data in enumerate(datos_sin_impuesto_ordenados):
                        # Columna 1: CANTIDAD
                        worksheet_sin_impuesto.write(row_num + 1, 0, row_data[0], number_format)
                        # Columna 2: CLAVE  
                        worksheet_sin_impuesto.write(row_num + 1, 1, row_data[1], text_format)
                        # Columna 3: DESCRIPCION
                        worksheet_sin_impuesto.write(row_num + 1, 2, row_data[2], text_format)
                        # Columna 4: PRECIO_BOLSA
                        worksheet_sin_impuesto.write(row_num + 1, 3, float(row_data[3]) if row_data[3] else 0, money_format)
                    
                    # Ajustar anchos de columnas para Sin Impuesto
                    column_widths_sin = [12, 15, 50, 15]
                    for i, width in enumerate(column_widths_sin):
                        worksheet_sin_impuesto.set_column(i, i, width)
                    
                    # Configurar página Sin Impuesto
                    worksheet_sin_impuesto.set_landscape()
                    worksheet_sin_impuesto.set_margins(left=0.5, right=0.5, top=0.5, bottom=0.5)
                    worksheet_sin_impuesto.freeze_panes(1, 0)
                
                print("✅ Excel generado con estructura corregida")
                print("=" * 50)
                
            # Abrir el archivo
            self.abrir_archivo(temp_file.name)
            
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo generar el archivo Excel:\n{str(e)}")
            print(f"Error detallado en Excel: {str(e)}")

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
            
            # CONSULTA MODIFICADA para incluir CVE_ART
            query = """
            SELECT 
                i.CVE_ART as CLAVE,
                COALESCE(c.CVE_ALTER, i.CVE_ART) as CODIGO,
                i.DESCR as DESCRIPCION, 
                i.LIN_PROD as LINEA,
                COALESCE(p.PRECIO, 0) as PRECIO,
                COALESCE(c.CVE_ALTER, i.CVE_ART) as CODIGO_BARRAS,
                i.CVE_ESQIMPU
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
        """Carga los productos desde la base de datos real - PRECIO UNITARIO Y POR CAJA"""
        real_db = []
        for p in self.df_products:
            precio_base = p.get("PRECIO", 0.0)
            
            # Aplicar impuestos y descuento al precio unitario
            precio_final = self.apply_taxes_and_discount(precio_base, p.get("CVE_ESQIMPU", 1))
            
            # Extraer información de empaque del formato "10/20" (bolsas_por_caja/piezas_por_bolsa)
            descripcion = p.get("DESCRIPCION", "")
            bolsas_por_caja = 1
            piezas_por_bolsa = 1
            
            # Buscar patrones como "10/20" (bolsas_por_caja/piezas_por_bolsa)
            patron = r'(\d+)/(\d+)'
            coincidencias = re.findall(patron, descripcion)
            if coincidencias:
                ultimo = coincidencias[-1]
                bolsas_por_caja = int(ultimo[0])  # Primer número - bolsas por caja
                piezas_por_bolsa = int(ultimo[1])  # Segundo número - piezas por bolsa
            
            # ✅ CORRECCIÓN: Precio por caja = precio unitario × bolsas_por_caja (NO piezas)
            precio_por_caja = precio_final * bolsas_por_caja
            
            # Para bolos se usa piezas_por_bolsa, pero eso es aparte
            piezas_por_caja = bolsas_por_caja * piezas_por_bolsa
            precio_por_bolsa = precio_final * piezas_por_bolsa
            
            producto = {
                "clave": p.get("CLAVE", ""),  # CVE_ART
                "codigo": p.get("CODIGO", ""),  # Código para búsqueda
                "descripcion": p.get("DESCRIPCION", ""),
                "precio": precio_final,  # Precio unitario (por pieza)
                "precio_base": precio_base,    # Precio base (sin impuestos/descuento)
                "precio_bolsa": precio_por_bolsa,  # Precio por bolsa
                "precio_caja": precio_por_caja,  # ✅ CORREGIDO: Precio por caja (solo bolsas)
                "bolsas_por_caja": bolsas_por_caja,
                "piezas_por_bolsa": piezas_por_bolsa,
                "piezas_por_caja": piezas_por_caja,
                "linea": p.get("LINEA", ""),
                "codigo_barras": p.get("CODIGO_BARRAS", p.get("CODIGO", "")),
                "cve_esqimpu": p.get("CVE_ESQIMPU", 1)
            }
            real_db.append(producto)
        
        print(f"✅ Base de datos local cargada con {len(real_db)} productos")
        return real_db

    def apply_taxes_and_discount(self, precio_base, cve_esqimpu):
        """Aplica impuestos y descuento según el esquema de impuestos"""
        # Aplicar impuesto según el esquema
        if cve_esqimpu == 1:
            precio_con_impuesto = precio_base  # Sin impuesto
        elif cve_esqimpu == 2:
            precio_con_impuesto = precio_base * 1.16  # 16% de impuesto
        elif cve_esqimpu == 3:
            precio_con_impuesto = precio_base * 1.08  # 8% de impuesto
        else:
            precio_con_impuesto = precio_base  # Por defecto, sin impuesto
        
        # Aplicar descuento general del 2%
        precio_final = precio_con_impuesto * 0.98
        
        return round(precio_final, 2)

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
        """Busca producto por código de barras - VERSIÓN MEJORADA"""
        barcode = barcode.strip()
        
        # 1. Buscar en diccionario de códigos de barras (códigos diferentes)
        if barcode in self.barcodes_dict:
            product_code = self.barcodes_dict[barcode]
            return next((p for p in self.fake_db if p["codigo"] == product_code), None)
        
        # 2. Buscar directamente en productos por código de barras
        producto_directo = next((p for p in self.fake_db if p.get("codigo_barras", "") == barcode), None)
        if producto_directo:
            return producto_directo
        
        # 3. Buscar por código normal (por si el código escaneado es igual a la clave del producto)
        return next((p for p in self.fake_db if p["codigo"] == barcode), None)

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
        """Agrega una fila de resultado QUE OCUPE TODO EL ANCHO DISPONIBLE"""
        frame = ctk.CTkFrame(self.results_frame, fg_color="white", height=65)  # Aumenté la altura para mostrar la clave
        frame.pack(fill="x", padx=0, pady=1)  # Sin padding horizontal para ocupar todo el ancho
        frame.pack_propagate(False)
        
        # Configurar grid para OCUPAR TODO EL ANCHO
        frame.grid_columnconfigure(0, weight=3)  # Descripción (más ancho)
        frame.grid_columnconfigure(1, weight=1)  # Precios
        frame.grid_columnconfigure(2, weight=0)  # Botón (ancho fijo)
        
        # Descripción del producto - OCUPA TODO EL ANCHO DISPONIBLE
        desc_text = f'{product["descripcion"]}'
        desc_label = ctk.CTkLabel(frame, text=desc_text, anchor="w", 
                                font=("Segoe UI", 11), text_color="#2c3e50")
        desc_label.grid(row=0, column=0, padx=10, pady=(5, 0), sticky="w")
        
        # ✅ CORREGIDO: Mostrar la CLAVE (CVE_ART) en color más oscuro para mejor visibilidad
        clave_text = f'Clave: {product["clave"]}'
        clave_label = ctk.CTkLabel(frame, text=clave_text, anchor="w", 
                                 font=("Segoe UI", 9, "bold"), text_color="#2c3e50")  # Más oscuro
        clave_label.grid(row=1, column=0, padx=10, pady=(0, 5), sticky="w")
        
        # Frame para precios
        precios_frame = ctk.CTkFrame(frame, fg_color="transparent")
        precios_frame.grid(row=0, column=1, padx=5, pady=5, sticky="e", rowspan=2)
        
        # Precio unitario
        precio_label = ctk.CTkLabel(precios_frame, text=f'${product["precio"]:.2f}', 
                                  font=("Segoe UI", 10), text_color="#1e73be")
        precio_label.pack(anchor="e")
        
        # ✅ CORREGIDO: Precio por caja - solo bolsas_por_caja
        precio_caja_label = ctk.CTkLabel(precios_frame, text=f'Caja: ${product["precio_caja"]:.2f}', 
                                       font=("Segoe UI", 9), text_color="#27ae60")
        precio_caja_label.pack(anchor="e")
        
        # Botón + para agregar manualmente
        add_btn = ctk.CTkButton(frame, text="+", width=40, height=35,
                              command=lambda p=product: self.add_product_by_click(p),
                              font=("Segoe UI", 14, "bold"),
                              fg_color="#27ae60", hover_color="#219a52",
                              corner_radius=6)
        add_btn.grid(row=0, column=2, padx=10, pady=5, rowspan=2)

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
            
            # Precio unitario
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
        
        # Scroll automático al final del carrito
        self.after(100, self.scroll_to_bottom)

    def scroll_to_bottom(self):
        """Hace scroll automático al final del carrito"""
        canvas = self.items_frame._parent_canvas
        canvas.yview_moveto(1.0)

    def remove_item(self, item):
        self.cart.remove(item)
        self.refresh_cart()

    def clear_cart(self):
        self.cart.clear()
        self.refresh_cart()
        self.cliente_var.set("")
        self.bolos_enabled.set(False)  # Limpiar también el checkbox de bolos

    # ===== MÉTODOS DE BOLOS - FUNCIONALIDAD DEL SEGUNDO CÓDIGO =====
    def bolos_trigger(self):
        if self.bolos_enabled.get():
            self.open_bolos_dialog()

    def open_bolos_dialog(self):
        win = ctk.CTkToplevel(self)
        win.title("Configuración de Bolos")
        win.geometry("400x300")
        self.centrar_ventana(win, 400, 300)
        win.grab_set()
        win.transient(self)

        # Frame principal
        main_frame = ctk.CTkFrame(win, fg_color="white")
        main_frame.pack(fill="both", expand=True, padx=30, pady=20)

        ctk.CTkLabel(main_frame, text="🎁 CONFIGURACIÓN DE BOLOS", 
                    font=("Segoe UI", 16, "bold"), text_color="#1e73be").pack(pady=10)

        ctk.CTkLabel(main_frame, text="Cantidad de bolos:").pack(pady=5)
        bolos_var = ctk.IntVar(value=self.bolos_cantidad)
        entry_bolos = ctk.CTkEntry(main_frame, textvariable=bolos_var, width=200, height=35)
        entry_bolos.pack(pady=5)
        entry_bolos.focus()

        ctk.CTkLabel(main_frame, text="Piezas por bolo:").pack(pady=5)
        piezas_var = ctk.IntVar(value=self.bolos_piezas)
        entry_piezas = ctk.CTkEntry(main_frame, textvariable=piezas_var, width=200, height=35)
        entry_piezas.pack(pady=9)

        def aplicar():
            self.bolos_cantidad = bolos_var.get()
            self.bolos_piezas = piezas_var.get()
            for item in self.cart:
                producto = item["producto"]
                # ✅ Los bolos SÍ usan piezas_por_bolsa para calcular la cantidad necesaria
                item["cantidad"] = ceil(self.bolos_cantidad * self.bolos_piezas / producto["piezas_por_bolsa"])
            self.refresh_cart()
            win.destroy()

        ctk.CTkButton(main_frame, text="🎯 CALCULAR BOLOS", command=aplicar,
                     fg_color="#27ae60", hover_color="#219a52",
                     font=("Segoe UI", 12, "bold"), width=200, height=40).pack(pady=20)

        win.bind("<Return>", lambda e: aplicar())

    # ===== MÉTODOS DE LISTA DE PRECIOS SIMPLIFICADA =====
    def abrir_lista_precios(self):
        """Abre ventana para lista de precios simplificada"""
        win = ctk.CTkToplevel(self)
        win.title("Lista de Precios - Dulcería La Cereza")
        win.geometry("1000x700")
        self.center_popup(win, 1000, 700)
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

        # Controles de búsqueda
        controls_frame = ctk.CTkFrame(win, fg_color="white", corner_radius=12)
        controls_frame.grid(row=1, column=0, sticky="nsew", padx=25, pady=25)
        controls_frame.grid_columnconfigure(0, weight=1)
        controls_frame.grid_rowconfigure(1, weight=1)

        # Controles superiores
        top_controls = ctk.CTkFrame(controls_frame, fg_color="transparent")
        top_controls.grid(row=0, column=0, sticky="ew", padx=20, pady=20)
        top_controls.grid_columnconfigure(0, weight=1)

        # Campo de búsqueda
        ctk.CTkLabel(top_controls, text="Buscar:", 
                    font=("Segoe UI", 13, "bold"), text_color="#1e73be").grid(row=0, column=0, padx=15, pady=12, sticky="w")
        
        self.lista_search_var = ctk.StringVar()
        search_entry = ctk.CTkEntry(top_controls, textvariable=self.lista_search_var,
                                placeholder_text="Buscar por descripción o código...", 
                                width=400,
                                height=40,
                                font=("Segoe UI", 12))
        search_entry.grid(row=0, column=1, padx=15, pady=12, sticky="ew")
        search_entry.bind("<KeyRelease>", lambda e: self.filtrar_lista_precios())

        # Botón mostrar todo
        ctk.CTkButton(top_controls, text="🔄 MOSTRAR TODO", 
                     command=self.mostrar_todo_lista_precios,
                     width=160, height=40,
                     font=("Segoe UI", 12, "bold"),
                     fg_color="#0d5aa7", hover_color="#0b4a8a").grid(row=0, column=2, padx=15, pady=12)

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

        # ✅ MODIFICACIÓN: Agregar columna CLAVE
        columns = ("Clave", "Línea", "Descripción", "Precio Unitario", "Precio Caja")
        
        self.lista_tree['columns'] = columns

        # Formatear columnas
        self.lista_tree.column("#0", width=0, stretch=False)
        self.lista_tree.column("Clave", anchor="w", width=100)
        self.lista_tree.column("Línea", anchor="w", width=120)
        self.lista_tree.column("Descripción", anchor="w", width=400)
        self.lista_tree.column("Precio Unitario", anchor="e", width=120)
        self.lista_tree.column("Precio Caja", anchor="e", width=120)

        # ✅ MODIFICACIÓN: Crear headings con CLAVE
        self.lista_tree.heading("#0", text="", anchor="w")
        self.lista_tree.heading("Clave", text="Clave", anchor="center")
        self.lista_tree.heading("Línea", text="Línea", anchor="center")
        self.lista_tree.heading("Descripción", text="Descripción", anchor="center")
        self.lista_tree.heading("Precio Unitario", text="Precio Unitario", anchor="center")
        self.lista_tree.heading("Precio Caja", text="Precio Caja", anchor="center")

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
        search_text = self.lista_search_var.get().strip().lower()

        # Limpiar tabla
        for item in self.lista_tree.get_children():
            self.lista_tree.delete(item)

        if not search_text:
            productos_filtrados = self.fake_db
        else:
            productos_filtrados = [
                p for p in self.fake_db 
                if (search_text in p["codigo"].lower() or 
                    search_text in p["descripcion"].lower() or
                    search_text in p.get("codigo_barras", "").lower())
            ]

        # ✅ MODIFICACIÓN: Insertar datos con CLAVE
        for producto in productos_filtrados:
            self.lista_tree.insert("", "end", values=(
                producto["clave"],  # CLAVE del producto (CVE_ART)
                producto["linea"],
                producto["descripcion"],
                f"${producto['precio']:.2f}",
                f"${producto['precio_caja']:.2f}"  # ✅ CORREGIDO: Precio por caja correcto
            ))

    def mostrar_todo_lista_precios(self):
        """Muestra todos los productos"""
        self.lista_search_var.set("")
        self.filtrar_lista_precios()

    def exportar_lista_precios_excel(self):
        """Exporta la lista de precios a Excel simplificada"""
        items = self.lista_tree.get_children()
        productos_exportar = []
        
        for item in items:
            valores = self.lista_tree.item(item, "values")
            if valores:
                # ✅ MODIFICACIÓN: Buscar por clave
                clave = valores[0]
                producto = next((p for p in self.fake_db if p["clave"] == clave), None)
                if producto:
                    productos_exportar.append(producto)
        
        if not productos_exportar:
            messagebox.showwarning("Advertencia", "No hay productos para exportar")
            return

        # ✅ MODIFICACIÓN: Crear DataFrame con CLAVE
        df = pd.DataFrame([{
            "Clave": p["clave"],
            "Línea": p["linea"],
            "Descripción": p["descripcion"],
            "Precio Unitario": p["precio"],
            "Precio Caja": p["precio_caja"]  # ✅ CORREGIDO: Precio por caja correcto
        } for p in productos_exportar])
        
        df = df.sort_values(["Línea", "Descripción"])
        
        # Crear archivo temporal
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
        
        try:
            with pd.ExcelWriter(temp_file.name, engine='xlsxwriter') as writer:
                # Escribir directamente los datos sin filas de título
                df.to_excel(writer, sheet_name="Lista de Precios", index=False, startrow=0)
                
                workbook = writer.book
                worksheet = writer.sheets["Lista de Precios"]
                
                # Formatos MEJORADOS
                header_format = workbook.add_format({
                    'bold': True, 'bg_color': '#1e73be', 'font_color': 'white', 'align': 'center',
                    'valign': 'vcenter', 'border': 1, 'font_size': 12, 'font_name': 'Segoe UI'
                })
                money_format = workbook.add_format({
                    'num_format': '$#,##0.00', 'font_size': 11, 'font_name': 'Segoe UI', 'border': 1, 'align': 'right'
                })
                text_format = workbook.add_format({
                    'font_size': 11, 'font_name': 'Segoe UI', 'border': 1, 'text_wrap': True
                })

                # Configurar página
                worksheet.set_landscape()
                worksheet.set_paper(1)
                worksheet.set_margins(left=0.5, right=0.5, top=0.5, bottom=0.5)
                worksheet.center_horizontally()

                # Ajustar anchos
                column_widths = [15, 15, 50, 15, 15]  # Agregado ancho para Clave
                for i, width in enumerate(column_widths):
                    worksheet.set_column(i, i, width)
                
                # Escribir encabezados en la primera fila
                headers = list(df.columns.values)
                for col_num, header in enumerate(headers):
                    worksheet.write(0, col_num, header, header_format)
                
                # Escribir datos
                for row_num, row_data in enumerate(df.values):
                    for col_num, cell_value in enumerate(row_data):
                        if col_num in [3, 4]:  # Precio Unitario, Precio Caja
                            worksheet.write(row_num + 1, col_num, cell_value, money_format)
                        else:
                            worksheet.write(row_num + 1, col_num, cell_value, text_format)
                
                worksheet.freeze_panes(1, 0)
                worksheet.autofilter(0, 0, 0 + len(df), len(df.columns)-1)
                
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
            
            # Calcular cajas y bolsas basado en la cantidad de piezas
            cantidad_piezas = item["cantidad"]
            piezas_por_bolsa = p["piezas_por_bolsa"]
            bolsas_por_caja = p["bolsas_por_caja"]
            
            # Calcular bolsas necesarias (redondeando hacia arriba)
            bolsas_necesarias = ceil(cantidad_piezas / piezas_por_bolsa)
            
            # Calcular cajas completas y bolsas sueltas
            cajas = bolsas_necesarias // bolsas_por_caja
            bolsas = bolsas_necesarias % bolsas_por_caja
            
            # Texto para mostrar
            if cajas > 0 and bolsas > 0:
                info_empaque = f"{cajas} caja(s), {bolsas} bolsa(s)"
            elif cajas > 0:
                info_empaque = f"{cajas} caja(s)"
            else:
                info_empaque = f"{bolsas} bolsa(s)"
            
            # Calcular precio total según la cantidad en piezas
            precio_total = p["precio"] * cantidad_piezas
            total_general += precio_total
            
            data.append({
                "Descripción": p["descripcion"],
                "Cajas": cajas,
                "Bolsas": bolsas,
                "Piezas Totales": cantidad_piezas,
                "Precio Unitario": p["precio"],
                "Precio Total": precio_total,
                "Info Empaque": info_empaque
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
                    'bold': True, 'font_size': 18, 'align': 'center', 'valign': 'vcenter',
                    'font_color': '#1e73be', 'font_name': 'Segoe UI'
                })
                
                subtitle_format = workbook.add_format({
                    'bold': True, 'font_size': 14, 'align': 'center', 'valign': 'vcenter',
                    'font_color': '#2c3e50', 'font_name': 'Segoe UI'
                })
                
                client_format = workbook.add_format({
                    'bold': True, 'font_size': 12, 'font_color': '#2c3e50', 'font_name': 'Segoe UI'
                })
                
                header_format = workbook.add_format({
                    'bold': True, 'bg_color': '#1e73be', 'font_color': 'white', 'align': 'center',
                    'valign': 'vcenter', 'border': 1, 'font_size': 11, 'font_name': 'Segoe UI'
                })
                
                money_format = workbook.add_format({
                    'num_format': '$#,##0.00', 'font_size': 10, 'font_name': 'Segoe UI', 'border': 1, 'align': 'right'
                })
                
                number_format = workbook.add_format({
                    'num_format': '#,##0', 'font_size': 10, 'font_name': 'Segoe UI', 'border': 1, 'align': 'center'
                })
                
                text_format = workbook.add_format({
                    'font_size': 10, 'font_name': 'Segoe UI', 'border': 1, 'text_wrap': True, 'valign': 'vcenter'
                })
                
                total_format = workbook.add_format({
                    'bold': True, 'font_size': 12, 'font_color': '#1e73be', 'font_name': 'Segoe UI',
                    'border': 1, 'align': 'right'
                })
                
                total_value_format = workbook.add_format({
                    'bold': True, 'font_size': 12, 'num_format': '$#,##0.00', 'font_color': '#1e73be',
                    'font_name': 'Segoe UI', 'border': 1, 'align': 'right'
                })

                # Configurar página
                worksheet.set_landscape()
                worksheet.set_paper(9)
                worksheet.set_margins(left=0.5, right=0.3, top=0.5, bottom=0.5)
                worksheet.fit_to_pages(1, 1)
                worksheet.center_horizontally()

                # Encabezado MEJORADO
                worksheet.merge_range('A1:G1', 'DULCERÍA LA CEREZA', title_format)
                worksheet.merge_range('A2:G2', 'COTIZACIÓN OFICIAL', subtitle_format)
                worksheet.merge_range('A3:G3', f'Cliente: {cliente.upper()}', client_format)
                
                # Información de fecha y bolos
                worksheet.write('A4', f'Fecha: {datetime.now().strftime("%d/%m/%Y")}', text_format)
                worksheet.write('C4', f'Hora: {datetime.now().strftime("%H:%M")}', text_format)
                
                # SOLUCIÓN: Verificar si bolos está habilitado sin causar error
                bolos_habilitado = False
                try:
                    bolos_habilitado = self.bolos_enabled.get()
                except:
                    bolos_habilitado = False
                
                if bolos_habilitado:
                    worksheet.merge_range('A5:G5', 
                                        f'CONFIGURACIÓN DE BOLOS: {self.bolos_cantidad} bolos × {self.bolos_piezas} piezas = {self.bolos_cantidad * self.bolos_piezas} piezas totales', 
                                        subtitle_format)

                # Tabla de productos
                headers = ["Descripción", "Cajas", "Bolsas", "Piezas Totales", "Precio Unitario", "Precio Total", "Info Empaque"]
                column_widths = [35, 8, 8, 12, 12, 12, 25]
                
                # Escribir encabezados
                start_row = 6
                for col_num, (header, width) in enumerate(zip(headers, column_widths)):
                    worksheet.write(start_row, col_num, header, header_format)
                    worksheet.set_column(col_num, col_num, width)
                
                # Escribir datos
                for row_num, row_data in enumerate(df.values):
                    for col_num, cell_value in enumerate(row_data):
                        if col_num in [1, 2, 3]:  # Cajas, Bolsas, Piezas Totales
                            worksheet.write(row_num + start_row + 1, col_num, cell_value, number_format)
                        elif col_num in [4, 5]:  # Precio Unitario, Precio Total
                            worksheet.write(row_num + start_row + 1, col_num, cell_value, money_format)
                        else:
                            worksheet.write(row_num + start_row + 1, col_num, cell_value, text_format)
                
                # Totales
                total_row = start_row + len(df) + 2
                worksheet.merge_range(total_row, 0, total_row, 4, 'TOTAL GENERAL:', total_format)
                worksheet.write(total_row, 5, total_general, total_value_format)

                # ===== AGREGAR PRECIO POR BOLO =====
                if bolos_habilitado and self.bolos_cantidad > 0:
                    precio_por_bolo = total_general / self.bolos_cantidad
                    bolo_row = total_row + 1
                    worksheet.merge_range(bolo_row, 0, bolo_row, 4, 'PRECIO POR BOLO:', total_format)
                    worksheet.write(bolo_row, 5, precio_por_bolo, total_value_format)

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