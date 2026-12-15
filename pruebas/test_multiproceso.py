import unittest
import multiprocessing as mp

from dataclasses import replace
from pathlib import Path
from time import perf_counter, sleep

from src.configuracion import Configuracion
from src.secuencial import EjecutorSecuencial
from src.multiproceso import EjecutorMultiproceso


ARCHIVO_JSON = (
    Path(__file__).resolve().parents[1]
    / "datos"
    / "caso_distribucion.json"
)

TOLERANCIA = 1e-9


class TestMultiproceso(unittest.TestCase):

    def setUp(self):

        self.config = Configuracion.cargar_json(
            ARCHIVO_JSON
        )

    def verificar_cierre(self, ejecutor):

        self.assertTrue(
            ejecutor.recursos_cerrados
        )

        self.assertEqual(
            ejecutor.trabajadores_vivos, []
        )

        self.assertEqual(
            set(ejecutor.pids),
            ejecutor.salidas
        )

        self.assertTrue(
            all(
                codigo == 0
                for codigo in
                ejecutor.codigos_salida.values()
            )
        )

        activos = {
            proceso.pid
            for proceso in mp.active_children()
        }

        self.assertTrue(
            set(ejecutor.pids).isdisjoint(activos)
        )

    def verificar_equivalencia(self, config):

        secuencial = EjecutorSecuencial(config)

        referencia = secuencial.ejecutar()

        paralelo = EjecutorMultiproceso(config)

        resultado = paralelo.ejecutar()

        self.assertEqual(
            paralelo.estado,
            "completa",
            paralelo.errores
        )

        # Igualdad exacta de acumuladores enteros.
        self.assertEqual(referencia, resultado)

        indicadores_a = referencia.indicadores()
        indicadores_b = resultado.indicadores()

        claves = (
            "entregas_puntuales_pct",
            "jornadas_puntuales_pct",
            "retraso_promedio_minutos",
            "costo_promedio_diario_usd"
        )

        for clave in claves:

            self.assertAlmostEqual(
                indicadores_a[clave],
                indicadores_b[clave],
                delta=TOLERANCIA
            )

        for ruta in indicadores_a["rutas"]:

            self.assertEqual(
                indicadores_a["rutas"][ruta]["tardias"],
                indicadores_b["rutas"][ruta]["tardias"]
            )

            self.assertAlmostEqual(
                indicadores_a["rutas"][ruta][
                    "puntualidad_pct"
                ],
                indicadores_b["rutas"][ruta][
                    "puntualidad_pct"
                ],
                delta=TOLERANCIA
            )

        self.verificar_cierre(paralelo)

        return paralelo

    def test_equivalencia_un_trabajador(self):

        config = replace(
            self.config,
            dias=10000,
            trabajadores=1
        )

        ejecutor = self.verificar_equivalencia(config)

        self.assertEqual(len(ejecutor.pids), 1)

    def test_equivalencia_dos_trabajadores(self):

        config = replace(
            self.config,
            dias=10000,
            trabajadores=2
        )

        ejecutor = self.verificar_equivalencia(config)

        self.assertEqual(len(ejecutor.pids), 2)

    def test_lote_parcial_23_dias(self):

        config = replace(
            self.config,
            dias=23,
            trabajadores=2,
            tamano_lote=10
        )

        ejecutor = self.verificar_equivalencia(config)

        self.assertEqual(
            ejecutor.resultados.dias_completados,
            23
        )

        self.assertEqual(
            ejecutor.resultados.total_entregas,
            276
        )

        self.assertEqual(
            ejecutor.lotes_recibidos,
            {0: 10, 1: 10, 2: 3}
        )

    def test_probabilidad_cero(self):

        config = replace(
            self.config,
            dias=100,
            trabajadores=2,
            probabilidad_incidente=0.0
        )

        self.verificar_equivalencia(config)

    def test_probabilidad_uno(self):

        config = replace(
            self.config,
            dias=100,
            trabajadores=2,
            probabilidad_incidente=1.0
        )

        self.verificar_equivalencia(config)

    def test_lote_mayor_que_dias(self):

        config = replace(
            self.config,
            dias=5,
            trabajadores=2,
            tamano_lote=100
        )

        ejecutor = self.verificar_equivalencia(config)

        self.assertEqual(
            ejecutor.lotes_recibidos,
            {0: 5}
        )

    def test_cancelacion_cooperativa(self):

        config = replace(
            self.config,
            dias=1000000,
            trabajadores=2,
            tamano_lote=100
        )

        ejecutor = EjecutorMultiproceso(config)

        ejecutor.iniciar()

        limite = perf_counter() + 30

        # Esperar avance real antes de cancelar.
        while (
            ejecutor.resultados.dias_completados == 0
            and ejecutor.estado == "ejecutando"
            and perf_counter() < limite
        ):

            ejecutor.avanzar()
            sleep(0.001)

        avance_previo = (
            ejecutor.resultados.dias_completados
        )

        ejecutor.cancelar()

        while ejecutor.estado in (
            "ejecutando",
            "cancelando",
            "finalizando"
        ):

            ejecutor.avanzar()
            sleep(0.001)

        self.assertGreater(avance_previo, 0)

        self.assertEqual(
            ejecutor.estado,
            "cancelada",
            ejecutor.errores
        )

        completados = (
            ejecutor.resultados.dias_completados
        )

        self.assertGreaterEqual(
            completados,
            avance_previo
        )

        self.assertLess(
            completados,
            config.dias
        )

        self.assertEqual(
            ejecutor.resultados.total_entregas,
            completados * 12
        )

        self.assertIsNone(
            ejecutor.resultados.cumple_meta(
                config.meta_jornadas_puntuales,
                config.dias,
                ejecutor.estado
            )
        )

        self.verificar_cierre(ejecutor)

        print(
            f"\nCancelacion: {completados} jornadas; "
            f"PID: {ejecutor.pids}; "
            f"vivos: {ejecutor.trabajadores_vivos}"
        )

    def test_cancelacion_inmediata(self):

        config = replace(
            self.config,
            dias=100000,
            trabajadores=2
        )

        ejecutor = EjecutorMultiproceso(config)

        ejecutor.iniciar()
        ejecutor.cancelar()

        while ejecutor.estado in (
            "ejecutando",
            "cancelando",
            "finalizando"
        ):

            ejecutor.avanzar()
            sleep(0.001)

        self.assertEqual(
            ejecutor.estado,
            "cancelada"
        )

        self.verificar_cierre(ejecutor)

    def test_contexto_spawn(self):

        config = replace(
            self.config,
            dias=10,
            trabajadores=1
        )

        ejecutor = self.verificar_equivalencia(config)

        self.assertEqual(
            ejecutor.contexto.get_start_method(),
            "spawn"
        )


if __name__ == "__main__":

    mp.freeze_support()

    unittest.main()
