import multiprocessing as mp
import os
import traceback

from dataclasses import dataclass
from queue import Empty, Full
from time import perf_counter, sleep

from src.configuracion import Configuracion
from src.simulador import Simulador
from src.resultados import AcumuladorResultados


@dataclass(frozen=True, slots=True)
class Lote:
    """Identifica un intervalo de jornadas."""

    id_lote: int
    inicio: int
    fin: int

    @property
    def cantidad(self):
        return self.fin - self.inicio


def trabajador(config, tareas, respuestas, cancelar):
    """Funcion importable ejecutada por cada proceso."""

    pid = os.getpid()
    lote_actual = None
    acumulador = None

    try:
        simulador = Simulador(config)

        while True:

            try:
                lote = tareas.get(timeout=0.1)
            except Empty:
                if cancelar.is_set():
                    break
                continue

            # Centinela de finalizacion.
            if lote is None:
                break

            lote_actual = lote
            acumulador = AcumuladorResultados()

            for id_dia in range(lote.inicio, lote.fin):

                # Cancelacion entre jornadas completas.
                if cancelar.is_set():
                    break

                jornada = simulador.simular_jornada(
                    id_dia
                )

                acumulador.agregar_jornada(jornada)

            respuestas.put((
                "resultado",
                pid,
                lote.id_lote,
                acumulador
            ))

            lote_actual = None
            acumulador = None

            if cancelar.is_set():
                break

    except Exception:

        # Recuperar jornadas completas del lote actual.
        if lote_actual is not None and acumulador is not None:
            respuestas.put((
                "resultado",
                pid,
                lote_actual.id_lote,
                acumulador
            ))

        respuestas.put((
            "error",
            pid,
            traceback.format_exc()
        ))

        cancelar.set()

    finally:
        respuestas.put(("salida", pid))


