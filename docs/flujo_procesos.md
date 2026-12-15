
# Flujo de ejecución y comunicación entre procesos

## 1. Arquitectura del procesamiento paralelo

La unidad de paralelización es la jornada completa.

Cada jornada incluye las dos rutas y las doce entregas.
Los lotes agrupan jornadas independientes y los trabajadores
consumen dinámicamente los lotes disponibles.

```mermaid
flowchart TD
    A[Usuario] --> B[Interfaz Tkinter]
    J[Archivo JSON] --> C[Configuracion]
    B --> C
    C --> D{Modo de ejecucion}

    D -->|Secuencial| E[EjecutorSecuencial]
    E --> F[Simulador]
    F --> G[AcumuladorResultados]

    D -->|Multiproceso| H[EjecutorMultiproceso]
    H --> I[Contexto spawn]
    I --> Q[Cola de tareas]
    I --> V[Evento de cancelacion]

    Q --> P1[Trabajador 1]
    Q --> P2[Trabajador 2]
    Q --> PN[Trabajador N]

    V -.-> P1
    V -.-> P2
    V -.-> PN

    P1 --> R[Cola de resultados]
    P2 --> R
    PN --> R

    R --> H
    H --> G
    G --> K[Indicadores empresariales]
    K --> B
    B --> M[Registro experimental]
    M --> N[CSV y graficas]
```

## 2. Secuencia de comunicación

```mermaid
sequenceDiagram
    participant GUI as Interfaz Tkinter
    participant C as Coordinador
    participant T as Cola de tareas
    participant W as Trabajador
    participant R as Cola de resultados

    GUI->>C: iniciar()
    C->>C: Crear contexto spawn
    C->>C: Crear colas, evento y procesos

    loop Mientras existan jornadas
        GUI->>C: avanzar()
        C->>T: put_nowait(lote)
        T->>W: get(timeout)
        W->>W: Simular jornadas completas
        W->>R: resultado, PID, lote, acumulador
        R-->>C: get_nowait()
        C->>C: Validar y consolidar
        C-->>GUI: Actualizar progreso
    end

    C->>T: Centinela None
    T->>W: None
    W->>R: salida, PID
    R-->>C: Confirmacion de salida
    C->>C: Verificar procesos finalizados
    C->>C: Drenar resultados pendientes
    C->>C: join y validar lotes
    C->>C: Cerrar colas y procesos
    C-->>GUI: Estado final e indicadores
```

## 3. Mensajes intercambiados

| Canal | Mensaje | Finalidad |
|---|---|---|
| Cola de tareas | Lote(id_lote, inicio, fin) | Asignar jornadas |
| Cola de tareas | None | Centinela de finalización |
| Cola de resultados | ("resultado", pid, id_lote, acumulador) | Entregar resultados parciales |
| Cola de resultados | ("error", pid, detalle) | Notificar errores |
| Cola de resultados | ("salida", pid) | Confirmar salida del trabajador |
| Event | set() | Solicitar cancelación cooperativa |

## 4. Distribución de lotes

Para 23 jornadas y un tamaño de lote de 10:

| Lote | Inicio inclusivo | Fin exclusivo | Jornadas |
|---|---:|---:|---:|
| 0 | 0 | 10 | 10 |
| 1 | 10 | 20 | 10 |
| 2 | 20 | 23 | 3 |

Total: 23 jornadas y 276 entregas.

El último lote se ajusta a las jornadas restantes para evitar
procesar identificadores fuera del intervalo solicitado.

## 5. Cancelación cooperativa

```mermaid
flowchart TD
    A[Usuario solicita cancelar o cerrar] --> B[Activar Event]
    B --> C[Detener envio de nuevos lotes]
    C --> D[Trabajadores verifican evento]
    D --> E[Conservar jornadas completas]
    E --> F[Enviar acumuladores parciales]
    F --> G[Enviar confirmacion de salida]
    G --> H[Coordinador recibe mensajes]
    H --> I{Todos los procesos finalizaron}
    I -->|No| H
    I -->|Si| J[Drenar resultados pendientes]
    J --> K[Join de procesos]
    K --> L[Cerrar colas y procesos]
    L --> M{Existen errores}
    M -->|Si| N[Estado fallida]
    M -->|No| O[Estado cancelada]
    N --> P[Presentar resultados parciales]
    O --> P
```

## 6. Gestión de errores

El coordinador comprueba:

- PID conocido.
- Identificador de lote válido.
- Ausencia de lotes duplicados.
- Cantidad válida de jornadas por lote.
- Cantidad correcta de entregas.
- Confirmaciones de salida.
- Códigos de salida de los trabajadores.
- Ausencia de lotes faltantes en ejecuciones normales.

Cuando se detecta un error se activa el evento compartido,
se detiene la distribución de nuevas tareas y se continúa
con la recuperación de resultados y el cierre de recursos.

La ejecución se identifica como fallida y no como completa.

## 7. Prevención de bloqueos

La interfaz gráfica utiliza llamadas periódicas para
coordinar la ejecución y actualizar la presentación.

El envío de tareas utiliza put_nowait() y la recepción
de resultados utiliza get_nowait().

Los trabajadores utilizan get() con tiempo de espera
limitado para poder comprobar el evento de cancelación.

El coordinador no ejecuta join() sobre trabajadores activos
antes de drenar sus resultados.

Una vez finalizados los productores, se reciben los mensajes
pendientes, se validan los resultados y se liberan los recursos.

No se utiliza Queue.empty() ni Queue.qsize() como condición
de finalización.

## 8. Justificación del paralelismo

Los vehículos forman parte del modelo de distribución.

Las jornadas son escenarios independientes.

Los lotes agrupan jornadas para reducir la frecuencia de
comunicación entre procesos.

Los trabajadores son procesos del sistema operativo que
ejecutan las jornadas asignadas.

Por tanto, la cantidad de vehículos no determina la cantidad
de trabajadores del procesamiento paralelo.
