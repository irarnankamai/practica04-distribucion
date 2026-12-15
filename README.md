
# SIMULACIÓN DE DISTRIBUCIÓN URBANA MEDIANTE MULTIPROCESSING

## UNIVERSIDAD POLITÉCNICA SALESIANA (UPS)

**Asignatura:** Computación Paralela  
**Práctica de laboratorio:** 04  
**Grupo:** B  
**Docente:** Ing. Gabriel Alejandro León Paredes, PhD.  
**Integrantes:** Irar Nankamai y Noé Ayavaca  
**Sede:** Cuenca, Ecuador  
**Año:** 2026

![Python](https://img.shields.io/badge/Python-3.14.0-blue)
![GUI](https://img.shields.io/badge/GUI-Tkinter-green)
![Multiprocessing](https://img.shields.io/badge/Multiprocessing-spawn-orange)
![Tests](https://img.shields.io/badge/Pruebas-46_aprobadas-green)
![Experimentos](https://img.shields.io/badge/Experimentos-18-blue)

## 1. Descripción del proyecto

Este proyecto implementa una aplicación de simulación Monte Carlo
para evaluar un sistema de distribución urbana mediante dos
vehículos que realizan entregas a doce restaurantes de la ciudad
de Cuenca.

La aplicación permite ejecutar la simulación de manera secuencial
y mediante procesos trabajadores utilizando la biblioteca
multiprocessing de Python.

El propósito es analizar la puntualidad de las entregas, los
retrasos, los costos operativos y el rendimiento computacional,
manteniendo resultados reproducibles y equivalentes entre los
modos de ejecución.

## 2. Objetivos

- Implementar una simulación Monte Carlo orientada a objetos.
- Desarrollar una solución secuencial de referencia.
- Implementar procesamiento paralelo mediante procesos y colas.
- Distribuir dinámicamente las jornadas mediante lotes.
- Garantizar la equivalencia numérica entre los modos.
- Implementar una interfaz gráfica funcional y responsiva.
- Gestionar la cancelación, los errores y el cierre de recursos.
- Evaluar el rendimiento mediante experimentos reproducibles.

## 3. Modelo de simulación

Los parámetros originales se cargan desde:

`datos/caso_distribucion.json`

| Parámetro | Valor original |
|---|---:|
| Vehículos | 2 |
| Restaurantes por vehículo | 6 |
| Entregas por jornada | 12 |
| Hora de salida | 08:00 |
| Hora límite | 12:00 |
| Descarga mínima | 10 minutos |
| Descarga máxima | 20 minutos |
| Probabilidad de incidente | 0.10 |
| Demora por incidente | 20 minutos |
| Costo diario por vehículo | USD 60 |
| Penalización por entrega tardía | USD 15 |
| Meta de jornadas puntuales | 95 % |
| Semilla base | 2026 |
| Tamaño de lote | 100 |

Cada jornada representa un escenario independiente en el que
se simulan las dos rutas completas.

Para cada parada se generan, en este orden:

1. Tiempo de desplazamiento.
2. Ocurrencia de un incidente.
3. Tiempo de descarga.

Una entrega es puntual cuando finaliza hasta las 12:00 inclusive.

Las entregas posteriores a esta hora generan retrasos y
penalizaciones económicas.

El costo diario se calcula mediante:

Costo = costo base de los vehículos + penalización por entregas tardías.

## 4. Reproducibilidad de la simulación

Cada jornada utiliza un generador aleatorio independiente:

```python
random.Random(semilla_base + id_dia)
```

La simulación conserva el orden de las rutas y de las operaciones
aleatorias.

Esto permite obtener los mismos resultados independientemente
del número de trabajadores, del orden de ejecución y de la
distribución de los lotes.

## 5. Arquitectura del sistema

La aplicación separa la configuración, los modelos de datos,
la lógica de simulación, la coordinación de procesos, la
consolidación de resultados y la presentación gráfica.

| Módulo | Responsabilidad |
|---|---|
| configuracion.py | Carga y validación del JSON |
| modelos.py | Entidades y resultados de simulación |
| simulador.py | Lógica Monte Carlo compartida |
| resultados.py | Acumulación e indicadores |
| secuencial.py | Ejecución secuencial |
| multiproceso.py | Coordinación de procesos trabajadores |
| interfaz.py | Interfaz gráfica Tkinter |
| experimentos.py | Registro y análisis experimental |
| main.py | Punto de entrada de la aplicación |

Documentación de arquitectura:

- [Diagrama de clases](docs/diagrama_clases.md)
- [Flujo de procesos y comunicación](docs/flujo_procesos.md)
- [Validaciones del sistema](docs/validaciones.md)
- [Reproducibilidad experimental](docs/reproducibilidad.md)

## 6. Estructura del repositorio

```text
practica04-distribucion/
├── datos/
│   └── caso_distribucion.json
├── src/
│   ├── __init__.py
│   ├── configuracion.py
│   ├── modelos.py
│   ├── simulador.py
│   ├── resultados.py
│   ├── secuencial.py
│   ├── multiproceso.py
│   ├── interfaz.py
│   └── experimentos.py
├── pruebas/
│   ├── __init__.py
│   ├── comparar_modos.py
│   ├── test_configuracion.py
│   ├── test_simulacion.py
│   ├── test_multiproceso.py
│   └── test_robustez.py
├── resultados/
│   ├── entorno.json
│   ├── mediciones.csv
│   ├── resumen.csv
│   ├── grafica_tiempos.png
│   ├── grafica_aceleramiento.png
│   └── grafica_eficiencia.png
├── evidencias/
├── docs/
├── main.py
├── requirements.txt
├── README.md
└── .gitignore
```

## 7. Requisitos del sistema

- Python 3.14.0, versión utilizada en los experimentos.
- Git.
- Tkinter disponible en la instalación de Python.
- Matplotlib.
- Psutil.
- Sistema operativo compatible con multiprocessing y spawn.

Las versiones de las dependencias se encuentran registradas
en requirements.txt.

## 8. Instalación

Los siguientes comandos corresponden a Windows CMD.

Clonar el repositorio:

```cmd
git clone https://github.com/irarnankamai/practica04-distribucion.git
```

Ingresar al proyecto:

```cmd
cd practica04-distribucion
```

Crear un entorno virtual:

```cmd
python -m venv .venv
```

Activar el entorno virtual:

```cmd
.venv\Scripts\activate
```

Instalar las dependencias:

```cmd
python -m pip install -r requirements.txt
```

Verificar Tkinter:

```cmd
python -m tkinter
```

Cerrar la ventana de comprobación antes de continuar.

## 9. Ejecución de la aplicación

### 9.1. Interfaz gráfica

```cmd
python main.py
```

La interfaz permite:

- Configurar la cantidad de jornadas.
- Modificar la semilla base.
- Seleccionar la cantidad de trabajadores.
- Configurar el tamaño de lote.
- Modificar la probabilidad y demora de incidentes.
- Ejecutar la simulación secuencial.
- Ejecutar la simulación multiproceso.
- Cancelar una ejecución activa.
- Consultar el progreso y los indicadores.
- Comparar ejecuciones equivalentes.
- Registrar mediciones experimentales válidas.

### 9.2. Ejecución secuencial desde terminal

```cmd
python main.py --secuencial
```

Esta opción utiliza la configuración original del JSON y
presenta los resultados en la terminal.

Las ejecuciones de terminal no forman parte de las 18
mediciones experimentales realizadas desde la interfaz gráfica.

### 9.3. Evidencia de la interfaz gráfica

**Modo secuencial:**

![Modo secuencial](evidencias/gui_1secuencial_10000.jpeg)

**Modo multiproceso con un trabajador:**

![Multiproceso 1](evidencias/gui_1paralelo_1_10000.jpeg)

**Modo multiproceso con dos trabajadores:**

![Multiproceso 2](evidencias/gui_paralelo1_2_10000.jpeg)

## 10. Implementación del procesamiento paralelo

El coordinador utiliza un contexto explícito:

```python
multiprocessing.get_context("spawn")
```

Los recursos principales son:

- Process: creación de trabajadores.
- Queue: distribución de tareas.
- Queue: recepción de resultados.
- Event: cancelación cooperativa.

Cada trabajador procesa jornadas completas, incluyendo las
dos rutas, y devuelve acumuladores parciales identificados
mediante el número de lote y el PID del proceso.

El proceso principal consolida los resultados y verifica
la ausencia de lotes duplicados, faltantes o incompletos
en ejecuciones normales.

La aplicación no utiliza Queue.empty() ni Queue.qsize()
como criterio de finalización.

## 11. Cancelación y cierre seguro

La cancelación se realiza mediante un evento compartido.

Los trabajadores verifican el evento entre jornadas,
conservan los resultados completos y notifican su salida.

El coordinador continúa recibiendo resultados durante la
finalización, comprueba los códigos de salida y libera
los recursos mediante join(), close() y join_thread(),
según corresponda.

Las ejecuciones canceladas o fallidas no se consideran
válidas para evaluar el cumplimiento de la meta ni para
calcular la aceleración experimental.

## 12. Validaciones y pruebas automatizadas

Ejecutar todas las pruebas:

```cmd
python -m unittest discover -s pruebas -v
```

Resultado obtenido:

```text
Ran 46 tests
OK
```

| Grupo de pruebas | Cantidad |
|---|---:|
| Configuración | 16 |
| Simulación | 14 |
| Multiprocessing | 9 |
| Robustez | 7 |
| Total | 46 |

Se verificaron los límites de puntualidad, costos,
reproducibilidad, equivalencia, lotes parciales, cancelación,
errores internos, salidas inesperadas y liberación de recursos.

También se realizaron validaciones manuales de la interfaz.

Evidencias:

- [Validación integral](evidencias/validacion_integral.txt)
- [Validación de robustez](evidencias/validacion_robustez.txt)
- [Equivalencia de modos](evidencias/equivalencia_modos.txt)
- [Validación posterior a experimentos](evidencias/validacion_post_experimentos.txt)

## 13. Entorno experimental

| Característica | Especificación |
|---|---|
| Procesador | Intel Core i7-1255U |
| Núcleos físicos | 10 |
| Núcleos lógicos | 12 |
| Memoria RAM reconocida | 7.68 GiB |
| Sistema operativo | Windows 11 |
| Arquitectura | 64 bits |
| Python | 3.14.0 |
| Tk | 8.6.15 |
| Contexto | spawn |
| Temporizador | time.perf_counter() |
| Intervalo de procesamiento | 10 ms |
| Actualización visual | 100 ms |
| Bloque secuencial | 500 jornadas |
| Lote paralelo | 100 jornadas |

El registro original del entorno está disponible en
[resultados/entorno.json](resultados/entorno.json).

## 14. Diseño experimental

Se realizaron 18 ejecuciones completas desde la interfaz
gráfica, distribuidas en seis configuraciones con tres
repeticiones cada una.

| Jornadas | Modo | Trabajadores | Repeticiones |
|---:|---|---:|---:|
| 10000 | Secuencial | N/A | 3 |
| 10000 | Multiproceso | 1 | 3 |
| 10000 | Multiproceso | 2 | 3 |
| 100000 | Secuencial | N/A | 3 |
| 100000 | Multiproceso | 1 | 3 |
| 100000 | Multiproceso | 2 | 3 |

Parámetros constantes:

- Semilla base: 2026.
- Tamaño de lote: 100.
- Probabilidad de incidente: 0.10.
- Demora por incidente: 20 minutos.

La medición comprende la preparación interna desde iniciar(),
el procesamiento, la consolidación y el cierre de recursos
en el modo multiproceso.

La carga inicial del JSON, la construcción previa de los
ejecutores, la exportación de resultados y la presentación
final quedan fuera de la medición.

## 15. Resultados de rendimiento

| Jornadas | Modo | Tiempo promedio (s) | Speedup | Eficiencia |
|---:|---|---:|---:|---:|
| 10000 | Secuencial | 0.601018 | 1.0000 | N/A |
| 10000 | Multiproceso 1 | 1.037944 | 0.5790 | 57.90 % |
| 10000 | Multiproceso 2 | 0.674839 | 0.8906 | 44.53 % |
| 100000 | Secuencial | 6.344121 | 1.0000 | N/A |
| 100000 | Multiproceso 1 | 8.222372 | 0.7716 | 77.16 % |
| 100000 | Multiproceso 2 | 4.185804 | 1.5156 | 75.78 % |

### 15.1. Tiempo promedio

![Tiempo promedio](resultados/grafica_tiempos.png)

### 15.2. Aceleración

![Aceleración](resultados/grafica_aceleramiento.png)

### 15.3. Eficiencia

![Eficiencia](resultados/grafica_eficiencia.png)

Para 10000 jornadas, la ejecución secuencial obtuvo el
menor tiempo promedio.

Para 100000 jornadas, el modo multiproceso con dos
trabajadores alcanzó una aceleración de 1.5156 y una
reducción del tiempo de aproximadamente 34.02 %.

El comportamiento observado es consistente con los costos
de creación de procesos, serialización, comunicación por
colas, coordinación y actualización de la interfaz.

## 16. Resultados empresariales

| Indicador | 10000 jornadas | 100000 jornadas |
|---|---:|---:|
| Entregas totales | 120000 | 1200000 |
| Entregas puntuales | 118416 | 1184044 |
| Entregas tardías | 1584 | 15956 |
| Jornadas puntuales | 8500 | 84838 |
| Puntualidad de entregas | 98.6800 % | 98.6703 % |
| Puntualidad de jornadas | 85.000 % | 84.838 % |
| Retraso promedio (min) | 0.148683 | 0.151096 |
| Costo promedio diario (USD) | 122.3760 | 122.3934 |
| Cumplimiento de la meta | No | No |

Para 100000 jornadas, el vehículo V2 registró 11041
entregas tardías, mientras que V1 registró 4915.

La meta del 95 % de jornadas completamente puntuales
no se alcanzó en ninguno de los tamaños evaluados.

## 17. Reproducción del análisis experimental

Los resultados originales se encuentran en:

- [Mediciones individuales](resultados/mediciones.csv)
- [Resumen estadístico](resultados/resumen.csv)
- [Entorno experimental](resultados/entorno.json)

Para regenerar el resumen y las gráficas a partir de las
18 mediciones existentes:

```cmd
python -m src.experimentos
```

Resultado de la validación:

```text
18 mediciones verificadas.
Equivalencia de resultados: CORRECTA
Resumen y graficas generados.
```

Para repetir las mediciones desde cero, consultar:

[Procedimiento de reproducibilidad](docs/reproducibilidad.md)

## 18. Publicación y control de versiones

Repositorio:

https://github.com/irarnankamai/practica04-distribucion

Versión que incorpora el código experimental y los
resultados originales:

[Commit 7be9b87](https://github.com/irarnankamai/practica04-distribucion/commit/7be9b87)

El historial de Git registra el desarrollo progresivo
de la configuración, simulación secuencial, procesamiento
paralelo, interfaz gráfica, validaciones y experimentos.

## 19. Limitaciones

- Se utiliza un modelo de distribución simulado.
- Las rutas permanecen fijas durante cada jornada.
- No se consideran condiciones reales de tráfico en tiempo real.
- No se optimizan automáticamente las rutas.
- Los resultados de rendimiento dependen del equipo utilizado.
- La evaluación experimental se limita a uno y dos trabajadores.

## 20. Conclusiones

La aplicación demuestra que es posible paralelizar escenarios
Monte Carlo independientes mediante multiprocessing, manteniendo
la equivalencia de resultados con una ejecución secuencial.

El procesamiento con dos trabajadores presentó ventajas al
incrementar la cantidad de jornadas a 100000.

Desde la perspectiva empresarial, los resultados indican
que la planificación evaluada no alcanza la meta del 95 %
de jornadas puntuales y que la ruta V2 requiere especial
atención.

## 21. Integrantes

- Irar Nankamai.
- Noé Ayavaca.

Practica 04 desarrollado para la asignatura de
Computación Paralela de la Universidad Politécnica Salesiana.
