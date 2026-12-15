import multiprocessing as mp
import os
import unittest

from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from queue import Empty
from time import perf_counter, sleep
from unittest.mock import patch

from src.configuracion import Configuracion
from src.simulador import Simulador
from src.resultados import AcumuladorResultados
from src.secuencial import EjecutorSecuencial
from src.multiproceso import (
    EjecutorMultiproceso,
    Lote,
    trabajador
)


ARCHIVO_JSON = (
    Path(__file__).resolve().parents[1]
    / "datos"
    / "caso_distribucion.json"
)

ESTADOS_ACTIVOS = (
    "ejecutando",
    "cancelando",
    "finalizando"
)


# ==========================================================
# FUNCIONES AUXILIARES PARA PROVOCAR FALLOS CONTROLADOS
# ==========================================================

def trabajador_con_error(config, tareas, respuestas, cancelar):
    """
    Ejecuta el trabajador original, provocando una excepcion
    controlada despues de completar una jornada.
    """

    metodo_original = Simulador.simular_jornada

    def simular_con_error(self, id_dia):

        if id_dia == 1:
            raise RuntimeError("Fallo interno controlado")

        return metodo_original(self, id_dia)

    with patch.object(
        Simulador,
        "simular_jornada",
        simular_con_error
    ):
        trabajador(
            config,
            tareas,
            respuestas,
            cancelar
        )


def trabajador_salida_inesperada(
    config,
    tareas,
    respuestas,
    cancelar
):
    """
    Simula una salida inesperada con codigo distinto de cero.
    Solo se utiliza durante las pruebas.
    """

    os._exit(7)


def trabajador_sin_resultados(
    config,
    tareas,
    respuestas,
    cancelar
):
    """
    Consume los lotes, pero omite intencionalmente
    sus resultados para comprobar la deteccion de faltantes.
    """

    pid = os.getpid()

    try:

        while not cancelar.is_set():

            try:
                lote = tareas.get(timeout=0.1)

            except Empty:
                continue

            if lote is None:
                break

            # Omision intencional del resultado.

    finally:
        respuestas.put(("salida", pid))


# ==========================================================
# PRUEBAS AUTOMATIZADAS DE ROBUSTEZ
# ==========================================================

