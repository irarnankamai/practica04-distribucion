
# Reproducibilidad experimental

## 1. Versión de referencia

Repositorio:

https://github.com/irarnankamai/practica04-distribucion

Commit de referencia: 7be9b87.

Este commit incorpora la implementación del registro
experimental y los resultados originales de las 18 ejecuciones.

## 2. Preparación del entorno

```cmd
git clone https://github.com/irarnankamai/practica04-distribucion.git
cd practica04-distribucion
git checkout 7be9b87
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

Se recomienda utilizar Python 3.14.0, que corresponde
a la versión empleada en las mediciones originales.

## 3. Verificación del funcionamiento

```cmd
python -m unittest discover -s pruebas -v
```

Resultado esperado: 46 pruebas aprobadas.

## 4. Reproducción del análisis existente

Para verificar las mediciones originales y regenerar
el resumen estadístico y las gráficas:

```cmd
python -m src.experimentos
```

Se deben verificar 18 mediciones y la equivalencia de
resultados entre las configuraciones correspondientes.

## 5. Repetición completa del experimento

Para realizar nuevas mediciones se recomienda trabajar
en una copia independiente del repositorio.

Antes de eliminar archivos, conservar los resultados
originales:

```cmd
mkdir respaldo_experimental
copy resultados\* respaldo_experimental\
```

Eliminar los registros experimentales de la copia de trabajo:

```cmd
del resultados\mediciones.csv
del resultados\resumen.csv
del resultados\entorno.json
```

Abrir la aplicación:

```cmd
python main.py
```

Mantener los siguientes parámetros:

| Parámetro | Valor |
|---|---:|
| Semilla base | 2026 |
| Tamaño de lote | 100 |
| Probabilidad de incidente | 0.10 |
| Demora por incidente | 20 |

Realizar las siguientes ejecuciones:

| Jornadas | Modo | Trabajadores | Repeticiones |
|---:|---|---:|---:|
| 10000 | Secuencial | N/A | 3 |
| 10000 | Multiproceso | 1 | 3 |
| 10000 | Multiproceso | 2 | 3 |
| 100000 | Secuencial | N/A | 3 |
| 100000 | Multiproceso | 1 | 3 |
| 100000 | Multiproceso | 2 | 3 |

Esperar la finalización de cada ejecución antes de
iniciar la siguiente.

No utilizar ejecuciones canceladas o fallidas.

Mantener condiciones similares del equipo y evitar
ejecutar otras aplicaciones intensivas durante las pruebas.

## 6. Medición temporal

El tiempo se obtiene mediante time.perf_counter().

En el modo secuencial, la medición comienza antes de
crear el simulador y termina después de acumular
los resultados de la última jornada.

En el modo multiproceso, comienza antes de crear el
contexto, las colas, el evento y los procesos trabajadores.

La medición termina después de consolidar y validar
los resultados, ejecutar join() y cerrar los recursos.

Se incluyen los intervalos de coordinación y actualización
gráfica que ocurren durante la ejecución.

La carga inicial del JSON, la construcción previa de los
ejecutores, la exportación de archivos, la generación de
gráficas y la presentación final quedan fuera de la medición.

## 7. Fórmulas de rendimiento

Tiempo promedio:

T_promedio = (T1 + T2 + T3) / 3

Rendimiento:

R = N / T_promedio

Aceleración:

S = T_secuencial / T_paralelo

Eficiencia:

E = (S / P) * 100

Donde:

- N: cantidad de jornadas.
- P: cantidad de trabajadores.
- T: tiempo de ejecución en segundos.

La eficiencia paralela no se aplica al modo secuencial.

## 8. Resultados originales

| Jornadas | Modo | Mínimo (s) | Promedio (s) | Máximo (s) |
|---:|---|---:|---:|---:|
| 10000 | Secuencial | 0.593077 | 0.601018 | 0.615839 |
| 10000 | Multiproceso 1 | 1.018840 | 1.037944 | 1.049190 |
| 10000 | Multiproceso 2 | 0.656397 | 0.674839 | 0.687931 |
| 100000 | Secuencial | 6.309020 | 6.344121 | 6.388090 |
| 100000 | Multiproceso 1 | 8.203422 | 8.222372 | 8.245413 |
| 100000 | Multiproceso 2 | 4.039692 | 4.185804 | 4.273986 |

## 9. Criterios de reproducibilidad

Los resultados empresariales deben coincidir para una
misma configuración, semilla, modelo y versión de Python.

Los tiempos pueden variar debido al procesador, memoria,
sistema operativo, planificación de procesos y carga
del equipo.

La reproducibilidad numérica no implica que los tiempos
de ejecución deban ser exactamente iguales.

## 10. Archivos experimentales

- [Mediciones individuales](../resultados/mediciones.csv)
- [Resumen estadístico](../resultados/resumen.csv)
- [Entorno experimental](../resultados/entorno.json)
- [Gráfica de tiempos](../resultados/grafica_tiempos.png)
- [Gráfica de aceleración](../resultados/grafica_aceleramiento.png)
- [Gráfica de eficiencia](../resultados/grafica_eficiencia.png)
