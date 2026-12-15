import tkinter as tk

from tkinter import ttk, messagebox
from dataclasses import replace, dataclass
from pathlib import Path
from time import perf_counter

from src.configuracion import Configuracion
from src.secuencial import EjecutorSecuencial
from src.multiproceso import EjecutorMultiproceso
from src.resultados import AcumuladorResultados
from src.experimentos import RegistroExperimentos


@dataclass
class RegistroEjecucion:
    """Conserva los datos de una ejecucion."""

    modo: str
    config: Configuracion
    resultados: AcumuladorResultados
    segundos: float
    estado: str


class AplicacionGUI:
    """Interfaz grafica de la simulacion urbana."""

    INTERVALO_MS = 10
    INTERVALO_VISUAL = 0.10
    BLOQUE_SECUENCIAL = 500

    def __init__(self, ventana, archivo_json):

        self.ventana = ventana
        self.archivo_json = Path(archivo_json)

        self.config_original = Configuracion.cargar_json(
            self.archivo_json
        )

        self.ejecutor = None
        self.config_actual = None
        self.modo_actual = None

        self.ultima_secuencial = None
        self.ultima_paralela = None
        self.experimentos = RegistroExperimentos()

        self.ejecutando = False
        self.cerrando = False
        self.ultimo_refresco = 0.0

        self.campos = {}
        self.entradas = []
        self.indicadores = {}

        self.ventana.title(
            "UPS - Simulacion de distribucion urbana"
        )

        self.ventana.geometry("1100x850")
        self.ventana.minsize(900, 720)
        self.ventana.configure(bg="#f1f5f9")

        self.ventana.protocol(
            "WM_DELETE_WINDOW",
            self.cerrar_ventana
        )

        self.configurar_estilos()
        self.construir_interfaz()
        self.restaurar_parametros()

    def configurar_estilos(self):

        estilo = ttk.Style()

        estilo.theme_use("clam")

        estilo.configure(
            "TFrame",
            background="#f1f5f9"
        )

        estilo.configure(
            "TLabelframe",
            background="#f1f5f9",
            padding=8
        )

        estilo.configure(
            "TLabelframe.Label",
            font=("Segoe UI", 10, "bold"),
            foreground="#17365d",
            background="#f1f5f9"
        )

        estilo.configure(
            "TLabel",
            font=("Segoe UI", 10),
            background="#f1f5f9"
        )

        estilo.configure(
            "TButton",
            font=("Segoe UI", 10),
            padding=7
        )

        estilo.configure(
            "Treeview",
            font=("Segoe UI", 10),
            rowheight=25
        )

        estilo.configure(
            "Treeview.Heading",
            font=("Segoe UI", 10, "bold")
        )

        estilo.configure(
            "Simulacion.Horizontal.TProgressbar",
            background="#16a34a",
            troughcolor="#dbeafe",
            thickness=15
        )

    def construir_interfaz(self):

        encabezado = tk.Frame(
            self.ventana,
            bg="#17365d",
            padx=18,
            pady=12
        )

        encabezado.pack(fill="x")

        tk.Label(
            encabezado,
            text="UNIVERSIDAD POLITECNICA SALESIANA",
            font=("Segoe UI", 13, "bold"),
            bg="#17365d",
            fg="white"
        ).pack()

        tk.Label(
            encabezado,
            text="SIMULACION DE DISTRIBUCION URBANA",
            font=("Segoe UI", 19, "bold"),
            bg="#17365d",
            fg="white"
        ).pack()

        tk.Label(
            encabezado,
            text=(
                "Computacion Paralela | Practica 04 | "
                "Irar Nankamai - Noe Ayavaca"
            ),
            font=("Segoe UI", 10),
            bg="#17365d",
            fg="#dbeafe"
        ).pack()

        # Contenedor desplazable para pantallas pequenas.
        exterior = ttk.Frame(self.ventana)
        exterior.pack(fill="both", expand=True)

        canvas = tk.Canvas(
            exterior,
            bg="#f1f5f9",
            highlightthickness=0
        )

        barra = ttk.Scrollbar(
            exterior,
            orient="vertical",
            command=canvas.yview
        )

        canvas.configure(
            yscrollcommand=barra.set
        )

        barra.pack(side="right", fill="y")

        canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        contenido = ttk.Frame(
            canvas,
            padding=10
        )

        ventana_canvas = canvas.create_window(
            (0, 0),
            window=contenido,
            anchor="nw"
        )

        contenido.bind(
            "<Configure>",
            lambda evento: canvas.configure(
                scrollregion=canvas.bbox("all")
            )
        )

        canvas.bind(
            "<Configure>",
            lambda evento: canvas.itemconfigure(
                ventana_canvas,
                width=evento.width
            )
        )

        self.crear_configuracion(contenido)
        self.crear_botones(contenido)
        self.crear_progreso(contenido)
        self.crear_indicadores(contenido)
        self.crear_tabla_rutas(contenido)
        self.crear_comparacion(contenido)
        self.crear_registro(contenido)

    def crear_configuracion(self, padre):

        marco = ttk.LabelFrame(
            padre,
            text="1. Configuracion de la simulacion"
        )

        marco.pack(
            fill="x",
            pady=4
        )

        parametros = [
            ("dias", "Numero de jornadas"),
            ("semilla_base", "Semilla base"),
            ("trabajadores", "Trabajadores"),
            ("tamano_lote", "Tamano del lote"),
            (
                "probabilidad_incidente",
                "Probabilidad de incidente (0 a 1)"
            ),
            (
                "demora_incidente_minutos",
                "Demora por incidente (min)"
            )
        ]

        for indice, (clave, etiqueta) in enumerate(
            parametros
        ):

            fila = indice // 3
            columna = indice % 3

            grupo = ttk.Frame(marco)

            grupo.grid(
                row=fila,
                column=columna,
                padx=8,
                pady=5,
                sticky="ew"
            )

            marco.columnconfigure(
                columna,
                weight=1
            )

            ttk.Label(
                grupo,
                text=etiqueta
            ).pack(anchor="w")

            variable = tk.StringVar()

            entrada = ttk.Entry(
                grupo,
                textvariable=variable,
                width=25
            )

            entrada.pack(fill="x")

            self.campos[clave] = variable
            self.entradas.append(entrada)

        self.texto_config_fija = ttk.Label(
            marco,
            text=""
        )

        self.texto_config_fija.grid(
            row=2,
            column=0,
            columnspan=3,
            sticky="w",
            padx=8,
            pady=5
        )

    def crear_botones(self, padre):

        marco = ttk.Frame(padre)

        marco.pack(
            fill="x",
            pady=4
        )

        self.boton_secuencial = ttk.Button(
            marco,
            text="Ejecutar secuencial",
            command=lambda: self.iniciar(
                "secuencial"
            )
        )

        self.boton_paralelo = ttk.Button(
            marco,
            text="Ejecutar multiproceso",
            command=lambda: self.iniciar(
                "multiproceso"
            )
        )

        self.boton_cancelar = ttk.Button(
            marco,
            text="Cancelar",
            command=self.cancelar,
            state="disabled"
        )

        self.boton_restaurar = ttk.Button(
            marco,
            text="Restaurar parametros",
            command=self.restaurar_parametros
        )

        for boton in (
            self.boton_secuencial,
            self.boton_paralelo,
            self.boton_cancelar,
            self.boton_restaurar
        ):

            boton.pack(
                side="left",
                fill="x",
                expand=True,
                padx=3
            )

    def crear_progreso(self, padre):

        marco = ttk.LabelFrame(
            padre,
            text="2. Estado y progreso"
        )

        marco.pack(fill="x", pady=4)

        self.estado_var = tk.StringVar(
            value="Estado: Pendiente"
        )

        self.detalle_var = tk.StringVar(
            value="Seleccione un modo de ejecucion."
        )

        self.tiempo_var = tk.StringVar(
            value="Tiempo: 0.000000 s"
        )

        self.progreso_var = tk.DoubleVar(
            value=0
        )

        ttk.Label(
            marco,
            textvariable=self.estado_var,
            font=("Segoe UI", 11, "bold")
        ).pack(anchor="w")

        self.barra_progreso = ttk.Progressbar(
            marco,
            maximum=100,
            variable=self.progreso_var,
            style=(
                "Simulacion.Horizontal.TProgressbar"
            )
        )

        self.barra_progreso.pack(
            fill="x",
            pady=5
        )

        ttk.Label(
            marco,
            textvariable=self.detalle_var
        ).pack(anchor="w")

        ttk.Label(
            marco,
            textvariable=self.tiempo_var
        ).pack(anchor="w")

    def crear_indicadores(self, padre):

        marco = ttk.LabelFrame(
            padre,
            text="3. Indicadores empresariales"
        )

        marco.pack(fill="x", pady=4)

        elementos = [
            (
                "entregas_puntuales_pct",
                "Entregas puntuales"
            ),
            (
                "jornadas_puntuales_pct",
                "Jornadas completamente puntuales"
            ),
            (
                "retraso_promedio_minutos",
                "Retraso promedio por entrega"
            ),
            (
                "costo_promedio_diario_usd",
                "Costo promedio diario"
            )
        ]

        for indice, (clave, etiqueta) in enumerate(
            elementos
        ):

            tarjeta = tk.Frame(
                marco,
                bg="white",
                padx=10,
                pady=8,
                highlightthickness=1,
                highlightbackground="#cbd5e1"
            )

            tarjeta.grid(
                row=indice // 2,
                column=indice % 2,
                sticky="ew",
                padx=4,
                pady=4
            )

            marco.columnconfigure(
                indice % 2,
                weight=1
            )

            tk.Label(
                tarjeta,
                text=etiqueta,
                bg="white",
                fg="#475569",
                font=("Segoe UI", 10)
            ).pack(anchor="w")

            variable = tk.StringVar(
                value="Sin datos"
            )

            tk.Label(
                tarjeta,
                textvariable=variable,
                bg="white",
                fg="#17365d",
                font=("Segoe UI", 18, "bold")
            ).pack(anchor="w")

            self.indicadores[clave] = variable

        self.totales_var = tk.StringVar(
            value="Entregas procesadas: 0"
        )

        ttk.Label(
            marco,
            textvariable=self.totales_var
        ).grid(
            row=2,
            column=0,
            columnspan=2,
            sticky="w",
            pady=4
        )

        self.meta_label = tk.Label(
            marco,
            text="Meta empresarial: Sin evaluar",
            font=("Segoe UI", 11, "bold"),
            bg="#f1f5f9",
            fg="#475569"
        )

        self.meta_label.grid(
            row=3,
            column=0,
            columnspan=2,
            sticky="w",
            pady=4
        )

    def crear_tabla_rutas(self, padre):

        marco = ttk.LabelFrame(
            padre,
            text="4. Resultados por vehiculo"
        )

        marco.pack(fill="x", pady=4)

        columnas = (
            "vehiculo",
            "puntuales",
            "tardias",
            "porcentaje"
        )

        self.tabla_rutas = ttk.Treeview(
            marco,
            columns=columnas,
            show="headings",
            height=2
        )

        encabezados = (
            "Vehiculo",
            "Entregas puntuales",
            "Entregas tardias",
            "Puntualidad (%)"
        )

        for columna, titulo in zip(
            columnas,
            encabezados
        ):

            self.tabla_rutas.heading(
                columna,
                text=titulo
            )

            self.tabla_rutas.column(
                columna,
                anchor="center",
                width=160
            )

        self.tabla_rutas.pack(fill="x")

    def crear_comparacion(self, padre):

        marco = ttk.LabelFrame(
            padre,
            text="5. Comparacion de rendimiento"
        )

        marco.pack(fill="x", pady=4)

        columnas = (
            "modo",
            "trabajadores",
            "jornadas",
            "tiempo",
            "rendimiento",
            "estado"
        )

        self.tabla_comparacion = ttk.Treeview(
            marco,
            columns=columnas,
            show="headings",
            height=2
        )

        encabezados = (
            "Modo",
            "Trabajadores",
            "Jornadas",
            "Tiempo (s)",
            "Jornadas/s",
            "Estado"
        )

        for columna, titulo in zip(
            columnas,
            encabezados
        ):

            self.tabla_comparacion.heading(
                columna,
                text=titulo
            )

            self.tabla_comparacion.column(
                columna,
                width=125,
                anchor="center"
            )

        self.tabla_comparacion.pack(fill="x")

        self.comparacion_var = tk.StringVar(
            value=(
                "Ejecute ambos modos con parametros "
                "equivalentes para comparar."
            )
        )

        ttk.Label(
            marco,
            textvariable=self.comparacion_var,
            wraplength=850
        ).pack(anchor="w", pady=5)

    def crear_registro(self, padre):

        marco = ttk.LabelFrame(
            padre,
            text="6. Registro de ejecucion"
        )

        marco.pack(fill="both", pady=4)

        self.registro = tk.Text(
            marco,
            height=5,
            font=("Consolas", 9),
            bg="#172033",
            fg="#e2e8f0",
            state="disabled"
        )

        self.registro.pack(
            fill="both",
            expand=True
        )

    def escribir_registro(self, mensaje):

        self.registro.configure(
            state="normal"
        )

        self.registro.insert(
            "end",
            mensaje + "\n"
        )

        self.registro.see("end")

        self.registro.configure(
            state="disabled"
        )

        print(mensaje, flush=True)

    def restaurar_parametros(self):

        if self.ejecutando:
            return

        config = self.config_original

        for clave, variable in self.campos.items():

            variable.set(
                str(getattr(config, clave))
            )

        self.texto_config_fija.configure(
            text=(
                f"Vehiculos: {config.total_vehiculos} | "
                f"Entregas por jornada: "
                f"{config.entregas_por_jornada} | "
                f"Costo base: ${config.costo_base_diario} | "
                f"Meta: "
                f"{config.meta_jornadas_puntuales:.0%}"
            )
        )

    def leer_configuracion(self, modo):

        valores = {}

        campos_enteros = (
            "dias",
            "semilla_base",
            "tamano_lote",
            "demora_incidente_minutos"
        )

        for clave in campos_enteros:

            try:

                valores[clave] = int(
                    self.campos[clave].get().strip()
                )

            except ValueError:

                raise ValueError(
                    f"{clave}: ingrese un numero entero."
                )

        if modo == "multiproceso":

            try:

                valores["trabajadores"] = int(
                    self.campos[
                        "trabajadores"
                    ].get().strip()
                )

            except ValueError:

                raise ValueError(
                    "Trabajadores: ingrese un entero."
                )

        else:

            # No aplica al modo secuencial.
            valores["trabajadores"] = (
                self.config_original.trabajadores
            )

        try:

            valores["probabilidad_incidente"] = float(
                self.campos[
                    "probabilidad_incidente"
                ].get().strip()
            )

        except ValueError:

            raise ValueError(
                "Probabilidad: ingrese un numero "
                "entre 0 y 1."
            )

        # Reutiliza las validaciones de Configuracion.
        return replace(
            self.config_original,
            **valores
        )

    def bloquear_controles(self, activo):

        estado = (
            "disabled" if activo else "normal"
        )

        for entrada in self.entradas:

            entrada.configure(state=estado)

        self.boton_secuencial.configure(
            state=estado
        )

        self.boton_paralelo.configure(
            state=estado
        )

        self.boton_restaurar.configure(
            state=estado
        )

        self.boton_cancelar.configure(
            state="normal" if activo else "disabled"
        )

    
    def iniciar(self, modo):

        if self.ejecutando or self.cerrando:
            return

        try:
            config = self.leer_configuracion(modo)

        except (ValueError, TypeError) as error:

            messagebox.showerror(
                "Configuracion invalida",
                str(error),
                parent=self.ventana
            )

            return

        # Registrar el entorno antes de iniciar el cronometro.
        try:
            self.experimentos.guardar_entorno(self)

        except OSError as error:

            messagebox.showerror(
                "Error de registro experimental",
                str(error),
                parent=self.ventana
            )

            return

        self.config_actual = config
        self.modo_actual = modo

        if modo == "secuencial":

            self.ejecutor = EjecutorSecuencial(
                config
            )

        else:

            self.ejecutor = EjecutorMultiproceso(
                config
            )

        self.ejecutando = True

        self.bloquear_controles(True)

        self.progreso_var.set(0)
        self.ultimo_refresco = 0.0

        self.escribir_registro(
            f"Inicio: {modo} | "
            f"Jornadas: {config.dias} | "
            f"Semilla: {config.semilla_base} | "
            f"Lote: {config.tamano_lote}"
        )

        try:
            self.ejecutor.iniciar()

        except Exception as error:

            self.manejar_error(error)
            return

        self.actualizar_pantalla()

        self.ventana.after(
            self.INTERVALO_MS,
            self.procesar
        )


    def procesar(self):

        if not self.ejecutando:
            return

        try:

            if self.modo_actual == "secuencial":

                # Bloques cortos: devuelve el control a Tk.
                self.ejecutor.avanzar(
                    self.BLOQUE_SECUENCIAL
                )

            else:

                # Envia tareas y recupera resultados.
                self.ejecutor.avanzar()

        except Exception as error:

            self.manejar_error(error)
            return

        if self.ejecutor.estado in (
            "completa",
            "cancelada",
            "fallida"
        ):

            self.finalizar_ejecucion()
            return

        ahora = perf_counter()

        if (
            ahora - self.ultimo_refresco
            >= self.INTERVALO_VISUAL
        ):

            self.actualizar_pantalla()

            self.ultimo_refresco = ahora

        self.ventana.after(
            self.INTERVALO_MS,
            self.procesar
        )

    def actualizar_pantalla(self):

        ejecutor = self.ejecutor
        config = self.config_actual

        resultado = ejecutor.resultados

        indicadores = resultado.indicadores()

        trabajadores = (
            config.trabajadores
            if self.modo_actual == "multiproceso"
            else "No aplica"
        )

        self.estado_var.set(
            f"Estado: {ejecutor.estado.upper()}"
        )

        self.progreso_var.set(
            ejecutor.progreso
        )

        self.detalle_var.set(
            f"{resultado.dias_completados:,} / "
            f"{config.dias:,} jornadas | "
            f"{ejecutor.progreso:.2f}% | "
            f"Modo: {self.modo_actual} | "
            f"Trabajadores: {trabajadores} | "
            f"Lote: {config.tamano_lote} | "
            f"Semilla: {config.semilla_base}"
        )

        self.tiempo_var.set(
            f"Tiempo: {ejecutor.segundos:.6f} s"
        )

        formatos = {
            "entregas_puntuales_pct": "{:.4f} %",
            "jornadas_puntuales_pct": "{:.4f} %",
            "retraso_promedio_minutos": "{:.4f} min",
            "costo_promedio_diario_usd": "${:.4f}"
        }

        for clave, variable in self.indicadores.items():

            valor = indicadores[clave]

            variable.set(
                "Sin datos"
                if valor is None
                else formatos[clave].format(valor)
            )

        self.totales_var.set(
            f"Entregas: {resultado.total_entregas:,} | "
            f"Puntuales: "
            f"{resultado.entregas_puntuales:,} | "
            f"Tardias: "
            f"{resultado.entregas_tardias:,} | "
            f"Jornadas puntuales: "
            f"{resultado.jornadas_puntuales:,}"
        )

        cumple = resultado.cumple_meta(
            config.meta_jornadas_puntuales,
            config.dias,
            ejecutor.estado
        )

        meta = (
            f"Meta empresarial "
            f"({config.meta_jornadas_puntuales:.0%}): "
        )

        if cumple is None:

            texto = meta + "Sin evaluar"
            color = "#475569"

        elif cumple:

            texto = meta + "SI CUMPLE"
            color = "#15803d"

        else:

            texto = meta + "NO CUMPLE"
            color = "#b91c1c"

        self.meta_label.configure(
            text=texto,
            fg=color
        )

        for elemento in self.tabla_rutas.get_children():

            self.tabla_rutas.delete(elemento)

        for ruta in config.rutas:

            nombre = ruta.vehiculo_id

            datos = indicadores["rutas"].get(nombre)

            if datos is None:

                valores = (
                    nombre,
                    0,
                    0,
                    "Sin datos"
                )

            else:

                valores = (
                    nombre,
                    datos["puntuales"],
                    datos["tardias"],
                    f"{datos['puntualidad_pct']:.4f}"
                )

            self.tabla_rutas.insert(
                "",
                "end",
                values=valores
            )

    def cancelar(self):

        if not self.ejecutando:
            return

        self.ejecutor.cancelar()

        self.boton_cancelar.configure(
            state="disabled"
        )

        self.escribir_registro(
            "Cancelacion cooperativa solicitada."
        )

   
    def finalizar_ejecucion(self):

        ejecutor = self.ejecutor

        self.ejecutando = False

        self.actualizar_pantalla()

        registro = RegistroEjecucion(
            modo=self.modo_actual,
            config=self.config_actual,
            resultados=ejecutor.resultados,
            segundos=ejecutor.segundos,
            estado=ejecutor.estado
        )

        if self.modo_actual == "secuencial":

            self.ultima_secuencial = registro

        else:

            self.ultima_paralela = registro

            self.escribir_registro(
                f"PID trabajadores: {ejecutor.pids}"
            )

            self.escribir_registro(
                f"Codigos de salida: "
                f"{ejecutor.codigos_salida}"
            )

            self.escribir_registro(
                f"Trabajadores vivos: "
                f"{ejecutor.trabajadores_vivos}"
            )

            self.escribir_registro(
                f"Recursos cerrados: "
                f"{ejecutor.recursos_cerrados}"
            )

            for error in ejecutor.errores:

                self.escribir_registro(error)

        self.escribir_registro(
            f"Fin: {ejecutor.estado} | "
            f"Jornadas: "
            f"{ejecutor.resultados.dias_completados} | "
            f"Tiempo: {ejecutor.segundos:.6f} s"
        )

        # Guardar la medicion fuera del tiempo medido.
        try:

            mensaje = self.experimentos.guardar_medicion(
                registro
            )

            self.escribir_registro(mensaje)

        except Exception as error:

            self.escribir_registro(
                f"ERROR al guardar experimento: {error}"
            )

        self.actualizar_comparacion()

        self.bloquear_controles(False)

        if self.cerrando:

            self.ventana.destroy()


    def actualizar_comparacion(self):

        for elemento in (
            self.tabla_comparacion.get_children()
        ):

            self.tabla_comparacion.delete(elemento)

        for registro in (
            self.ultima_secuencial,
            self.ultima_paralela
        ):

            if registro is None:
                continue

            trabajadores = (
                registro.config.trabajadores
                if registro.modo == "multiproceso"
                else "No aplica"
            )

            jornadas = (
                registro.resultados.dias_completados
            )

            rendimiento = (
                f"{jornadas / registro.segundos:.2f}"
                if registro.segundos > 0
                and registro.estado == "completa"
                else "No aplica"
            )

            self.tabla_comparacion.insert(
                "",
                "end",
                values=(
                    registro.modo,
                    trabajadores,
                    jornadas,
                    f"{registro.segundos:.6f}",
                    rendimiento,
                    registro.estado
                )
            )

        sec = self.ultima_secuencial
        par = self.ultima_paralela

        if sec is None or par is None:

            self.comparacion_var.set(
                "Ejecute ambos modos para comparar."
            )

            return

        if (
            sec.estado != "completa"
            or par.estado != "completa"
        ):

            self.comparacion_var.set(
                "Comparacion no disponible: "
                "hay ejecuciones incompletas."
            )

            return

        # Solo puede variar el numero de trabajadores.
        config_equivalente = replace(
            par.config,
            trabajadores=sec.config.trabajadores
        )

        if sec.config != config_equivalente:

            self.comparacion_var.set(
                "Comparacion no disponible: "
                "las configuraciones son diferentes."
            )

            return

        iguales = (
            sec.resultados == par.resultados
        )

        if not iguales:

            self.comparacion_var.set(
                "ERROR: los acumuladores son diferentes."
            )

            return

        if par.segundos <= 0:

            self.comparacion_var.set(
                "Tiempo paralelo invalido."
            )

            return

        speedup = sec.segundos / par.segundos

        eficiencia = (
            speedup / par.config.trabajadores
        )

        self.comparacion_var.set(
            f"Equivalencia exacta: SI | "
            f"Speedup: {speedup:.4f}x | "
            f"Eficiencia: {eficiencia:.2%}"
        )

    def manejar_error(self, error):

        self.escribir_registro(
            f"ERROR: {error}"
        )

        if isinstance(
            self.ejecutor,
            EjecutorMultiproceso
        ):

            if not self.ejecutor.recursos_cerrados:

                self.ejecutor._registrar_error(
                    str(error)
                )

                self.ventana.after(
                    self.INTERVALO_MS,
                    self.procesar
                )

                return

        elif isinstance(
            self.ejecutor,
            EjecutorSecuencial
        ):

            self.ejecutor.finalizar("fallida")

        self.finalizar_ejecucion()

        if not self.cerrando:

            messagebox.showerror(
                "Error de ejecucion",
                str(error),
                parent=self.ventana
            )

    def cerrar_ventana(self):

        if self.cerrando:
            return

        if not self.ejecutando:

            self.ventana.destroy()
            return

        confirmar = messagebox.askyesno(
            "Cerrar aplicacion",
            "Hay una simulacion activa.\n"
            "Desea cancelarla y cerrar de forma segura?",
            parent=self.ventana
        )

        if not confirmar:
            return

        self.cerrando = True

        self.escribir_registro(
            "Cierre solicitado. Esperando trabajadores."
        )

        self.cancelar()

        # La ventana se destruye en finalizar_ejecucion,
        # despues de liberar todos los recursos.


def iniciar_gui(archivo_json):

    ventana = tk.Tk()

    try:

        AplicacionGUI(
            ventana,
            archivo_json
        )

    except Exception as error:

        messagebox.showerror(
            "Error al cargar configuracion",
            str(error),
            parent=ventana
        )

        ventana.destroy()
        return

    ventana.mainloop()
