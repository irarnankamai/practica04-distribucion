import unittest

from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, call, patch

from src.configuracion import Configuracion
from src.modelos import Parada, Ruta, ResultadoRuta
from src.simulador import Simulador
from src.resultados import AcumuladorResultados
from src.secuencial import EjecutorSecuencial


ARCHIVO_JSON = (
    Path(__file__).resolve().parents[1]
    / "datos"
    / "caso_distribucion.json"
)


class TestSimulacion(unittest.TestCase):

    def setUp(self):
        self.config = Configuracion.cargar_json(
            ARCHIVO_JSON
        )

    def test_limite_puntualidad(self):

        ruta = Ruta(
            vehiculo_id="V1",
            paradas=(
                Parada("R01", "DEP", 220, 220),
                Parada("R02", "R01", 10, 10)
            )
        )

        generador = Mock()

        generador.randint.side_effect = [
            220, 20,
            10, 10
        ]

        generador.random.side_effect = [
            0.5, 0.5
        ]

        resultado = Simulador(
            self.config
        ).simular_ruta(ruta, generador)

        self.assertEqual(
            resultado.entregas_puntuales, 1
        )

        self.assertEqual(
            resultado.entregas_tardias, 1
        )

        self.assertEqual(
            resultado.retraso_total_minutos, 20
        )

        self.assertEqual(
            resultado.entregas_tardias
            * self.config.penalizacion_entrega_tardia_usd,
            15
        )

        self.assertEqual(
            generador.mock_calls,
            [
                call.randint(220, 220),
                call.random(),
                call.randint(10, 20),
                call.randint(10, 10),
                call.random(),
                call.randint(10, 20)
            ]
        )

    def test_costo_jornada(self):

        simulador = Simulador(self.config)

        with patch.object(
            simulador,
            "simular_ruta",
            side_effect=[
                ResultadoRuta("V1", 5, 1, 20),
                ResultadoRuta("V2", 6, 0, 0)
            ]
        ):
            resultado = simulador.simular_jornada(0)

        self.assertEqual(resultado.total_entregas, 12)
        self.assertEqual(resultado.entregas_puntuales, 11)
        self.assertEqual(resultado.entregas_tardias, 1)
        self.assertEqual(resultado.costo_total_usd, 135)
        self.assertFalse(resultado.jornada_puntual)

    def test_reproducibilidad(self):

        simulador = Simulador(self.config)

        primero = simulador.simular_jornada(15)
        segundo = simulador.simular_jornada(15)

        self.assertEqual(primero, segundo)

    def test_semilla_por_jornada(self):

        with patch(
            "src.simulador.random.Random"
        ) as generador:

            generador.return_value.randint.return_value = 20
            generador.return_value.random.return_value = 0.5

            Simulador(self.config).simular_jornada(7)

            generador.assert_called_once_with(2033)

    def test_jornada_completa(self):

        resultado = Simulador(
            self.config
        ).simular_jornada(0)

        self.assertEqual(resultado.total_entregas, 12)
        self.assertEqual(len(resultado.rutas), 2)

        for ruta in resultado.rutas:
            self.assertEqual(ruta.total_entregas, 6)

    def test_probabilidad_cero(self):

        config = replace(
            self.config,
            probabilidad_incidente=0.0
        )

        resultado = Simulador(
            config
        ).simular_jornada(0)

        self.assertEqual(resultado.total_entregas, 12)
        self.assertEqual(resultado.entregas_tardias, 0)
        self.assertEqual(resultado.costo_total_usd, 120)

    def test_probabilidad_uno(self):

        config = replace(
            self.config,
            probabilidad_incidente=1.0
        )

        resultado = Simulador(
            config
        ).simular_jornada(0)

        self.assertEqual(resultado.total_entregas, 12)
        self.assertGreater(resultado.entregas_tardias, 0)
        self.assertGreater(resultado.costo_total_usd, 120)

    def test_tres_sorteos_probabilidades_extremas(self):

        ruta = self.config.rutas[0]

        for probabilidad in (0.0, 1.0):

            with self.subTest(probabilidad=probabilidad):

                config = replace(
                    self.config,
                    probabilidad_incidente=probabilidad
                )

                generador = Mock()
                generador.randint.return_value = 20
                generador.random.return_value = 0.5

                Simulador(config).simular_ruta(
                    ruta, generador
                )

                self.assertEqual(
                    generador.randint.call_count, 12
                )

                self.assertEqual(
                    generador.random.call_count, 6
                )

    def test_incidente_agrega_demora(self):

        ruta = Ruta(
            "V1",
            (Parada("R01", "DEP", 220, 220),)
        )

        for probabilidad, retraso in (
            (0.0, 0),
            (1.0, 20)
        ):
            with self.subTest(probabilidad=probabilidad):

                config = replace(
                    self.config,
                    probabilidad_incidente=probabilidad
                )

                generador = Mock()
                generador.randint.side_effect = [220, 20]
                generador.random.return_value = 0.5

                resultado = Simulador(
                    config
                ).simular_ruta(ruta, generador)

                self.assertEqual(
                    resultado.retraso_total_minutos,
                    retraso
                )

    def test_23_dias_lote_10(self):

        config = replace(
            self.config,
            dias=23,
            tamano_lote=10
        )

        ejecutor = EjecutorSecuencial(config)

        resultados = ejecutor.ejecutar()

        self.assertEqual(
            resultados.dias_completados, 23
        )

        self.assertEqual(
            resultados.total_entregas, 276
        )

        self.assertEqual(
            ejecutor.siguiente_dia, 23
        )

        self.assertEqual(
            ejecutor.estado, "completa"
        )

        self.assertEqual(
            ejecutor.progreso, 100.0
        )

    def test_combinacion_acumuladores(self):

        simulador = Simulador(self.config)

        total = AcumuladorResultados()
        lote_a = AcumuladorResultados()
        lote_b = AcumuladorResultados()

        for dia in range(23):

            jornada = simulador.simular_jornada(dia)

            total.agregar_jornada(jornada)

            if dia < 10:
                lote_a.agregar_jornada(jornada)
            else:
                lote_b.agregar_jornada(jornada)

        lote_a.combinar(lote_b)

        self.assertEqual(total, lote_a)

    def test_indicadores_sin_datos(self):

        acumulador = AcumuladorResultados()

        indicadores = acumulador.indicadores()

        self.assertIsNone(
            indicadores["entregas_puntuales_pct"]
        )

        self.assertIsNone(
            indicadores["jornadas_puntuales_pct"]
        )

        self.assertIsNone(
            indicadores["costo_promedio_diario_usd"]
        )

        self.assertIsNone(
            acumulador.cumple_meta(
                0.95, 100, "cancelada"
            )
        )

    def test_cancelacion_secuencial(self):

        config = replace(self.config, dias=100)

        ejecutor = EjecutorSecuencial(config)

        ejecutor.iniciar()
        ejecutor.avanzar(10)
        ejecutor.cancelar()
        ejecutor.avanzar(10)

        self.assertEqual(
            ejecutor.estado, "cancelada"
        )

        self.assertEqual(
            ejecutor.resultados.dias_completados, 10
        )

        self.assertEqual(
            ejecutor.resultados.total_entregas, 120
        )

        self.assertIsNone(
            ejecutor.resultados.cumple_meta(
                config.meta_jornadas_puntuales,
                config.dias,
                ejecutor.estado
            )
        )

    def test_consistencia_costos(self):

        config = replace(self.config, dias=100)

        resultado = EjecutorSecuencial(
            config
        ).ejecutar()

        costo_esperado = (
            100 * config.costo_base_diario
            + resultado.entregas_tardias
            * config.penalizacion_entrega_tardia_usd
        )

        self.assertEqual(
            resultado.costo_total_usd,
            costo_esperado
        )


if __name__ == "__main__":
    unittest.main()
