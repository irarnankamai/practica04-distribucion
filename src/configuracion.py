import json
import math

from dataclasses import dataclass
from pathlib import Path

from src.modelos import Parada, Ruta


def validar_entero(valor, nombre, minimo=0):
    """Valida un numero entero con limite inferior."""

    if type(valor) is not int or valor < minimo:
        raise ValueError(
            f"{nombre} debe ser un entero >= {minimo}."
        )

    return valor


def validar_probabilidad(valor, nombre):
    """Valida un valor numerico entre cero y uno."""

    if (
        type(valor) not in (int, float)
        or not math.isfinite(valor)
        or not 0 <= valor <= 1
    ):
        raise ValueError(
            f"{nombre} debe estar entre 0 y 1."
        )

    return float(valor)


def validar_texto(valor, nombre):
    """Valida una cadena no vacia."""

    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(
            f"{nombre} debe ser un texto no vacio."
        )

    return valor


def convertir_hora(hora):
    """Convierte HH:MM a minutos desde medianoche."""

    if (
        not isinstance(hora, str)
        or len(hora) != 5
        or hora[2] != ":"
        or not hora[:2].isdigit()
        or not hora[3:].isdigit()
    ):
        raise ValueError(
            f"Horario invalido: {hora}. Use HH:MM."
        )

    horas = int(hora[:2])
    minutos = int(hora[3:])

    if not 0 <= horas <= 23 or not 0 <= minutos <= 59:
        raise ValueError(f"Horario invalido: {hora}.")

    return horas * 60 + minutos


