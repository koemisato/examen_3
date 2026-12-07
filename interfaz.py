import csv
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from indexacion import TablaConsumo


class AplicacionConsumo(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Analisis de Consumo Electrico y Tarificacion - Examen 3")
        self.geometry("1260x760")
        self.minsize(1100, 680)

        self.tabla_base = None
        self.ultima_subtabla = None
        self.ultimo_resultado = None
        self.escenario_a = None
        self.escenario_b = None

        self._construir_ui()
        self._cargar_por_defecto()

    def _construir_ui(self):
        panel_sup = ttk.Frame(self, padding=8)
        panel_sup.pack(fill=tk.X)

        ttk.Button(panel_sup, text="Cargar CSV", command=self._accion_cargar_csv).pack(side=tk.LEFT, padx=4)
        ttk.Button(panel_sup, text="Cargar Ejemplo", command=self._cargar_por_defecto).pack(side=tk.LEFT, padx=4)

        ttk.Label(panel_sup, text="dt (h):").pack(side=tk.LEFT, padx=(14, 2))
        self.var_dt = tk.StringVar(value="1.0")
        ttk.Entry(panel_sup, textvariable=self.var_dt, width=7).pack(side=tk.LEFT)

        ttk.Label(panel_sup, text="Tarifa c (COP/kWh):").pack(side=tk.LEFT, padx=(12, 2))
        self.var_tarifa = tk.StringVar(value="800.0")
        ttk.Entry(panel_sup, textvariable=self.var_tarifa, width=9).pack(side=tk.LEFT)

        ttk.Button(panel_sup, text="Calcular Seleccion", command=self._accion_calcular).pack(side=tk.LEFT, padx=(14, 4))
        ttk.Button(panel_sup, text="Guardar Escenario A", command=lambda: self._guardar_escenario("A")).pack(side=tk.LEFT, padx=4)
        ttk.Button(panel_sup, text="Guardar Escenario B", command=lambda: self._guardar_escenario("B")).pack(side=tk.LEFT, padx=4)
        ttk.Button(panel_sup, text="Comparar A vs B", command=self._accion_comparar).pack(side=tk.LEFT, padx=4)
        ttk.Button(panel_sup, text="Exportar Resumen CSV", command=self._accion_exportar_csv).pack(side=tk.LEFT, padx=4)

        cuerpo = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        cuerpo.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)

        izq = ttk.Frame(cuerpo, padding=6)
        cuerpo.add(izq, weight=1)

        ttk.Label(izq, text="Modo de Indexacion:").pack(anchor=tk.W)
        self.var_modo = tk.StringVar(value="corte")
        modos = [
            ("Corte contiguo [f_ini:f_fin, c_ini:c_fin]", "corte"),
            ("Indices explicito (ej. 0,2,3)", "indices"),
            ("Mascara booleana (umbral W total fila)", "mascara"),
        ]
        for texto, val in modos:
            ttk.Radiobutton(izq, text=texto, variable=self.var_modo, value=val).pack(anchor=tk.W)

        frm_corte = ttk.LabelFrame(izq, text="Parametros de Corte (base 0, fin exclusivo)", padding=6)
        frm_corte.pack(fill=tk.X, pady=6)
        self.var_f_ini = tk.StringVar(value="0")
        self.var_f_fin = tk.StringVar(value="4")
        self.var_c_ini = tk.StringVar(value="0")
        self.var_c_fin = tk.StringVar(value="3")

        ttk.Label(frm_corte, text="Fila ini:").grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(frm_corte, textvariable=self.var_f_ini, width=6).grid(row=0, column=1, padx=4)
        ttk.Label(frm_corte, text="Fila fin:").grid(row=0, column=2, sticky=tk.W)
        ttk.Entry(frm_corte, textvariable=self.var_f_fin, width=6).grid(row=0, column=3, padx=4)
        ttk.Label(frm_corte, text="Col ini:").grid(row=1, column=0, sticky=tk.W, pady=4)
        ttk.Entry(frm_corte, textvariable=self.var_c_ini, width=6).grid(row=1, column=1, padx=4)
        ttk.Label(frm_corte, text="Col fin:").grid(row=1, column=2, sticky=tk.W)
        ttk.Entry(frm_corte, textvariable=self.var_c_fin, width=6).grid(row=1, column=3, padx=4)

        frm_idx = ttk.LabelFrame(izq, text="Indices Explicitos / Mascara Booleana", padding=6)
        frm_idx.pack(fill=tk.X, pady=4)
        ttk.Label(frm_idx, text="Filas (ej. 0,2,3):").pack(anchor=tk.W)
        self.var_filas_idx = tk.StringVar(value="0,2,3")
        ttk.Entry(frm_idx, textvariable=self.var_filas_idx).pack(fill=tk.X, pady=2)

        ttk.Label(frm_idx, text="Columnas (ej. 0,1,2):").pack(anchor=tk.W)
        self.var_cols_idx = tk.StringVar(value="0,1,2")
        ttk.Entry(frm_idx, textvariable=self.var_cols_idx).pack(fill=tk.X, pady=2)

        ttk.Label(frm_idx, text="Umbral mascara (P_fila >= W):").pack(anchor=tk.W)
        self.var_umbral = tk.StringVar(value="300.0")
        ttk.Entry(frm_idx, textvariable=self.var_umbral).pack(fill=tk.X, pady=2)

        ttk.Label(izq, text="Tabla de Potencias (W):").pack(anchor=tk.W, pady=(6, 2))
        self.tree = ttk.Treeview(izq, show="headings", height=10)
        self.tree.pack(fill=tk.BOTH, expand=True)

        der = ttk.Frame(cuerpo, padding=6)
        cuerpo.add(der, weight=2)

        frm_res = ttk.LabelFrame(der, text="Resultados Numericos del Nucleo C++", padding=8)
        frm_res.pack(fill=tk.X)

        self.lbl_energia = ttk.Label(frm_res, text="Energia Total: - kWh", font=("Segoe UI", 10, "bold"))
        self.lbl_energia.pack(anchor=tk.W)
        self.lbl_costo = ttk.Label(frm_res, text="Costo Total: - COP", font=("Segoe UI", 10, "bold"))
        self.lbl_costo.pack(anchor=tk.W)
        self.lbl_detalle = ttk.Label(frm_res, text="Detalle por equipo: -", wraplength=680)
        self.lbl_detalle.pack(anchor=tk.W, pady=(4, 0))
        self.lbl_comp = ttk.Label(frm_res, text="Escenarios: A [sin guardar] | B [sin guardar]", foreground="#1f4e78")
        self.lbl_comp.pack(anchor=tk.W, pady=(4, 0))

        self.fig = Figure(figsize=(7.2, 4.6), dpi=100)
        self.ax_bar = self.fig.add_subplot(211)
        self.ax_line = self.fig.add_subplot(212)
        self.fig.tight_layout(pad=2.4)

        self.canvas = FigureCanvasTkAgg(self.fig, master=der)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, pady=(6, 0))

    def _cargar_por_defecto(self):
        ruta = Path(__file__).resolve().parent / "datos_verificacion.csv"
        if ruta.exists():
            self._cargar_archivo(ruta)

    def _accion_cargar_csv(self):
        ruta = filedialog.askopenfilename(
            title="Seleccionar archivo CSV de potencias",
            filetypes=[("Archivos CSV", "*.csv"), ("Todos los archivos", "*.*")],
        )
        if ruta:
            self._cargar_archivo(ruta)

    def _cargar_archivo(self, ruta):
        try:
            self.tabla_base = TablaConsumo.desde_csv(ruta)
            self.var_f_ini.set("0")
            self.var_f_fin.set(str(self.tabla_base.n_filas))
            self.var_c_ini.set("0")
            self.var_c_fin.set(str(self.tabla_base.n_cols))
            self.var_filas_idx.set(",".join(str(i) for i in range(self.tabla_base.n_filas)))
            self.var_cols_idx.set(",".join(str(j) for j in range(self.tabla_base.n_cols)))
            self._poblar_tabla(self.tabla_base)
            self._accion_calcular()
        except Exception as exc:
            messagebox.showerror("Error al cargar CSV", str(exc))

    def _poblar_tabla(self, tabla):
        self.tree.delete(*self.tree.get_children())
        cols = ["Intervalo"] + tabla.nombres_equipos
        self.tree["columns"] = cols
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=90, anchor=tk.CENTER)
        for i in range(tabla.n_filas):
            fila_vals = [tabla.intervalos[i]] + [f"{v:.1f}" for v in tabla.matriz[i]]
            self.tree.insert("", tk.END, values=fila_vals)

    def _parsear_lista_enteros(self, texto):
        partes = [p.strip() for p in texto.split(",") if p.strip()]
        if not partes:
            raise ValueError("La lista de indices no puede estar vacia.")
        return [int(p) for p in partes]

    def _obtener_subtabla_activa(self):
        if self.tabla_base is None:
            raise ValueError("Primero cargue un archivo CSV.")
        modo = self.var_modo.get()
        if modo == "corte":
            fi = int(self.var_f_ini.get())
            ff = int(self.var_f_fin.get())
            ci = int(self.var_c_ini.get())
            cf = int(self.var_c_fin.get())
            return self.tabla_base.corte(fi, ff, ci, cf)
        if modo == "indices":
            filas = self._parsear_lista_enteros(self.var_filas_idx.get())
            cols = self._parsear_lista_enteros(self.var_cols_idx.get())
            return self.tabla_base.seleccionar_indices(filas, cols)
        umbral = float(self.var_umbral.get())
        cols = self._parsear_lista_enteros(self.var_cols_idx.get())
        mascara = [sum(fila) >= umbral for fila in self.tabla_base.matriz]
        return self.tabla_base.filtrar_mascara(mascara, cols)

    def _accion_calcular(self):
        try:
            dt = float(self.var_dt.get())
            tarifa = float(self.var_tarifa.get())
            subtabla = self._obtener_subtabla_activa()
            res = subtabla.calcular_con_nucleo(dt, tarifa)

            self.ultima_subtabla = subtabla
            self.ultimo_resultado = res
            self._poblar_tabla(subtabla)

            self.lbl_energia.config(text=f"Energia Total: {res['energia_total_kwh']:.4f} kWh")
            self.lbl_costo.config(text=f"Costo Total: {res['costo_cop']:,.2f} COP")
            pares = [
                f"{eq}: {en:.4f} kWh ({en * tarifa:,.2f} COP)"
                for eq, en in zip(res["equipos"], res["energias_equipos_kwh"])
            ]
            self.lbl_detalle.config(text="Detalle por equipo: " + " | ".join(pares))
            self._actualizar_graficas(res)
        except Exception as exc:
            messagebox.showerror("Error de validacion o calculo", str(exc))

    def _actualizar_graficas(self, res):
        self.ax_bar.clear()
        self.ax_line.clear()

        self.ax_bar.bar(res["equipos"], res["energias_equipos_kwh"], color="#2b5c8f")
        self.ax_bar.set_title("Energia Consumida por Equipo (kWh)")
        self.ax_bar.set_ylabel("kWh")
        self.ax_bar.grid(axis="y", linestyle="--", alpha=0.5)

        self.ax_line.plot(res["intervalos"], res["potencia_intervalo_w"], marker="o", color="#d95f02")
        self.ax_line.set_title("Potencia Agregada por Intervalo (W)")
        self.ax_line.set_ylabel("W")
        self.ax_line.set_xlabel("Intervalo")
        self.ax_line.grid(True, linestyle="--", alpha=0.5)

        self.fig.tight_layout(pad=2.2)
        self.canvas.draw()

    def _guardar_escenario(self, etiqueta):
        if self.ultimo_resultado is None:
            messagebox.showwarning("Sin datos", "Primero ejecute un calculo valido.")
            return
        datos = {
            "energia": self.ultimo_resultado["energia_total_kwh"],
            "costo": self.ultimo_resultado["costo_cop"],
            "equipos": list(self.ultimo_resultado["equipos"]),
            "energias": list(self.ultimo_resultado["energias_equipos_kwh"]),
        }
        if etiqueta == "A":
            self.escenario_a = datos
        else:
            self.escenario_b = datos

        txt_a = f"A [{self.escenario_a['energia']:.4f} kWh, {self.escenario_a['costo']:,.2f} COP]" if self.escenario_a else "A [sin guardar]"
        txt_b = f"B [{self.escenario_b['energia']:.4f} kWh, {self.escenario_b['costo']:,.2f} COP]" if self.escenario_b else "B [sin guardar]"
        self.lbl_comp.config(text=f"Escenarios: {txt_a} | {txt_b}")

    def _accion_comparar(self):
        if self.escenario_a is None or self.escenario_b is None:
            messagebox.showwarning("Escenarios incompletos", "Guarde tanto el Escenario A como el Escenario B.")
            return
        de = self.escenario_b["energia"] - self.escenario_a["energia"]
        dc = self.escenario_b["costo"] - self.escenario_a["costo"]
        pct = (de / self.escenario_a["energia"] * 100.0) if self.escenario_a["energia"] > 0 else 0.0
        mensaje = (
            f"Escenario A: {self.escenario_a['energia']:.4f} kWh | {self.escenario_a['costo']:,.2f} COP\n"
            f"Escenario B: {self.escenario_b['energia']:.4f} kWh | {self.escenario_b['costo']:,.2f} COP\n\n"
            f"Diferencia (B - A): {de:+.4f} kWh ({pct:+.2f}%)\n"
            f"Variacion de costo: {dc:+,.2f} COP"
        )
        messagebox.showinfo("Comparacion de Escenarios A vs B", mensaje)

    def _accion_exportar_csv(self):
        if self.ultimo_resultado is None:
            messagebox.showwarning("Sin resultados", "Ejecute un calculo antes de exportar.")
            return
        ruta = filedialog.asksaveasfilename(
            title="Exportar resumen CSV",
            defaultextension=".csv",
            filetypes=[("Archivo CSV", "*.csv")],
        )
        if not ruta:
            return
        tarifa = float(self.var_tarifa.get())
        with open(ruta, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(["Equipo", "Energia_kWh", "Costo_COP"])
            for eq, en in zip(self.ultimo_resultado["equipos"], self.ultimo_resultado["energias_equipos_kwh"]):
                writer.writerow([eq, f"{en:.6f}", f"{en * tarifa:.2f}"])
            writer.writerow(["TOTAL", f"{self.ultimo_resultado['energia_total_kwh']:.6f}", f"{self.ultimo_resultado['costo_cop']:.2f}"])
        messagebox.showinfo("Exportacion exitosa", f"Resumen guardado en:\n{ruta}")