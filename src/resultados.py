from dataclasses import dataclass, field

from src.modelos import ResultadoJornada


@dataclass
class AcumuladorResultados:
    """Consolida resultados de jornadas y lotes."""

    dias_completados: int = 0
    jornadas_puntuales: int = 0

    entregas_puntuales: int = 0
    entregas_tardias: int = 0

    retraso_total_minutos: int = 0
    costo_total_usd: int = 0

    puntuales_por_ruta: dict[str, int] = field(
        default_factory=dict
    )

    tardias_por_ruta: dict[str, int] = field(
        default_factory=dict
    )

    @property
    def total_entregas(self):
        return (
            self.entregas_puntuales
            + self.entregas_tardias
        )

    def agregar_jornada(
        self,
        jornada: ResultadoJornada
    ):
        """Agrega una jornada completa."""

        self.dias_completados += 1

        self.jornadas_puntuales += int(
            jornada.jornada_puntual
        )

        self.entregas_puntuales += (
            jornada.entregas_puntuales
        )

        self.entregas_tardias += (
            jornada.entregas_tardias
        )

        self.retraso_total_minutos += (
            jornada.retraso_total_minutos
        )

        self.costo_total_usd += (
            jornada.costo_total_usd
        )

        for ruta in jornada.rutas:

            identificador = ruta.vehiculo_id

            self.puntuales_por_ruta[identificador] = (
                self.puntuales_por_ruta.get(
                    identificador, 0
                )
                + ruta.entregas_puntuales
            )

            self.tardias_por_ruta[identificador] = (
                self.tardias_por_ruta.get(
                    identificador, 0
                )
                + ruta.entregas_tardias
            )

    def combinar(self, otro):
        """Combina los acumuladores de diferentes lotes."""

        self.dias_completados += otro.dias_completados
        self.jornadas_puntuales += otro.jornadas_puntuales

        self.entregas_puntuales += otro.entregas_puntuales
        self.entregas_tardias += otro.entregas_tardias

        self.retraso_total_minutos += (
            otro.retraso_total_minutos
        )

        self.costo_total_usd += otro.costo_total_usd

        for ruta, cantidad in otro.puntuales_por_ruta.items():
            self.puntuales_por_ruta[ruta] = (
                self.puntuales_por_ruta.get(ruta, 0)
                + cantidad
            )

        for ruta, cantidad in otro.tardias_por_ruta.items():
            self.tardias_por_ruta[ruta] = (
                self.tardias_por_ruta.get(ruta, 0)
                + cantidad
            )

    def indicadores(self):
        """Calcula los indicadores empresariales."""

        if self.dias_completados == 0:
            return {
                "entregas_puntuales_pct": None,
                "jornadas_puntuales_pct": None,
                "retraso_promedio_minutos": None,
                "costo_promedio_diario_usd": None,
                "rutas": {}
            }

        resultados_rutas = {}

        for ruta in sorted(self.puntuales_por_ruta):

            puntuales = self.puntuales_por_ruta[ruta]
            tardias = self.tardias_por_ruta.get(ruta, 0)

            total = puntuales + tardias

            resultados_rutas[ruta] = {
                "puntuales": puntuales,
                "tardias": tardias,
                "puntualidad_pct": (
                    100 * puntuales / total
                    if total else None
                )
            }

        return {
            "entregas_puntuales_pct": (
                100 * self.entregas_puntuales
                / self.total_entregas
            ),
            "jornadas_puntuales_pct": (
                100 * self.jornadas_puntuales
                / self.dias_completados
            ),
            "retraso_promedio_minutos": (
                self.retraso_total_minutos
                / self.total_entregas
            ),
            "costo_promedio_diario_usd": (
                self.costo_total_usd
                / self.dias_completados
            ),
            "rutas": resultados_rutas
        }

    def cumple_meta(self, meta, dias_solicitados, estado):
        """Evalua la meta solo en ejecuciones completas."""

        if (
            estado != "completa"
            or self.dias_completados == 0
            or self.dias_completados != dias_solicitados
        ):
            return None

        return (
            self.jornadas_puntuales
            / self.dias_completados
        ) >= meta
