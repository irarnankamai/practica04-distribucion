
# Validaciones del sistema

## 1. Pruebas automatizadas

Comando de ejecución:

```cmd
python -m unittest discover -s pruebas -v
```

| Categoría | Pruebas | Resultado |
|---|---:|---|
| Configuración | 16 | Correcto |
| Simulación | 14 | Correcto |
| Multiprocessing | 9 | Correcto |
| Robustez | 7 | Correcto |
| Total | 46 | Correcto |

La validación posterior a los experimentos registró
46 pruebas aprobadas en 4.959 segundos.

## 2. Casos de validación

| Caso | Resultado esperado | Estado |
|---|---|---|
| Entrega a las 12:00 | Puntual | Correcto |
| Entrega a las 12:20 | Tardía, retraso de 20 minutos | Correcto |
| Penalización de una entrega tardía | USD 15 adicionales | Correcto |
| Misma semilla e identificador | Mismo resultado | Correcto |
| Probabilidad de incidente 0 | Sin incidentes | Correcto |
| Probabilidad de incidente 1 | Incidente en cada parada | Correcto |
| 23 jornadas con lote 10 | 3 lotes y 276 entregas | Correcto |
| Secuencial y paralelo con 1 trabajador | Equivalencia | Correcto |
| Secuencial y paralelo con 2 trabajadores | Equivalencia | Correcto |
| Cancelación cooperativa | Recuperar jornadas completas | Correcto |
| Error interno del trabajador | Estado fallida | Correcto |
| Salida inesperada | Detectar código distinto de cero | Correcto |
| Lote duplicado | Rechazar sin duplicar resultados | Correcto |
| Lotes faltantes | Detectar ejecución incompleta | Correcto |
| Cantidad inválida de jornadas | Rechazar resultado | Correcto |
| Liberación de recursos | Sin trabajadores vivos | Correcto |
| Recuperación posterior a un fallo | Nueva ejecución correcta | Correcto |

## 3. Caso manual controlado

La prueba de límite de puntualidad utiliza valores
controlados para comprobar dos entregas.

Hora inicial: 08:00.

| Entrega | Viaje | Descarga | Finalización | Retraso |
|---|---:|---:|---|---:|
| Primera | 220 min | 20 min | 12:00 | 0 min |
| Segunda | 10 min | 10 min | 12:20 | 20 min |

No se generan incidentes en este caso controlado.

Resultado:

- Entregas puntuales: 1.
- Entregas tardías: 1.
- Retraso total: 20 minutos.
- Penalización correspondiente: USD 15.

Este caso verifica la regla de puntualidad y no modifica
las rutas originales del JSON utilizado en los experimentos.

## 4. Equivalencia numérica

Para una configuración equivalente se comparan:

- Jornadas completadas.
- Jornadas completamente puntuales.
- Entregas puntuales y tardías.
- Retraso total.
- Costo total.
- Acumuladores por vehículo.
- Indicadores derivados.

Los acumuladores enteros deben coincidir exactamente.

Los indicadores derivados se calculan a partir de los
mismos acumuladores. Para las comparaciones manuales de
valores decimales puede utilizarse una tolerancia absoluta
de 0.000001.

## 5. Validaciones de la interfaz

| Entrada inválida | Comportamiento esperado |
|---|---|
| Jornadas iguales a cero | Rechazar |
| Jornadas con texto | Rechazar |
| Semilla negativa | Rechazar |
| Trabajadores iguales a cero | Rechazar en modo paralelo |
| Lote igual a cero | Rechazar |
| Probabilidad superior a uno | Rechazar |
| Probabilidad negativa | Rechazar |
| Demora negativa | Rechazar |

Las ocho comprobaciones manuales cuentan con capturas
en el directorio evidencias.

## 6. Cancelación y cierre

Se verificó la cancelación durante una ejecución activa,
la cancelación inmediata y el cierre de la interfaz con
trabajadores activos.

La aplicación conserva los resultados correspondientes
a jornadas completas y libera los recursos.

Las pruebas de robustez verifican además que los procesos
y las colas quedan cerrados después de fallos controlados.

## 7. Evidencias

- [Configuración](../evidencias/validacion_configuracion.txt)
- [Simulación secuencial](../evidencias/validacion_secuencial.txt)
- [Multiprocessing](../evidencias/validacion_multiproceso.txt)
- [Interfaz](../evidencias/validacion_interfaz.txt)
- [Equivalencia](../evidencias/equivalencia_modos.txt)
- [Robustez](../evidencias/validacion_robustez.txt)
- [Cierre seguro](../evidencias/gui_cierre_seguro.txt)
- [Validación integral](../evidencias/validacion_integral.txt)
- [Validación experimental](../evidencias/validacion_experimentos.txt)
- [Validación posterior](../evidencias/validacion_post_experimentos.txt)

## 8. Conclusión

Las pruebas realizadas verifican el comportamiento del
modelo, la equivalencia entre modos, la gestión de lotes,
la cancelación y la recuperación ante fallos controlados.

Los resultados experimentales fueron obtenidos después de
validar el funcionamiento de los componentes principales.
