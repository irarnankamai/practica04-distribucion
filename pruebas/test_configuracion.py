import json
import tempfile
import unittest

from dataclasses import replace
from pathlib import Path

from src.configuracion import Configuracion, convertir_hora


ARCHIVO_JSON = (
    Path(__file__).resolve().parents[1]
    / "datos"
    / "caso_distribucion.json"
)


class TestConfiguracion(unittest.TestCase):

    def setUp(self):
        self.config = Configuracion.cargar_json(ARCHIVO_JSON)

    def test_configuracion_original(self):
        self.assertEqual(self.config.dias, 10000)
        self.assertEqual(self.config.semilla_base, 2026)
        self.assertEqual(self.config.trabajadores, 2)
        self.assertEqual(self.config.tamano_lote, 100)

    def test_vehiculos_y_entregas(self):
        self.assertEqual(self.config.total_vehiculos, 2)
        self.assertEqual(self.config.entregas_por_jornada, 12)

    def test_horarios(self):
        self.assertEqual(self.config.hora_salida, 480)
        self.assertEqual(self.config.hora_limite, 720)

    def test_costo_base(self):
        self.assertEqual(self.config.costo_base_diario, 120)

    def test_probabilidades_extremas(self):
        for probabilidad in (0.0, 1.0):
            with self.subTest(probabilidad=probabilidad):
                nueva = replace(
                    self.config,
                    probabilidad_incidente=probabilidad
                )
                self.assertEqual(
                    nueva.probabilidad_incidente,
                    probabilidad
                )

    def test_probabilidad_invalida(self):
        for valor in (-0.1, 1.1, float("nan")):
            with self.subTest(valor=valor):
                with self.assertRaises(ValueError):
                    replace(
                        self.config,
                        probabilidad_incidente=valor
                    )

    def test_dias_invalidos(self):
        for valor in (0, -1, 1.5, True):
            with self.subTest(valor=valor):
                with self.assertRaises(ValueError):
                    replace(self.config, dias=valor)

    def test_semilla_invalida(self):
        with self.assertRaises(ValueError):
            replace(self.config, semilla_base=-1)

    def test_trabajadores_invalidos(self):
        with self.assertRaises(ValueError):
            replace(self.config, trabajadores=0)

    def test_lote_invalido(self):
        with self.assertRaises(ValueError):
            replace(self.config, tamano_lote=0)

    def test_demora_invalida(self):
        with self.assertRaises(ValueError):
            replace(
                self.config,
                demora_incidente_minutos=-1
            )

    def test_hora_invalida(self):
        with self.assertRaises(ValueError):
            convertir_hora("25:00")

    def test_archivo_inexistente(self):
        with tempfile.TemporaryDirectory() as carpeta:
            archivo = Path(carpeta) / "inexistente.json"

            with self.assertRaises(ValueError):
                Configuracion.cargar_json(archivo)

    def test_json_invalido(self):
        with tempfile.TemporaryDirectory() as carpeta:
            archivo = Path(carpeta) / "invalido.json"

            archivo.write_text(
                "{ json incorrecto",
                encoding="utf-8"
            )

            with self.assertRaises(ValueError):
                Configuracion.cargar_json(archivo)

    def test_campo_faltante(self):
        with tempfile.TemporaryDirectory() as carpeta:
            archivo = Path(carpeta) / "incompleto.json"

            archivo.write_text(
                "{}",
                encoding="utf-8"
            )

            with self.assertRaises(ValueError):
                Configuracion.cargar_json(archivo)

    def test_cliente_duplicado(self):
        datos = json.loads(
            ARCHIVO_JSON.read_text(encoding="utf-8")
        )

        datos["rutas"][1]["paradas"][0]["cliente_id"] = "R01"

        with tempfile.TemporaryDirectory() as carpeta:
            archivo = Path(carpeta) / "duplicado.json"

            archivo.write_text(
                json.dumps(datos),
                encoding="utf-8"
            )

            with self.assertRaises(ValueError):
                Configuracion.cargar_json(archivo)


if __name__ == "__main__":
    unittest.main()
