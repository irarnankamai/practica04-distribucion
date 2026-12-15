
import csv
import json
import math
import platform
import sys
import multiprocessing as mp
import tkinter as tk

from pathlib import Path
from datetime import datetime
from statistics import mean
from collections import defaultdict

import psutil


BASE_DIR = Path(__file__).resolve().parents[1]
DIRECTORIO_RESULTADOS = BASE_DIR / "resultados"

ARCHIVO_MEDICIONES = DIRECTORIO_RESULTADOS / "mediciones.csv"
ARCHIVO_RESUMEN = DIRECTORIO_RESULTADOS / "resumen.csv"
ARCHIVO_ENTORNO = DIRECTORIO_RESULTADOS / "entorno.json"

JORNADAS_EXPERIMENTO = (10000, 100000)
REPETICIONES = 3

CAMPOS = [
    "fecha",
    "jornadas_solicitadas",
    "modo",
    "trabajadores",
    "tamano_lote",
    "semilla_base",
    "probabilidad_incidente",
    "demora_incidente_minutos",
    "repeticion",
    "jornadas_completadas",
    "segundos",
    "estado",
    "total_entregas",
    "entregas_puntuales",
    "entregas_tardias",
    "jornadas_puntuales",
    "retraso_total_minutos",
    "costo_total_usd",
    "entregas_puntuales_pct",
    "jornadas_puntuales_pct",
    "retraso_promedio_minutos",
    "costo_promedio_diario_usd",
    "v1_puntuales",
    "v1_tardias",
    "v1_puntualidad_pct",
    "v2_puntuales",
    "v2_tardias",
    "v2_puntualidad_pct",
    "cumple_meta"
]


