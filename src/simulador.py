import random

from src.configuracion import Configuracion
from src.modelos import Ruta, ResultadoRuta, ResultadoJornada


class Simulador:
    """Simulador Monte Carlo de distribucion urbana."""

    def __init__(self, configuracion: Configuracion):
        self.config = configuracion

    def simular_ruta(
        self,
        ruta: Ruta,
        generador: random.Random
    ) -> ResultadoRuta:
        """Simula las entregas de un vehiculo."""

        reloj = self.config.hora_salida

        puntuales = 0
        tardias = 0
        retraso_total = 0

        for parada in ruta.paradas:

            # Sorteo 1: tiempo de viaje.
            viaje = generador.randint(
                parada.viaje_min_minutos,
                parada.viaje_max_minutos
            )

            # Sorteo 2: ocurrencia del incidente.
            valor_incidente = generador.random()

            incidente = (
                valor_incidente
                < self.config.probabilidad_incidente
            )

            demora = (
                self.config.demora_incidente_minutos
                if incidente else 0
            )

            # Sorteo 3: tiempo de descarga.
            descarga = generador.randint(
                self.config.descarga_min_minutos,
                self.config.descarga_max_minutos
            )

            # Hora de finalizacion de la entrega.
            reloj += viaje + demora + descarga

            # Calculo del retraso.
            retraso = max(
                0,
                reloj - self.config.hora_limite
            )

            retraso_total += retraso

            if reloj <= self.config.hora_limite:
                puntuales += 1
            else:
                tardias += 1

        return ResultadoRuta(
            vehiculo_id=ruta.vehiculo_id,
            entregas_puntuales=puntuales,
            entregas_tardias=tardias,
            retraso_total_minutos=retraso_total
        )

    def simular_jornada(
        self,
        id_dia: int
    ) -> ResultadoJornada:
        """Simula una jornada completa de ambos vehiculos."""

        if type(id_dia) is not int or id_dia < 0:
            raise ValueError(
                "El identificador del dia debe ser entero >= 0."
            )

        # Generador independiente por escenario.
        generador = random.Random(
            self.config.semilla_base + id_dia
        )

        # Se conserva el orden V1 y V2 del JSON.
        resultados_rutas = tuple(
            self.simular_ruta(ruta, generador)
            for ruta in self.config.rutas
        )

        total_tardias = sum(
            ruta.entregas_tardias
            for ruta in resultados_rutas
        )

        costo = (
            self.config.costo_base_diario
            + total_tardias
            * self.config.penalizacion_entrega_tardia_usd
        )

        return ResultadoJornada(
            id_dia=id_dia,
            rutas=resultados_rutas,
            costo_total_usd=costo
        )
