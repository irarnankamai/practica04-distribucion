from pathlib import Path
import multiprocessing as mp
import argparse

from src.configuracion import Configuracion
from src.secuencial import EjecutorSecuencial


BASE_DIR = Path(__file__).resolve().parent

ARCHIVO_JSON = (
    BASE_DIR / "datos" / "caso_distribucion.json"
)


def ejecutar_secuencial_terminal():

    config = Configuracion.cargar_json(ARCHIVO_JSON)

    print("=" * 65)
    print("UNIVERSIDAD POLITECNICA SALESIANA")
    print("PRACTICA DE LABORATORIO 04")
    print("SIMULACION DE DISTRIBUCION URBANA")
    print("=" * 65)

    print("\nCONFIGURACION")

    print(f"Jornadas solicitadas: {config.dias}")
    print(f"Semilla base: {config.semilla_base}")
    print(f"Tamano de lote: {config.tamano_lote}")
    print(f"Vehiculos: {config.total_vehiculos}")

    print(
        f"Probabilidad de incidente: "
        f"{config.probabilidad_incidente:.2%}"
    )

    print(
        f"Demora por incidente: "
        f"{config.demora_incidente_minutos} min"
    )

    print("Modo: Secuencial")
    print("Trabajadores: No aplica")

    ejecutor = EjecutorSecuencial(config)

    resultados = ejecutor.ejecutar()

    indicadores = resultados.indicadores()

    print("\nRESULTADOS GENERALES")

    print(
        f"Jornadas completadas: "
        f"{resultados.dias_completados}"
    )

    print(
        f"Total de entregas: "
        f"{resultados.total_entregas}"
    )

    print(
        f"Entregas puntuales: "
        f"{resultados.entregas_puntuales}"
    )

    print(
        f"Entregas tardias: "
        f"{resultados.entregas_tardias}"
    )

    print(
        f"Jornadas completamente puntuales: "
        f"{resultados.jornadas_puntuales}"
    )

    print(
        f"Retraso total: "
        f"{resultados.retraso_total_minutos} min"
    )

    print(
        f"Costo total: "
        f"${resultados.costo_total_usd:,.2f}"
    )

    print("\nINDICADORES EMPRESARIALES")

    print(
        f"Entregas puntuales: "
        f"{indicadores['entregas_puntuales_pct']:.4f}%"
    )

    print(
        f"Jornadas puntuales: "
        f"{indicadores['jornadas_puntuales_pct']:.4f}%"
    )

    print(
        f"Retraso promedio por entrega: "
        f"{indicadores['retraso_promedio_minutos']:.4f} min"
    )

    print(
        f"Costo promedio diario: "
        f"${indicadores['costo_promedio_diario_usd']:.4f}"
    )

    print("\nRESULTADOS POR VEHICULO")

    for ruta, datos in indicadores["rutas"].items():

        print(f"\nVehiculo: {ruta}")
        print(f"  Puntuales: {datos['puntuales']}")
        print(f"  Tardias: {datos['tardias']}")

        print(
            f"  Puntualidad: "
            f"{datos['puntualidad_pct']:.4f}%"
        )

    cumple = resultados.cumple_meta(
        config.meta_jornadas_puntuales,
        config.dias,
        ejecutor.estado
    )

    print("\nEVALUACION EMPRESARIAL")

    print(
        f"Meta de jornadas puntuales: "
        f"{config.meta_jornadas_puntuales:.2%}"
    )

    print(
        "Cumplimiento:",
        "SI CUMPLE" if cumple else "NO CUMPLE"
    )

    print("\nRENDIMIENTO")

    print(f"Estado: {ejecutor.estado}")
    print(f"Progreso: {ejecutor.progreso:.2f}%")
    print(f"Tiempo: {ejecutor.segundos:.6f} segundos")

    print(
        f"Rendimiento: "
        f"{resultados.dias_completados / ejecutor.segundos:.2f}"
        " jornadas/segundo"
    )

    print("=" * 65)


def main():

    parser = argparse.ArgumentParser(
        description="Simulacion de distribucion urbana"
    )

    parser.add_argument(
        "--secuencial",
        action="store_true",
        help="Ejecutar simulacion desde la terminal"
    )

    argumentos = parser.parse_args()

    if argumentos.secuencial:

        ejecutar_secuencial_terminal()

    else:

        from src.interfaz import iniciar_gui

        iniciar_gui(ARCHIVO_JSON)


if __name__ == "__main__":

    mp.freeze_support()

    main()
    