class RegistroExperimentos:
    """Registra y analiza las ejecuciones experimentales."""

    def __init__(self):

        DIRECTORIO_RESULTADOS.mkdir(
            parents=True,
            exist_ok=True
        )

    def leer_mediciones(self):

        if not ARCHIVO_MEDICIONES.exists():
            return []

        with ARCHIVO_MEDICIONES.open(
            "r",
            encoding="utf-8",
            newline=""
        ) as archivo:

            return list(csv.DictReader(archivo))

    def guardar_entorno(self, aplicacion):

        if ARCHIVO_ENTORNO.exists():
            return

        memoria = psutil.virtual_memory()

        entorno = {
            "fecha": datetime.now().isoformat(
                timespec="seconds"
            ),
            "sistema_operativo": platform.platform(),
            "procesador": platform.processor(),
            "arquitectura": platform.machine(),
            "nucleos_fisicos": psutil.cpu_count(
                logical=False
            ),
            "nucleos_logicos": psutil.cpu_count(
                logical=True
            ),
            "ram_total_gib": round(
                memoria.total / (1024 ** 3), 2
            ),
            "ram_disponible_gib": round(
                memoria.available / (1024 ** 3), 2
            ),
            "python": platform.python_version(),
            "ejecutable_python": sys.executable,
            "interfaz_grafica": "Tkinter",
            "version_tk": str(
                aplicacion.ventana.tk.call(
                    "info", "patchlevel"
                )
            ),
            "contexto_multiprocessing": (
                mp.get_context("spawn").get_start_method()
            ),
            "intervalo_procesamiento_ms": (
                aplicacion.INTERVALO_MS
            ),
            "intervalo_visual_segundos": (
                aplicacion.INTERVALO_VISUAL
            ),
            "bloque_secuencial": (
                aplicacion.BLOQUE_SECUENCIAL
            ),
            "repeticiones_por_configuracion": REPETICIONES,
            "jornadas_experimentales": list(
                JORNADAS_EXPERIMENTO
            ),
            "origen_mediciones": "Interfaz grafica",
            "temporizador": "time.perf_counter"
        }

        with ARCHIVO_ENTORNO.open(
            "w",
            encoding="utf-8"
        ) as archivo:

            json.dump(
                entorno,
                archivo,
                indent=4,
                ensure_ascii=False
            )

    def es_medicion_valida(self, registro):

        config = registro.config
        resultados = registro.resultados

        if registro.estado != "completa":
            return False

        if resultados.dias_completados != config.dias:
            return False

        if resultados.total_entregas != (
            config.dias * config.entregas_por_jornada
        ):
            return False

        if config.dias not in JORNADAS_EXPERIMENTO:
            return False

        if config.semilla_base != 2026:
            return False

        if config.tamano_lote != 100:
            return False

        if config.probabilidad_incidente != 0.10:
            return False

        if config.demora_incidente_minutos != 20:
            return False

        if registro.modo not in (
            "secuencial",
            "multiproceso"
        ):
            return False

        if registro.modo == "multiproceso":
            if config.trabajadores not in (1, 2):
                return False

        if not math.isfinite(registro.segundos):
            return False

        if registro.segundos <= 0:
            return False

        return True

    def guardar_medicion(self, registro):

        if not self.es_medicion_valida(registro):

            return (
                "Experimento: ejecucion no incluida "
                "en las mediciones oficiales."
            )

        config = registro.config
        resultado = registro.resultados

        trabajadores = (
            config.trabajadores
            if registro.modo == "multiproceso"
            else 0
        )

        mediciones = self.leer_mediciones()

        anteriores = [
            fila for fila in mediciones
            if int(fila["jornadas_solicitadas"]) == config.dias
            and fila["modo"] == registro.modo
            and int(fila["trabajadores"]) == trabajadores
        ]

        repeticion = len(anteriores) + 1

        if repeticion > REPETICIONES:

            return (
                "Experimento: esta configuracion "
                "ya tiene 3 repeticiones."
            )

        indicadores = resultado.indicadores()

        v1 = indicadores["rutas"]["V1"]
        v2 = indicadores["rutas"]["V2"]

        fila = {
            "fecha": datetime.now().isoformat(
                timespec="seconds"
            ),
            "jornadas_solicitadas": config.dias,
            "modo": registro.modo,
            "trabajadores": trabajadores,
            "tamano_lote": config.tamano_lote,
            "semilla_base": config.semilla_base,
            "probabilidad_incidente": (
                config.probabilidad_incidente
            ),
            "demora_incidente_minutos": (
                config.demora_incidente_minutos
            ),
            "repeticion": repeticion,
            "jornadas_completadas": (
                resultado.dias_completados
            ),
            "segundos": f"{registro.segundos:.12f}",
            "estado": registro.estado,
            "total_entregas": resultado.total_entregas,
            "entregas_puntuales": (
                resultado.entregas_puntuales
            ),
            "entregas_tardias": (
                resultado.entregas_tardias
            ),
            "jornadas_puntuales": (
                resultado.jornadas_puntuales
            ),
            "retraso_total_minutos": (
                resultado.retraso_total_minutos
            ),
            "costo_total_usd": resultado.costo_total_usd,
            "entregas_puntuales_pct": (
                indicadores["entregas_puntuales_pct"]
            ),
            "jornadas_puntuales_pct": (
                indicadores["jornadas_puntuales_pct"]
            ),
            "retraso_promedio_minutos": (
                indicadores["retraso_promedio_minutos"]
            ),
            "costo_promedio_diario_usd": (
                indicadores["costo_promedio_diario_usd"]
            ),
            "v1_puntuales": v1["puntuales"],
            "v1_tardias": v1["tardias"],
            "v1_puntualidad_pct": v1["puntualidad_pct"],
            "v2_puntuales": v2["puntuales"],
            "v2_tardias": v2["tardias"],
            "v2_puntualidad_pct": v2["puntualidad_pct"],
            "cumple_meta": resultado.cumple_meta(
                config.meta_jornadas_puntuales,
                config.dias,
                registro.estado
            )
        }

        nuevo = (
            not ARCHIVO_MEDICIONES.exists()
            or ARCHIVO_MEDICIONES.stat().st_size == 0
        )

        with ARCHIVO_MEDICIONES.open(
            "a",
            encoding="utf-8",
            newline=""
        ) as archivo:

            escritor = csv.DictWriter(
                archivo,
                fieldnames=CAMPOS
            )

            if nuevo:
                escritor.writeheader()

            escritor.writerow(fila)

        total = len(mediciones) + 1

        return (
            f"Experimento guardado: "
            f"N={config.dias} | "
            f"Modo={registro.modo} | "
            f"Trabajadores={trabajadores} | "
            f"Repeticion={repeticion}/3 | "
            f"Total={total}/18"
        )

    def generar_resumen(self):

        mediciones = self.leer_mediciones()

        grupos = defaultdict(list)

        for fila in mediciones:

            clave = (
                int(fila["jornadas_solicitadas"]),
                fila["modo"],
                int(fila["trabajadores"])
            )

            grupos[clave].append(fila)

        esperados = {
            (n, modo, p)
            for n in JORNADAS_EXPERIMENTO
            for modo, p in (
                ("secuencial", 0),
                ("multiproceso", 1),
                ("multiproceso", 2)
            )
        }

        if len(mediciones) != 18:
            raise ValueError(
                f"Se requieren 18 mediciones. "
                f"Actualmente: {len(mediciones)}."
            )

        if set(grupos) != esperados:
            raise ValueError(
                "Configuraciones experimentales incorrectas."
            )

        campos_equivalencia = [
            "jornadas_completadas",
            "total_entregas",
            "entregas_puntuales",
            "entregas_tardias",
            "jornadas_puntuales",
            "retraso_total_minutos",
            "costo_total_usd",
            "v1_puntuales",
            "v1_tardias",
            "v2_puntuales",
            "v2_tardias"
        ]

        campos_decimales = [
            "entregas_puntuales_pct",
            "jornadas_puntuales_pct",
            "retraso_promedio_minutos",
            "costo_promedio_diario_usd",
            "v1_puntualidad_pct",
            "v2_puntualidad_pct"
        ]

        for n in JORNADAS_EXPERIMENTO:

            filas = [
                fila for fila in mediciones
                if int(fila["jornadas_solicitadas"]) == n
            ]

            referencia = filas[0]

            for fila in filas:

                if fila["estado"] != "completa":
                    raise ValueError(
                        "Existe una ejecucion incompleta."
                    )

                if (
                    int(fila["jornadas_completadas"]) != n
                    or int(fila["total_entregas"]) != n * 12
                    or int(fila["semilla_base"]) != 2026
                    or int(fila["tamano_lote"]) != 100
                    or float(fila["probabilidad_incidente"]) != 0.10
                    or int(fila["demora_incidente_minutos"]) != 20
                ):
                    raise ValueError(
                        "Parametros experimentales invalidos."
                    )

                tiempo = float(fila["segundos"])

                if not math.isfinite(tiempo) or tiempo <= 0:
                    raise ValueError("Tiempo invalido.")

                for campo in campos_equivalencia:

                    if int(fila[campo]) != int(referencia[campo]):

                        raise ValueError(
                            f"Resultados diferentes: "
                            f"N={n}, campo={campo}"
                        )

                for campo in campos_decimales:

                    if not math.isclose(
                        float(fila[campo]),
                        float(referencia[campo]),
                        rel_tol=0.0,
                        abs_tol=1e-9
                    ):
                        raise ValueError(
                            f"Indicador diferente: {campo}"
                        )

                if fila["cumple_meta"] != referencia["cumple_meta"]:
                    raise ValueError(
                        "Evaluacion de meta diferente."
                    )

        resumen = []

        for clave in sorted(grupos):

            n, modo, trabajadores = clave

            filas = sorted(
                grupos[clave],
                key=lambda fila: int(fila["repeticion"])
            )

            if [
                int(fila["repeticion"]) for fila in filas
            ] != [1, 2, 3]:

                raise ValueError(
                    f"Repeticiones incorrectas: {clave}"
                )

            tiempos = [
                float(fila["segundos"])
                for fila in filas
            ]

            promedio = mean(tiempos)

            tiempo_secuencial = mean(
                float(fila["segundos"])
                for fila in grupos[(n, "secuencial", 0)]
            )

            speedup = tiempo_secuencial / promedio

            eficiencia = (
                speedup / trabajadores * 100
                if trabajadores > 0
                else None
            )

            resumen.append({
                "jornadas": n,
                "modo": modo,
                "trabajadores": trabajadores,
                "repeticiones": len(tiempos),
                "tiempo_1_s": tiempos[0],
                "tiempo_2_s": tiempos[1],
                "tiempo_3_s": tiempos[2],
                "tiempo_promedio_s": promedio,
                "tiempo_minimo_s": min(tiempos),
                "tiempo_maximo_s": max(tiempos),
                "jornadas_por_segundo": n / promedio,
                "speedup": speedup,
                "eficiencia_pct": eficiencia,
                "equivalencia": "SI"
            })

        with ARCHIVO_RESUMEN.open(
            "w",
            encoding="utf-8",
            newline=""
        ) as archivo:

            escritor = csv.DictWriter(
                archivo,
                fieldnames=list(resumen[0].keys())
            )

            escritor.writeheader()
            escritor.writerows(resumen)

        return resumen