class TestRobustez(unittest.TestCase):

    def setUp(self):

        original = Configuracion.cargar_json(
            ARCHIVO_JSON
        )

        self.config = replace(
            original,
            dias=23,
            trabajadores=1,
            tamano_lote=10
        )

    def verificar_cierre(self, ejecutor):

        self.assertTrue(
            ejecutor.recursos_cerrados
        )

        self.assertEqual(
            ejecutor.trabajadores_vivos,
            []
        )

        activos = {
            proceso.pid
            for proceso in mp.active_children()
        }

        self.assertTrue(
            set(ejecutor.pids).isdisjoint(activos)
        )

        self.assertEqual(
            set(ejecutor.pids),
            set(ejecutor.codigos_salida)
        )

    def esperar_finalizacion(self, ejecutor):

        limite = perf_counter() + 30

        while ejecutor.estado in ESTADOS_ACTIVOS:

            if perf_counter() >= limite:

                ejecutor.cancelar()

                # Limpieza de emergencia exclusiva de pruebas.
                for proceso in ejecutor.procesos:

                    if proceso.is_alive():
                        proceso.terminate()

                for proceso in ejecutor.procesos:
                    proceso.join(timeout=2)

                self.fail(
                    "La ejecucion excedio el tiempo limite."
                )

            ejecutor.avanzar()
            sleep(0.001)

        return ejecutor

    def ejecutar_con_trabajador(self, funcion):

        ejecutor = EjecutorMultiproceso(
            self.config
        )

        # Sustitucion temporal del trabajador.
        # No modifica el codigo de produccion.

        with patch(
            "src.multiproceso.trabajador",
            new=funcion
        ):
            ejecutor.iniciar()

        return self.esperar_finalizacion(
            ejecutor
        )

    def verificar_fallo(self, ejecutor):

        self.assertEqual(
            ejecutor.estado,
            "fallida",
            ejecutor.errores
        )

        self.assertTrue(
            ejecutor.errores
        )

        self.assertIsNone(
            ejecutor.resultados.cumple_meta(
                self.config.meta_jornadas_puntuales,
                self.config.dias,
                ejecutor.estado
            )
        )

        self.verificar_cierre(ejecutor)

    def preparar_mensaje(self):

        """
        Prepara un mensaje valido para probar directamente
        el mecanismo de consolidacion del coordinador.
        """

        ejecutor = EjecutorMultiproceso(
            self.config
        )

        pid = os.getpid()

        ejecutor.pids.append(pid)

        lote = Lote(
            id_lote=0,
            inicio=0,
            fin=10
        )

        ejecutor.lotes_enviados[0] = lote

        simulador = Simulador(
            self.config
        )

        acumulador = AcumuladorResultados()

        for id_dia in range(10):

            acumulador.agregar_jornada(
                simulador.simular_jornada(id_dia)
            )

        return ejecutor, pid, acumulador

    # ------------------------------------------------------
    # PRUEBA 1: ERROR INTERNO DEL TRABAJADOR
    # ------------------------------------------------------

    def test_error_interno_trabajador(self):

        ejecutor = self.ejecutar_con_trabajador(
            trabajador_con_error
        )

        self.verificar_fallo(ejecutor)

        self.assertTrue(
            any(
                "Fallo interno controlado" in error
                for error in ejecutor.errores
            )
        )

        # La jornada anterior al error debe conservarse.

        self.assertEqual(
            ejecutor.resultados.dias_completados,
            1
        )

        self.assertEqual(
            ejecutor.resultados.total_entregas,
            12
        )

        print(
            "\nError interno detectado."
            f"\nEstado: {ejecutor.estado}"
            f"\nJornadas recuperadas: "
            f"{ejecutor.resultados.dias_completados}"
            f"\nRecursos cerrados: "
            f"{ejecutor.recursos_cerrados}"
        )

    # ------------------------------------------------------
    # PRUEBA 2: SALIDA INESPERADA
    # ------------------------------------------------------

    def test_salida_inesperada_trabajador(self):

        ejecutor = self.ejecutar_con_trabajador(
            trabajador_salida_inesperada
        )

        self.verificar_fallo(ejecutor)

        self.assertIn(
            7,
            ejecutor.codigos_salida.values()
        )

        self.assertTrue(
            any(
                "codigo 7" in error
                for error in ejecutor.errores
            )
        )

        print(
            "\nSalida inesperada detectada."
            f"\nCodigos: {ejecutor.codigos_salida}"
            f"\nTrabajadores vivos: "
            f"{ejecutor.trabajadores_vivos}"
        )

    # ------------------------------------------------------
    # PRUEBA 3: LOTE DUPLICADO
    # ------------------------------------------------------

    def test_lote_duplicado(self):

        ejecutor, pid, acumulador = (
            self.preparar_mensaje()
        )

        mensaje = (
            "resultado",
            pid,
            0,
            acumulador
        )

        ejecutor._procesar_mensaje(mensaje)

        referencia = deepcopy(
            ejecutor.resultados
        )

        # Enviar exactamente el mismo resultado otra vez.

        ejecutor._procesar_mensaje(mensaje)

        self.assertTrue(
            any(
                "Lote duplicado" in error
                for error in ejecutor.errores
            )
        )

        self.assertEqual(
            ejecutor.resultados,
            referencia
        )

        self.assertEqual(
            ejecutor.resultados.dias_completados,
            10
        )

        self.assertEqual(
            ejecutor.resultados.total_entregas,
            120
        )

        self.assertEqual(
            ejecutor.estado,
            "finalizando"
        )

        print(
            "\nLote duplicado rechazado."
            "\nAcumuladores sin duplicacion."
        )

    # ------------------------------------------------------
    # PRUEBA 4: LOTES FALTANTES
    # ------------------------------------------------------

    def test_lotes_faltantes(self):

        ejecutor = self.ejecutar_con_trabajador(
            trabajador_sin_resultados
        )

        self.verificar_fallo(ejecutor)

        self.assertTrue(
            any(
                "Lotes faltantes" in error
                for error in ejecutor.errores
            )
        )

        self.assertEqual(
            ejecutor.resultados.dias_completados,
            0
        )

        self.assertEqual(
            len(ejecutor.lotes_enviados),
            3
        )

        self.assertEqual(
            len(ejecutor.lotes_recibidos),
            0
        )

        print(
            "\nLotes faltantes detectados."
            f"\nEnviados: "
            f"{len(ejecutor.lotes_enviados)}"
            f"\nRecibidos: "
            f"{len(ejecutor.lotes_recibidos)}"
            f"\nEstado: {ejecutor.estado}"
        )

    # ------------------------------------------------------
    # PRUEBA 5: CANTIDAD INCORRECTA DE JORNADAS
    # ------------------------------------------------------

    def test_cantidad_invalida_jornadas(self):

        ejecutor, pid, acumulador = (
            self.preparar_mensaje()
        )

        # El lote admite 10 jornadas, no 11.

        acumulador.dias_completados = 11

        ejecutor._procesar_mensaje((
            "resultado",
            pid,
            0,
            acumulador
        ))

        self.assertTrue(
            any(
                "Cantidad invalida" in error
                for error in ejecutor.errores
            )
        )

        self.assertEqual(
            ejecutor.resultados.dias_completados,
            0
        )

        self.assertEqual(
            ejecutor.lotes_recibidos,
            {}
        )

        self.assertEqual(
            ejecutor.estado,
            "finalizando"
        )

        print(
            "\nCantidad incorrecta de jornadas rechazada."
        )

    # ------------------------------------------------------
    # PRUEBA 6: LIBERACION DE RECURSOS ANTE FALLOS
    # ------------------------------------------------------

    def test_liberacion_recursos_ante_fallos(self):

        funciones = (
            trabajador_con_error,
            trabajador_salida_inesperada,
            trabajador_sin_resultados
        )

        for funcion in funciones:

            with self.subTest(
                trabajador=funcion.__name__
            ):

                ejecutor = (
                    self.ejecutar_con_trabajador(
                        funcion
                    )
                )

                self.verificar_fallo(ejecutor)

                # Una cola cerrada debe rechazar operaciones.

                with self.assertRaises(ValueError):

                    ejecutor.cola_tareas.put_nowait(
                        None
                    )

                with self.assertRaises(ValueError):

                    ejecutor.cola_resultados.get_nowait()

                # Los objetos Process tambien deben cerrarse.

                for proceso in ejecutor.procesos:

                    with self.assertRaises(ValueError):
                        proceso.is_alive()

                print(
                    f"\nRecursos liberados: "
                    f"{funcion.__name__}"
                )

    # ------------------------------------------------------
    # PRUEBA 7: NUEVA EJECUCION DESPUES DE UN FALLO
    # ------------------------------------------------------

    def test_recuperacion_despues_fallo(self):

        fallido = self.ejecutar_con_trabajador(
            trabajador_con_error
        )

        self.verificar_fallo(fallido)

        # Crear una nueva ejecucion normal.

        secuencial = EjecutorSecuencial(
            self.config
        )

        referencia = secuencial.ejecutar()

        paralelo = EjecutorMultiproceso(
            self.config
        )

        paralelo.iniciar()

        self.esperar_finalizacion(paralelo)

        self.assertEqual(
            paralelo.estado,
            "completa",
            paralelo.errores
        )

        self.assertEqual(
            paralelo.resultados,
            referencia
        )

        self.assertEqual(
            paralelo.resultados.dias_completados,
            23
        )

        self.assertEqual(
            paralelo.resultados.total_entregas,
            276
        )

        self.assertEqual(
            paralelo.errores,
            []
        )

        self.verificar_cierre(paralelo)

        print(
            "\nRecuperacion despues del fallo correcta."
            "\nJornadas: 23"
            "\nEntregas: 276"
            "\nEquivalencia secuencial: correcta."
        )


if __name__ == "__main__":

    mp.freeze_support()

    unittest.main()