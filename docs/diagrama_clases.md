
# Diagrama de clases UML

## 1. Arquitectura orientada a objetos

La aplicación separa las responsabilidades de configuración,
modelado, simulación, acumulación, ejecución y presentación.

```mermaid
classDiagram
    direction TB

    class Parada {
        +str cliente_id
        +str origen_id
        +int viaje_min_minutos
        +int viaje_max_minutos
    }

    class Ruta {
        +str vehiculo_id
        +tuple paradas
    }

    class Configuracion {
        +str descripcion
        +int hora_salida
        +int hora_limite
        +int descarga_min_minutos
        +int descarga_max_minutos
        +float probabilidad_incidente
        +int demora_incidente_minutos
        +int costo_vehiculo_usd
        +int penalizacion_entrega_tardia_usd
        +float meta_jornadas_puntuales
        +int dias
        +int semilla_base
        +int trabajadores
        +int tamano_lote
        +tuple rutas
        +cargar_json(archivo)
        +validar_rutas()
    }

    class ResultadoRuta {
        +str vehiculo_id
        +int entregas_puntuales
        +int entregas_tardias
        +int retraso_total_minutos
        +total_entregas
    }

    class ResultadoJornada {
        +int id_dia
        +tuple rutas
        +int costo_total_usd
        +entregas_puntuales
        +entregas_tardias
        +total_entregas
        +retraso_total_minutos
        +jornada_puntual
    }

    class Simulador {
        +Configuracion config
        +simular_ruta(ruta, generador)
        +simular_jornada(id_dia)
    }

    class AcumuladorResultados {
        +int dias_completados
        +int jornadas_puntuales
        +int entregas_puntuales
        +int entregas_tardias
        +int retraso_total_minutos
        +int costo_total_usd
        +dict puntuales_por_ruta
        +dict tardias_por_ruta
        +agregar_jornada(jornada)
        +combinar(otro)
        +indicadores()
        +cumple_meta(meta, dias_solicitados, estado)
    }

    class Lote {
        +int id_lote
        +int inicio
        +int fin
        +cantidad
    }

    class EjecutorSecuencial {
        +Configuracion config
        +Simulador simulador
        +AcumuladorResultados resultados
        +str estado
        +iniciar()
        +avanzar(max_dias)
        +cancelar()
        +finalizar(estado)
        +ejecutar()
        +segundos
        +progreso
    }

    class EjecutorMultiproceso {
        +Configuracion config
        +AcumuladorResultados resultados
        +list procesos
        +cola_tareas
        +cola_resultados
        +evento_cancelar
        +dict lotes_enviados
        +dict lotes_recibidos
        +bool recursos_cerrados
        +iniciar()
        +avanzar()
        +cancelar()
        +ejecutar()
        -_despachar()
        -_recibir()
        -_procesar_mensaje(mensaje)
        -_finalizar()
        +segundos
        +progreso
        +trabajadores_vivos
    }

    class RegistroEjecucion {
        <<registro>>
    }

    class RegistroExperimentos {
        +leer_mediciones()
        +guardar_entorno(aplicacion)
        +es_medicion_valida(registro)
        +guardar_medicion(registro)
        +generar_resumen()
    }

    class AplicacionGUI {
        +leer_configuracion(modo)
        +iniciar(modo)
        +procesar()
        +actualizar_pantalla()
        +cancelar()
        +finalizar_ejecucion()
        +actualizar_comparacion()
        +cerrar_ventana()
    }

    Configuracion "1" *-- "2" Ruta
    Ruta "1" *-- "6" Parada
    ResultadoJornada "1" *-- "2" ResultadoRuta

    Simulador --> Configuracion
    Simulador ..> Ruta
    Simulador ..> ResultadoRuta : genera
    Simulador ..> ResultadoJornada : genera

    AcumuladorResultados ..> ResultadoJornada : acumula

    EjecutorSecuencial --> Configuracion
    EjecutorSecuencial --> Simulador
    EjecutorSecuencial *-- AcumuladorResultados

    EjecutorMultiproceso --> Configuracion
    EjecutorMultiproceso *-- AcumuladorResultados
    EjecutorMultiproceso --> Lote : distribuye
    EjecutorMultiproceso ..> Simulador : mediante trabajador

    AplicacionGUI --> Configuracion
    AplicacionGUI --> EjecutorSecuencial
    AplicacionGUI --> EjecutorMultiproceso
    AplicacionGUI --> RegistroEjecucion
    AplicacionGUI --> RegistroExperimentos

    RegistroExperimentos ..> RegistroEjecucion
```

## 2. Responsabilidades

| Clase | Responsabilidad |
|---|---|
| Parada | Representa una entrega y su intervalo de viaje |
| Ruta | Agrupa las paradas de un vehículo |
| Configuracion | Carga y valida los parámetros del modelo |
| ResultadoRuta | Almacena los resultados de un vehículo |
| ResultadoJornada | Representa el resultado completo de un escenario |
| Simulador | Ejecuta la lógica Monte Carlo |
| AcumuladorResultados | Consolida resultados e indicadores |
| Lote | Identifica un intervalo de jornadas |
| EjecutorSecuencial | Coordina la ejecución sin trabajadores |
| EjecutorMultiproceso | Coordina procesos, tareas y resultados |
| RegistroEjecucion | Representa una ejecución para su registro y comparación |
| RegistroExperimentos | Gestiona las mediciones experimentales |
| AplicacionGUI | Gestiona la presentación y las acciones del usuario |

## 3. Justificación del diseño

La separación de responsabilidades permite reutilizar la misma
lógica de simulación en los modos secuencial y multiproceso.

El simulador no depende de los componentes gráficos, lo que
facilita las pruebas automatizadas y evita duplicar la lógica
del modelo.

Los acumuladores permiten transmitir resultados parciales
sin almacenar individualmente todas las jornadas.

## 4. Alternativa de diseño

Una alternativa sería implementar un ejecutor único con
diferentes estrategias de ejecución mediante una interfaz común.

Sin embargo, se utilizaron ejecutores independientes para
separar claramente la coordinación secuencial de la gestión
de procesos, colas, eventos y cierre de recursos.

Ambos ejecutores reutilizan el mismo simulador y la misma
estructura de acumulación, manteniendo la equivalencia.

## 5. Consideraciones

El diagrama presenta las clases y operaciones principales,
sin incluir todos los atributos auxiliares de la interfaz.

La función trabajador() no se representa como una clase,
porque corresponde a una función de nivel de módulo
ejecutada por multiprocessing.Process.