def generar_graficas(resumen):

    import matplotlib

    matplotlib.use("Agg")

    import matplotlib.pyplot as plt

    configuraciones = [
        ("secuencial", 0, "Secuencial"),
        ("multiproceso", 1, "Multiproceso 1"),
        ("multiproceso", 2, "Multiproceso 2")
    ]

    graficas = [
        (
            "tiempo_promedio_s",
            "Tiempo promedio de ejecucion",
            "Tiempo (s)",
            "grafica_tiempos.png"
        ),
        (
            "speedup",
            "Aceleracion de la simulacion",
            "Speedup",
            "grafica_aceleramiento.png"
        ),
        (
            "eficiencia_pct",
            "Eficiencia paralela",
            "Eficiencia (%)",
            "grafica_eficiencia.png"
        )
    ]

    for campo, titulo, ylabel, nombre in graficas:

        figura, eje = plt.subplots(
            figsize=(10, 6)
        )

        ancho = 0.23

        for indice, (modo, p, etiqueta) in enumerate(
            configuraciones
        ):

            if campo == "eficiencia_pct" and p == 0:
                continue

            valores = []

            for n in JORNADAS_EXPERIMENTO:

                fila = next(
                    fila for fila in resumen
                    if fila["jornadas"] == n
                    and fila["modo"] == modo
                    and fila["trabajadores"] == p
                )

                valores.append(fila[campo])

            posiciones = [
                i + (indice - 1) * ancho
                for i in range(len(JORNADAS_EXPERIMENTO))
            ]

            barras = eje.bar(
                posiciones,
                valores,
                width=ancho,
                label=etiqueta
            )

            eje.bar_label(
                barras,
                fmt="%.3f",
                padding=3
            )

        eje.set_xticks(
            range(len(JORNADAS_EXPERIMENTO)),
            ["10.000", "100.000"]
        )

        eje.set_xlabel("Jornadas simuladas")
        eje.set_ylabel(ylabel)
        eje.set_title(titulo)

        eje.grid(
            axis="y",
            alpha=0.25
        )

        if campo == "speedup":
            eje.axhline(
                1,
                linestyle="--",
                label="Referencia secuencial"
            )

        if campo == "eficiencia_pct":
            eje.axhline(
                100,
                linestyle="--",
                label="Eficiencia ideal"
            )

        eje.margins(y=0.20)
        eje.legend()

        figura.tight_layout()

        figura.savefig(
            DIRECTORIO_RESULTADOS / nombre,
            dpi=300,
            bbox_inches="tight"
        )

        plt.close(figura)


def main():

    registro = RegistroExperimentos()

    resumen = registro.generar_resumen()

    generar_graficas(resumen)

    print("=" * 75)
    print("RESULTADOS EXPERIMENTALES")
    print("=" * 75)

    for fila in resumen:

        print(
            f"N={fila['jornadas']:>6} | "
            f"{fila['modo']:<12} | "
            f"P={fila['trabajadores']} | "
            f"T={fila['tiempo_promedio_s']:.6f} s | "
            f"S={fila['speedup']:.4f}x"
        )

    print("\n18 mediciones verificadas.")
    print("Equivalencia de resultados: CORRECTA")
    print("Resumen y graficas generados.")


if __name__ == "__main__":
    main()
