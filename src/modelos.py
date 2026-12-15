from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Parada:
    """Representa una parada dentro de una ruta."""

    cliente_id: str
    origen_id: str
    viaje_min_minutos: int
    viaje_max_minutos: int


@dataclass(frozen=True, slots=True)
class Ruta:
    """Representa un vehiculo y sus paradas ordenadas."""

    vehiculo_id: str
    paradas: tuple[Parada, ...]


@dataclass(frozen=True, slots=True)
class ResultadoRuta:
    """Resultados obtenidos por un vehiculo."""

    vehiculo_id: str
    entregas_puntuales: int
    entregas_tardias: int
    retraso_total_minutos: int

    @property
    def total_entregas(self) -> int:
        return self.entregas_puntuales + self.entregas_tardias


@dataclass(frozen=True, slots=True)
class ResultadoJornada:
    """Resultado completo de una jornada simulada."""

    id_dia: int
    rutas: tuple[ResultadoRuta, ...]
    costo_total_usd: int

    @property
    def entregas_puntuales(self) -> int:
        return sum(
            ruta.entregas_puntuales
            for ruta in self.rutas
        )

    @property
    def entregas_tardias(self) -> int:
        return sum(
            ruta.entregas_tardias
            for ruta in self.rutas
        )

    @property
    def total_entregas(self) -> int:
        return self.entregas_puntuales + self.entregas_tardias

    @property
    def retraso_total_minutos(self) -> int:
        return sum(
            ruta.retraso_total_minutos
            for ruta in self.rutas
        )

    @property
    def jornada_puntual(self) -> bool:
        return (
            self.total_entregas > 0
            and self.entregas_tardias == 0
        )