class EjecutorMultiproceso:
    """Coordina trabajadores, lotes y resultados."""

    def __init__(self, configuracion: Configuracion):

        self.config = configuracion

        self.resultados = AcumuladorResultados()

        self.estado = "pendiente"

        self.tiempo_inicio = None
        self.tiempo_fin = None

        self.contexto = None
        self.cola_tareas = None
        self.cola_resultados = None
        self.evento_cancelar = None

        self.procesos = []

        self.pids = []
        self.pids_resultados = set()
        self.salidas = set()
        self.codigos_salida = {}

        self.lotes_enviados = {}
        self.lotes_recibidos = {}

        self.siguiente_dia = 0
        self.siguiente_lote = 0
        self.centinelas_enviados = 0

        self.errores = []

        self.cancelacion_solicitada = False
        self.recursos_cerrados = False

        self.total_lotes = (
            self.config.dias
            + self.config.tamano_lote - 1
        ) // self.config.tamano_lote

    def iniciar(self):
        """Crea recursos y trabajadores mediante spawn."""

        if self.estado != "pendiente":
            raise RuntimeError(
                "La ejecucion ya fue iniciada."
            )

        self.tiempo_inicio = perf_counter()
        self.estado = "ejecutando"

        try:
            self.contexto = mp.get_context("spawn")

            self.cola_tareas = self.contexto.Queue(
                maxsize=max(
                    2,
                    self.config.trabajadores * 2
                )
            )

            self.cola_resultados = (
                self.contexto.Queue()
            )

            self.evento_cancelar = (
                self.contexto.Event()
            )

            for numero in range(
                self.config.trabajadores
            ):

                proceso = self.contexto.Process(
                    target=trabajador,
                    args=(
                        self.config,
                        self.cola_tareas,
                        self.cola_resultados,
                        self.evento_cancelar
                    ),
                    name=f"Trabajador-{numero + 1}"
                )

                proceso.start()

                self.procesos.append(proceso)
                self.pids.append(proceso.pid)

        except Exception as error:

            self._registrar_error(
                f"Error al iniciar procesos: {error}"
            )

            if not self.procesos:
                self._finalizar()

    def _registrar_error(self, mensaje):

        self.errores.append(str(mensaje))

        if self.evento_cancelar is not None:
            self.evento_cancelar.set()

        self.estado = "finalizando"

    def _despachar(self):
        """Envia tareas sin bloquear el proceso principal."""

        if self.evento_cancelar.is_set():
            return

        max_envios = max(
            1,
            self.config.trabajadores * 2
        )

        for _ in range(max_envios):

            if self.evento_cancelar.is_set():
                return

            if self.siguiente_dia < self.config.dias:

                fin = min(
                    self.siguiente_dia
                    + self.config.tamano_lote,
                    self.config.dias
                )

                lote = Lote(
                    id_lote=self.siguiente_lote,
                    inicio=self.siguiente_dia,
                    fin=fin
                )

                try:
                    self.cola_tareas.put_nowait(lote)

                except Full:
                    return

                self.lotes_enviados[lote.id_lote] = lote

                self.siguiente_dia = fin
                self.siguiente_lote += 1

            elif (
                self.centinelas_enviados
                < len(self.procesos)
            ):

                try:
                    self.cola_tareas.put_nowait(None)

                except Full:
                    return

                self.centinelas_enviados += 1

            else:
                return

    def _procesar_mensaje(self, mensaje):
        """Valida y consolida mensajes de trabajadores."""

        tipo, pid, *datos = mensaje

        if pid not in self.pids:

            self._registrar_error(
                f"PID desconocido: {pid}"
            )
            return

        if tipo == "resultado":

            id_lote, acumulador = datos

            if id_lote not in self.lotes_enviados:

                self._registrar_error(
                    f"Lote desconocido: {id_lote}"
                )
                return

            if id_lote in self.lotes_recibidos:

                self._registrar_error(
                    f"Lote duplicado: {id_lote}"
                )
                return

            lote = self.lotes_enviados[id_lote]

            cantidad = acumulador.dias_completados

            if not 0 <= cantidad <= lote.cantidad:

                self._registrar_error(
                    f"Cantidad invalida en lote {id_lote}"
                )
                return

            if (
                acumulador.total_entregas
                != cantidad
                * self.config.entregas_por_jornada
            ):

                self._registrar_error(
                    f"Entregas invalidas en lote {id_lote}"
                )
                return

            self.lotes_recibidos[id_lote] = cantidad

            self.resultados.combinar(acumulador)

            self.pids_resultados.add(pid)

        elif tipo == "error":

            self._registrar_error(
                f"Error del trabajador {pid}:\n{datos[0]}"
            )

        elif tipo == "salida":

            self.salidas.add(pid)

        else:

            self._registrar_error(
                f"Mensaje desconocido: {tipo}"
            )

    def _recibir(self, max_mensajes=None):
        """Drena resultados sin esperar mensajes nuevos."""

        if self.cola_resultados is None:
            return

        cantidad = 0

        while (
            max_mensajes is None
            or cantidad < max_mensajes
        ):

            try:
                mensaje = (
                    self.cola_resultados.get_nowait()
                )

            except Empty:
                break

            self._procesar_mensaje(mensaje)
            cantidad += 1

    def avanzar(self):
        """Actualiza la ejecucion sin join bloqueante."""

        if self.estado not in (
            "ejecutando",
            "cancelando",
            "finalizando"
        ):
            return

        self._recibir(max_mensajes=200)

        # Detectar fallos inesperados de trabajadores.
        for proceso in self.procesos:

            codigo = proceso.exitcode

            if (
                codigo is not None
                and proceso.pid not in self.codigos_salida
            ):

                self.codigos_salida[proceso.pid] = codigo

                if codigo != 0:

                    self._registrar_error(
                        f"PID {proceso.pid} "
                        f"termino con codigo {codigo}"
                    )

        if all(
            not proceso.is_alive()
            for proceso in self.procesos
        ):

            # Los productores ya terminaron.
            self._recibir()

            self._finalizar()
            return

        if self.estado == "ejecutando":

            if self.evento_cancelar.is_set():
                self.estado = "finalizando"
            else:
                self._despachar()

    def cancelar(self):
        """Solicita cancelacion sin destruir procesos."""

        if self.estado == "ejecutando":

            self.cancelacion_solicitada = True

            self.estado = "cancelando"

            self.evento_cancelar.set()

    def _finalizar(self):
        """Verifica resultados y libera recursos."""

        for proceso in self.procesos:

            proceso.join()

            self.codigos_salida[proceso.pid] = (
                proceso.exitcode
            )

            if proceso.exitcode != 0:

                mensaje = (
                    f"PID {proceso.pid} "
                    f"termino con codigo {proceso.exitcode}"
                )

                if mensaje not in self.errores:
                    self.errores.append(mensaje)

        # Verificar confirmaciones de salida.
        faltan_salidas = (
            set(self.pids) - self.salidas
        )

        if faltan_salidas:

            self.errores.append(
                f"Faltan confirmaciones: {faltan_salidas}"
            )

        # Validar todos los lotes en una ejecucion normal.
        if (
            not self.cancelacion_solicitada
            and not self.errores
        ):

            esperados = set(range(self.total_lotes))

            recibidos = set(self.lotes_recibidos)

            faltantes = esperados - recibidos

            if faltantes:

                self.errores.append(
                    f"Lotes faltantes: {faltantes}"
                )

            for id_lote, cantidad in (
                self.lotes_recibidos.items()
            ):

                esperado = (
                    self.lotes_enviados[id_lote].cantidad
                )

                if cantidad != esperado:

                    self.errores.append(
                        f"Lote incompleto: {id_lote}"
                    )

            if (
                self.resultados.dias_completados
                != self.config.dias
            ):

                self.errores.append(
                    "Cantidad incorrecta de jornadas."
                )

        # Retirar tareas pendientes cuando los
        # trabajadores ya no consumen la cola.
        if self.cola_tareas is not None:

            # La cola es acotada. Se drena tambien
            # cualquier mensaje pendiente del feeder.
            while True:

                try:
                    self.cola_tareas.get(timeout=0.05)

                except Empty:
                    break

            self.cola_tareas.close()
            self.cola_tareas.join_thread()

        if self.cola_resultados is not None:

            self.cola_resultados.close()
            self.cola_resultados.join_thread()

        for proceso in self.procesos:
            proceso.close()

        self.recursos_cerrados = True

        if self.errores:
            self.estado = "fallida"

        elif self.cancelacion_solicitada:
            self.estado = "cancelada"

        else:
            self.estado = "completa"

        self.tiempo_fin = perf_counter()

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

    @property
    def trabajadores_vivos(self):

        if self.recursos_cerrados:
            return []

        return [
            proceso.pid
            for proceso in self.procesos
            if proceso.is_alive()
        ]

    def ejecutar(self):
        """Ejecucion completa para pruebas en terminal."""

        self.iniciar()

        while self.estado in (
            "ejecutando",
            "cancelando",
            "finalizando"
        ):

            self.avanzar()

            # Espera de coordinacion, no de simulacion.
            if not self.recursos_cerrados:
                sleep(0.001)

        return self.resultados
