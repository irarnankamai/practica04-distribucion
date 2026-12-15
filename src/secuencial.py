from time import perf_counter

from src.configuracion import Configuracion
from src.simulador import Simulador
from src.resultados import AcumuladorResultados


class EjecutorSecuencial:
    """Ejecuta escenarios sin procesos trabajadores."""

    def __init__(self, configuracion: Configuracion):

        self.config = configuracion
        self.simulador = None
        self.resultados = AcumuladorResultados()

        self.siguiente_dia = 0

        self.estado = "pendiente"

        self.tiempo_inicio = None
        self.tiempo_fin = None

    def iniciar(self):
        """Inicia la medicion y prepara la simulacion."""

        if self.estado != "pendiente":
            raise RuntimeError(
                "La ejecucion ya fue iniciada."
            )

        self.tiempo_inicio = perf_counter()

        self.simulador = Simulador(self.config)

        self.estado = "ejecutando"

    def avanzar(self, max_dias=100):
        """Procesa un bloque corto de jornadas."""

        if self.estado != "ejecutando":
            return

        if type(max_dias) is not int or max_dias < 1:
            raise ValueError(
                "El bloque debe contener al menos un dia."
            )

        limite = min(
            self.siguiente_dia + max_dias,
            self.config.dias
        )

        try:
            while self.siguiente_dia < limite:

                jornada = self.simulador.simular_jornada(
                    self.siguiente_dia
                )

                self.resultados.agregar_jornada(jornada)

                self.siguiente_dia += 1

            if self.siguiente_dia == self.config.dias:
                self.finalizar("completa")

        except Exception:
            self.finalizar("fallida")
            raise

    def cancelar(self):
        """Cancela conservando las jornadas completas."""

        if self.estado == "ejecutando":
            self.finalizar("cancelada")

    def finalizar(self, estado):
        """Finaliza la medicion."""

        self.tiempo_fin = perf_counter()
        self.estado = estado

    @property
    def segundos(self):

        if self.tiempo_inicio is None:
            return 0.0

        fin = (
            self.tiempo_fin
            if self.tiempo_fin is not None
            else perf_counter()
        )

        return fin - self.tiempo_inicio

    @property
    def progreso(self):
        return (
            100 * self.resultados.dias_completados
            / self.config.dias
        )

    def ejecutar(self):
        """Ejecuta completamente desde una terminal."""

        self.iniciar()

        while self.estado == "ejecutando":
            self.avanzar(
                min(self.config.tamano_lote, 100)
            )

        return self.resultados