@dataclass(frozen=True, slots=True)
class Configuracion:
    """Configuracion completa del modelo de distribucion."""

    descripcion: str
    hora_salida: int
    hora_limite: int

    descarga_min_minutos: int
    descarga_max_minutos: int

    probabilidad_incidente: float
    demora_incidente_minutos: int

    costo_vehiculo_usd: int
    penalizacion_entrega_tardia_usd: int

    meta_jornadas_puntuales: float

    dias: int
    semilla_base: int
    trabajadores: int
    tamano_lote: int

    rutas: tuple[Ruta, ...]

    def __post_init__(self):
        """Valida la configuracion al crearla."""

        validar_texto(self.descripcion, "Descripcion")

        validar_entero(self.dias, "Dias", 1)
        validar_entero(self.semilla_base, "Semilla", 0)
        validar_entero(self.trabajadores, "Trabajadores", 1)
        validar_entero(self.tamano_lote, "Lote", 1)

        validar_probabilidad(
            self.probabilidad_incidente,
            "Probabilidad de incidente"
        )

        validar_probabilidad(
            self.meta_jornadas_puntuales,
            "Meta de jornadas puntuales"
        )

        validar_entero(
            self.demora_incidente_minutos,
            "Demora por incidente"
        )

        validar_entero(
            self.descarga_min_minutos,
            "Descarga minima"
        )

        validar_entero(
            self.descarga_max_minutos,
            "Descarga maxima"
        )

        validar_entero(
            self.costo_vehiculo_usd,
            "Costo por vehiculo"
        )

        validar_entero(
            self.penalizacion_entrega_tardia_usd,
            "Penalizacion"
        )

        validar_entero(self.hora_salida, "Hora de salida")
        validar_entero(self.hora_limite, "Hora limite")

        if not 0 <= self.hora_salida < self.hora_limite < 1440:
            raise ValueError("Los horarios son invalidos.")

        if self.descarga_min_minutos > self.descarga_max_minutos:
            raise ValueError(
                "El rango de descarga es invalido."
            )

        self.validar_rutas()

    def validar_rutas(self):
        """Comprueba la estructura del caso de distribucion."""

        if len(self.rutas) != 2:
            raise ValueError(
                "El caso debe contener exactamente dos rutas."
            )

        if tuple(r.vehiculo_id for r in self.rutas) != ("V1", "V2"):
            raise ValueError(
                "Las rutas deben estar ordenadas como V1 y V2."
            )

        clientes = set()

        for ruta in self.rutas:

            if len(ruta.paradas) != 6:
                raise ValueError(
                    f"{ruta.vehiculo_id} debe tener seis paradas."
                )

            origen_esperado = "DEP"

            for parada in ruta.paradas:

                validar_texto(
                    parada.cliente_id,
                    "Identificador del cliente"
                )

                validar_texto(
                    parada.origen_id,
                    "Identificador del origen"
                )

                if parada.cliente_id == "DEP":
                    raise ValueError(
                        "El deposito no puede ser un cliente."
                    )

                if parada.cliente_id in clientes:
                    raise ValueError(
                        f"Cliente duplicado: {parada.cliente_id}"
                    )

                if parada.origen_id != origen_esperado:
                    raise ValueError(
                        f"Origen incorrecto en {parada.cliente_id}."
                    )

                validar_entero(
                    parada.viaje_min_minutos,
                    "Viaje minimo"
                )

                validar_entero(
                    parada.viaje_max_minutos,
                    "Viaje maximo"
                )

                if (
                    parada.viaje_min_minutos
                    > parada.viaje_max_minutos
                ):
                    raise ValueError(
                        f"Rango invalido en {parada.cliente_id}."
                    )

                clientes.add(parada.cliente_id)
                origen_esperado = parada.cliente_id

        if len(clientes) != 12:
            raise ValueError(
                "Deben existir 12 clientes diferentes."
            )

    @property
    def total_vehiculos(self):
        return len(self.rutas)

    @property
    def entregas_por_jornada(self):
        return sum(
            len(ruta.paradas)
            for ruta in self.rutas
        )

    @property
    def costo_base_diario(self):
        return self.total_vehiculos * self.costo_vehiculo_usd

    @classmethod
    def cargar_json(cls, archivo):
        """Carga la configuracion desde un archivo JSON."""

        ruta_archivo = Path(archivo)

        try:
            with ruta_archivo.open(
                "r", encoding="utf-8"
            ) as archivo_json:
                datos = json.load(archivo_json)

        except FileNotFoundError as error:
            raise ValueError(
                f"No se encontro el archivo: {ruta_archivo}"
            ) from error

        except json.JSONDecodeError as error:
            raise ValueError(
                f"JSON invalido: {error}"
            ) from error

        except (OSError, UnicodeError) as error:
            raise ValueError(
                f"No se pudo leer el archivo: {error}"
            ) from error

        try:
            if not isinstance(datos, dict):
                raise ValueError(
                    "El JSON debe contener un objeto principal."
                )

            rutas = tuple(
                Ruta(
                    vehiculo_id=ruta["vehiculo_id"],
                    paradas=tuple(
                        Parada(
                            cliente_id=p["cliente_id"],
                            origen_id=p["origen_id"],
                            viaje_min_minutos=p[
                                "viaje_min_minutos"
                            ],
                            viaje_max_minutos=p[
                                "viaje_max_minutos"
                            ]
                        )
                        for p in ruta["paradas"]
                    )
                )
                for ruta in datos["rutas"]
            )

            return cls(
                descripcion=datos["descripcion"],
                hora_salida=convertir_hora(
                    datos["hora_salida"]
                ),
                hora_limite=convertir_hora(
                    datos["hora_limite"]
                ),
                descarga_min_minutos=datos[
                    "descarga_min_minutos"
                ],
                descarga_max_minutos=datos[
                    "descarga_max_minutos"
                ],
                probabilidad_incidente=datos[
                    "probabilidad_incidente"
                ],
                demora_incidente_minutos=datos[
                    "demora_incidente_minutos"
                ],
                costo_vehiculo_usd=datos[
                    "costo_vehiculo_usd"
                ],
                penalizacion_entrega_tardia_usd=datos[
                    "penalizacion_entrega_tardia_usd"
                ],
                meta_jornadas_puntuales=datos[
                    "meta_jornadas_puntuales"
                ],
                dias=datos["dias"],
                semilla_base=datos["semilla_base"],
                trabajadores=datos["trabajadores"],
                tamano_lote=datos["tamano_lote"],
                rutas=rutas
            )

        except KeyError as error:
            raise ValueError(
                f"Falta un campo obligatorio: {error}"
            ) from error

        except TypeError as error:
            raise ValueError(
                f"Estructura JSON incorrecta: {error}"
            ) from error
