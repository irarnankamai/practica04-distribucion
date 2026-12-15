import multiprocessing as mp

from dataclasses import replace
from pathlib import Path

from src.configuracion import Configuracion
from src.secuencial import EjecutorSecuencial
from src.multiproceso import EjecutorMultiproceso


ARCHIVO_JSON = (
    Path(__file__).resolve().parents[1]
    / "datos"
    / "caso_distribucion.json"
)


def mostrar_resultados(nombre, ejecutor):

    resultado = ejecutor.resultados
    indicadores = resultado.indicadores()

    print("\n" + "=" * 65)
    print(nombre)
    print("=" * 65)

    print("Estado:", ejecutor.estado)
    print("Jornadas:", resultado.dias_completados)
    print("Entregas:", resultado.total_entregas)
    print("Puntuales:", resultado.entregas_puntuales)
    print("Tardias:", resultado.entregas_tardias)

    print(
        "Jornadas puntuales:",
        resultado.jornadas_puntuales
    )

    print(
        "Retraso total:",
        resultado.retraso_total_minutos
    )

    print("Costo total:", resultado.costo_total_usd)

    print(
        "Puntualidad entregas:",
        indicadores["entregas_puntuales_pct"]
    )

    print(
        "Puntualidad jornadas:",
        indicadores["jornadas_puntuales_pct"]
    )

    print(
        "Retraso promedio:",
        indicadores["retraso_promedio_minutos"]
    )

    print(
        "Costo promedio:",
        indicadores["costo_promedio_diario_usd"]
    )

    for ruta, datos in indicadores["rutas"].items():

        print(f"Ruta {ruta}: {datos}")

    print(f"Tiempo: {ejecutor.segundos:.6f} s")

    if isinstance(ejecutor, EjecutorMultiproceso):

        print("PID trabajadores:", ejecutor.pids)

        print(
            "PID con resultados:",
            sorted(ejecutor.pids_resultados)
        )

        print(
            "Lotes enviados:",
            len(ejecutor.lotes_enviados)
        )

        print(
            "Lotes recibidos:",
            len(ejecutor.lotes_recibidos)
        )

        print(
            "Codigos de salida:",
            ejecutor.codigos_salida
        )

        print(
            "Trabajadores vivos:",
            ejecutor.trabajadores_vivos
        )

        print(
            "Recursos cerrados:",
            ejecutor.recursos_cerrados
        )

        print("Errores:", ejecutor.errores)


def main():

    config = Configuracion.cargar_json(ARCHIVO_JSON)

    secuencial = EjecutorSecuencial(config)

    referencia = secuencial.ejecutar()

    mostrar_resultados("MODO SECUENCIAL", secuencial)

    for cantidad in (1, 2):

        config_paralela = replace(
            config,
            trabajadores=cantidad
        )

        paralelo = EjecutorMultiproceso(
            config_paralela
        )

        resultado = paralelo.ejecutar()

        mostrar_resultados(
            f"MULTIPROCESO: {cantidad} TRABAJADOR(ES)",
            paralelo
        )

        if paralelo.estado != "completa":

            raise RuntimeError(paralelo.errores)

        iguales = referencia == resultado

        print("Equivalencia exacta:", iguales)

        assert iguales, "Resultados diferentes"

    print("\n" + "=" * 65)
    print("VALIDACION DE EQUIVALENCIA CORRECTA")
    print("=" * 65)


if __name__ == "__main__":

    mp.freeze_support()

    main()
