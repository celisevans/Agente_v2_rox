# Bitácora y Registro de Auditoría Algorítmica: Rutas Mínimas

## 1. Metadatos y Trazabilidad del Proyecto
* **Identificador de Auditoría:** `AUD-BIT2-RUTAS-MINIMAS-EQ3-2026`
* **Algoritmos Auditados:** Bellman-Ford y Dijkstra (`src/ejercico_rutas_minimas.py`).
* **Delimitación del Alcance:**
  * **Núcleo de Auditoría Profunda:** `bellman_ford` (`src/ejercico_rutas_minimas.py`) — Soporte para créditos negativos y detección de ciclos de absorción negativa ($O(V \cdot E)$).
  (`Bellman-Ford`):** Se selecciona como núcleo por su mayor superficie de riesgo lógico: admite pesos negativos, requiere exactamente $V - 1$ pasadas de relajación, implementa optimización de parada temprana y exige una pasada $V$ adicional para interceptar ciclos de absorción negativa (`NegativeCycleError`).

  * **Algoritmo de Comparación y Contraste:** `dijkstra` (`src/ejercico_rutas_minimas.py`) — Optimizado mediante *Min-Heap* para grafos con pesos estrictamente no negativos ($O((V + E)\log V)$).
  (`Dijkstra`):** Se audita y contrasta en precondiciones de no negatividad (`NegativeWeightError`), optimalidad voraz con cola de prioridad (`heapq`), complejidad asintótica $O((V + E)\log V)$ frente a $O(V \cdot E)$ y validez de caminos reconstruidos.


* **Repositorio y Rama:** `bitacora2_rutas_minimas_equipo3-main` (Validado mediante `make_all.py` y registrado en `auditoria_log.jsonl`).
* **Entorno de Ejecución Exacto:**
  * **Sistema Operativo:** Windows 11 (`win32`)
  * **Intérprete y Dependencias:** Python `3.15.1` | `pytest 9.2.0` | `pluggy 1.7.0` | `hypothesis 6.170.24` | `networkx >= 3.0` | `matplotlib >= 3.5.0`
  * **Hardware:** Intel64 Family 6 Model 140 Stepping 1, GenuineIntel (4 núcleos) | 15.8 GB RAM
* **Semillas Declaradas:** `seed = 42` en pruebas diferenciales (`TestAuditoríaRutasMinimas`), generación de topologías (`experimentos_auditoria.py`) y visualizaciones.
* **Comando Único de Reproducción:**
  ```bash
  python make_all.py
  ```

---

## 2. Delimitación del Alcance: Núcleo vs. Comparación
* **Justificación del Núcleo (`bellman_ford`):** Presenta mayor superficie de riesgo lógico debido a:
  1. La frontera exacta de $V - 1$ pasadas de relajación.
  2. La parada temprana (*early stopping*) cuando no ocurren actualizaciones.
  3. La pasada adicional $V$ para certificar ausencia o presencia de ciclos de absorción negativa en presencia de pesos negativos.
* **Justificación de Comparación (`dijkstra`):** Se contrasta en eficiencia asintótica y empírica sobre grafos no negativos, validando adicionalmente su guarda de seguridad (`NegativeWeightError`) y su consistencia frente a `bellman_ford` y `networkx`.

---

## 3. Declaración de Nivel de IA y Semáforo de Uso
* **Nivel de Disponibilidad de IA Declarado:** **Nivel B** (Asistente LLM empleado como *Generador* de hipótesis, casos borde, plantilla de mutantes y redacción técnica, sometido íntegramente a *Evaluadores Deterministas* locales).
* **Semáforo de Uso de IA:**
  * 🟢 **Verde (Generación y exploración):** Propuesta de invariantes de relajación, diseño de familias experimentales y generación de mutantes sembrados.
  * 🟡 **Amarillo (Verificación obligatoria):** Cada hipótesis generada fue ejecutada en terminal local contra `pytest`, `hypothesis`, `networkx` y validadores propios antes de aceptarse.
  * 🔴 **Rojo (Prohibido / Rechazado):** Ninguna afirmación de la IA fue aceptada sin certificado determinista; toda hipótesis sin evidencia o refutada fue descartada explícitamente.

---

## 4. Ciclo Iterativo de Auditoría (`Proponer → Ejecutar → Verificar → Corregir`)

### Iteración 1: Validadores Deterministas y Mutante Sutil de Frontera
* **Hipótesis Propuesta:** Un validador basado únicamente en comparar el costo final contra una referencia no detecta si un algoritmo corrompe el diccionario de predecesores o si omite la última pasada de relajación en cadenas largas.
* **Ejecución:** Se diseñó `certificar_ruta_minima` (verificando $d[origen]=0$, $d[v] \le d[u] + w(u,v)$ en todas las aristas, suma exacta del camino reconstruido y reachability) y se sembró el mutante sutil `M1_BF_SUTIL_BUCLE_V_MENOS_2` ($V - 2$ pasadas en lugar de $V - 1$).
* **Verificación:** Al ejecutar `python src/agente_auditoria.py`, en una cadena de 4 vértices ($A \to B \to C \to D$), `M1` no logró propagar el costo óptimo en $V-2=2$ pasadas y disparó falsamente `NegativeCycleError` en la verificación final.
* **Corrección / Decisión:** Se incorporaron 5 pruebas negativas específicas en `tests/test_auditoria_mutantes.py` para garantizar que el validador rechace salidas alteradas (cota violada, suma falsa, camino roto, origen $\ne 0$ y ciclo falso).

### Iteración 2: Contraste Multi-Familia y Refutación de Hipótesis sobre Convergencia
* **Hipótesis Propuesta (Generador IA):** *"La optimización de parada temprana (`if not hubo_cambio: break`) hace que `bellman_ford` sea competitivo o superior frente a `dijkstra` en grafos dispersos, independientemente de la topología."*
* **Ejecución:** Se ejecutó `python experiments/experimentos_auditoria.py` con 15 repeticiones por punto sobre tres familias: **Aleatoria**, **Estructurada (Malla)** y **Adversa (Cascada)**, midiendo mediana e IQR.
* **Verificación (Evidencia Reproducible):**
  * En **Aleatoria** ($|V|=600, |E|=2400$), Dijkstra logró **1.3020 ms** frente a **4.4986 ms** de Bellman-Ford (**3.46x** más lento).
  * En **Estructurada (Malla)** ($|V|=600, |E|=1151$), Dijkstra logró **0.9127 ms** frente a **2.3704 ms** (**2.60x** más lento).
  * En **Adversa (Cascada)** ($|V|=600, |E|=1197$), Dijkstra empleó **1.7686 ms** (por operaciones de inserción/actualización en el *Min-Heap* en cascada) frente a **1.1946 ms** de Bellman-Ford cuando las aristas están ordenadas topológicamente en 1 pasada.
* **Corrección / Decisión:** Se rechazó la generalización inicial de la IA y se acotó la conclusión experimental a las propiedades estructurales del orden de aristas y operaciones de cola de prioridad.
* **Criterio de Parada Declarado:** La auditoría se da por concluida al alcanzar:
  1. `18/18` pruebas aprobadas en `pytest` (`4.97 s`).
  2. `6/6` (`100.0 %`) mutantes detectados como Verdaderos Positivos sin falsos negativos.
  3. Reproducibilidad completa mediante `python make_all.py`.

---

## 5. Caso Documentado de Afirmación Falsa de la IA Rechazada por el Evaluador
* **Afirmación Inicial del Generador (IA):** El generador propuso inicialmente que en una topología adversa de relajación en cascada sin ciclos negativos, `bellman_ford` siempre degradaría su tiempo de ejecución por encima de `dijkstra` debido a requerir las $V-1$ pasadas completas.
* **Prueba y Evidencia Reproducible (`experiments/resultados_auditoria.csv`):** Al construir el grafo adverso (`generar_red_adversa_cascada` en `experiments/experimentos_auditoria.py` con aristas dirigidas secuenciales y atajos de alto costo), `bellman_ford` convergió en la primera pasada gracias a la ordenación natural de las aristas en la lista de adyacencia (**1.1946 ms** en $|V|=600$, `IQR = 0.0277 ms`), mientras que `dijkstra` incurrió en mayor sobrecarga de gestión del *heap* (**1.7686 ms**, `IQR = 1.9648 ms`, ratio `0.68x`).
* **Juicio del Investigador:** La afirmación teórica del peor caso $O(V \cdot E)$ de Bellman-Ford solo se materializa si las aristas se procesan en **orden inverso** al camino óptimo. El evaluador experimental refutó la afirmación no verificada del generador y permitió documentar con precisión el impacto del ordenamiento de aristas.

---

## 6. Banco de Mutantes y Matriz de Detección (`6/6 = 100.0 %`)

| ID Mutante | Algoritmo | Error Sembrado | Clasificación | Evidencia Determinista del Evaluador |
| :--- | :--- | :--- | :---: | :--- |
| **`M1_BF_SUTIL_BUCLE_V_MENOS_2`** | Bellman-Ford *(Sutil)* | Frontera de bucle `range(num_vertices - 2)` en lugar de `V - 1`. | **Verdadero Positivo (VP)** | Detectado: lanzó `NegativeCycleError` falso al quedar relajaciones pendientes en la pasada $V$. |
| **`M2_BF_SIN_DETECCION_CICLO`** | Bellman-Ford | Omisión completa de la pasada $V$ de verificación de ciclos negativos. | **Verdadero Positivo (VP)** | Detectado: no lanzó `NegativeCycleError` ante grafo con ciclo `-6.0`. |
| **`M3_BF_RELAJACION_INVERSA`** | Bellman-Ford | Operador de comparación invertido (`>` en lugar de `<`) en relajación. | **Verdadero Positivo (VP)** | Detectado: `Violación de cota de relajación en (A -> B): d[B]=inf > d[A]=0.0 + w=1.0`. |
| **`M4_BF_SIN_PREDECESORES`** | Bellman-Ford | No actualiza `predecesores[v] = u` tras relajar la distancia. | **Verdadero Positivo (VP)** | Detectado: `Fallo camino reconstruido hacia 'C': ruta inválida None`. |
| **`M5_DIJKSTRA_SIN_GUARDA_NEGATIVA`** | Dijkstra | Eliminación de la validación `if peso < 0: raise NegativeWeightError`. | **Verdadero Positivo (VP)** | Detectado: aceptó arista negativa sin lanzar `NegativeWeightError`. |
| **`M6_DIJKSTRA_ORIGEN_ERRONEO`** | Dijkstra | Inicialización defectuosa `distancias[origen] = 1.0` en vez de `0.0`. | **Verdadero Positivo (VP)** | Detectado: `Fallo certificado: d[A] = 1.0 != 0.0`. |

* **Falsos Positivos (FP):** `0` (La implementación original aprobó el certificado válido: `valido: True`).
* **Falsos Negativos (FN):** `0` (Ningún mutante evadió el conjunto de validadores).

---

## 7. Matriz Mínima de Cobertura de Pruebas (`18/18 PASSED` en `4.97 s`)

| Tipo de Prueba | Condición / Entrada | Expectativa | Resultado Observado | Referencia en Código |
| :--- | :--- | :--- | :---: | :--- |
| **Caso normal** | `red_telecom` con créditos negativos (`-10.0 ms`) | Selección automática de Bellman-Ford y costo `32.0 ms` | **Aprobado** (`32.0 ms`, certificado válido) | `agente_auditoria.py` / `ejercico_rutas_minimas.py` |
| **Caso límite** | Destino desconectado (`C`, `D` aislados de `A`) | Distancia `float('inf')` y ruta `None` | **Aprobado** | `TestRutasMinimas.test_nodos_desconectados` |
| **Entrada vacía / mínima** | Grafo `{}` y grafo de 1 nodo `{"A": {}}` | Diccionario vacío `{}` y `d["A"] == 0.0` | **Aprobado** | `test_grafo_vacio`, `test_un_solo_nodo` |
| **Entrada inválida** | Peso negativo en Dijkstra (`-2.0`) y ciclo negativo (`-2.0`) | Lanzar `NegativeWeightError` y `NegativeCycleError` | **Aprobado** | `test_dijkstra_falla_pesos_negativos`, `test_bellman_ford_detecta_ciclo_negativo` |
| **Validador negativo (x5)** | Cotas violadas, suma falsa, ruta rota, `d[origen]!=0`, ciclo falso | El certificado debe retornar `valido: False` | **Aprobado (5/5)** | `test_auditoria_mutantes.py` (`test_validador_negativo_1..5`) |
| **Caso adverso** | Familia `Adversa (Cascada)` hasta $|V|=600, |E|=1197$ | Medición de mediana e IQR en 15 repeticiones | **Aprobado** (`CSV` + gráfica) | `experimentos_auditoria.py` |
| **Mutante sutil** | `M1_BF_SUTIL_BUCLE_V_MENOS_2` ($V-2$ iteraciones) | Detección determinista como Verdadero Positivo | **Aprobado (VP)** | `test_deteccion_completa_banco_mutantes` |
| **Prueba diferencial** | Grafos aleatorios (con y sin pesos negativos) vs. `NetworkX` | Coincidencia exacta de distancias hasta 5 decimales | **Aprobado** | `test_diferencial_bellman_ford_vs_networkx_pesos_negativos` |

---

## 8. Datos Crudos y Resultados Experimentales (15 Repeticiones por Punto)

Fuente: `experiments/resultados_auditoria.csv`

| Familia Topológica | $|V|$ | $|E|$ | Dijkstra Mediana (ms) | Dijkstra IQR (ms) | Bellman-Ford Mediana (ms) | Bellman-Ford IQR (ms) | Ratio (BF / Dijk) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Aleatoria** | 50 | 200 | 0.0784 | 0.0035 | 0.2521 | 0.0038 | **3.22x** |
| **Aleatoria** | 150 | 600 | 0.5819 | 0.1732 | 0.6818 | 0.0824 | **1.17x** |
| **Aleatoria** | 300 | 1200 | 0.5481 | 0.4606 | 1.4568 | 1.0067 | **2.66x** |
| **Aleatoria** | 600 | 2400 | 1.3020 | 1.6323 | 4.4986 | 1.9243 | **3.46x** |
| **Estructurada (Malla)** | 49 | 84 | 0.0585 | 0.0466 | 0.0785 | 0.0025 | **1.34x** |
| **Estructurada (Malla)** | 144 | 264 | 0.1895 | 0.0100 | 0.2726 | 0.3283 | **1.44x** |
| **Estructurada (Malla)** | 289 | 544 | 0.4066 | 0.2682 | 0.5609 | 0.5137 | **1.38x** |
| **Estructurada (Malla)** | 600 | 1151 | 0.9127 | 0.6659 | 2.3704 | 1.6431 | **2.60x** |
| **Adversa (Cascada)** | 50 | 97 | 0.2197 | 0.0726 | 0.1125 | 0.1129 | **0.51x** |
| **Adversa (Cascada)** | 150 | 297 | 0.4325 | 0.6124 | 0.3194 | 0.0052 | **0.74x** |
| **Adversa (Cascada)** | 300 | 597 | 0.8364 | 0.0095 | 0.6558 | 0.1182 | **0.78x** |
| **Adversa (Cascada)** | 600 | 1197 | 1.7686 | 1.9648 | 1.1946 | 0.0277 | **0.68x** |

---

## 9. Limitaciones y Conclusión Respaldada
* **Limitaciones:** Las mediciones en Python puro sobre Windows 11 presentan fluctuaciones de *jitter* del planificador del sistema operativo en escalas sub-milisegundo (reflejadas en el IQR puntual de $|V|=600$), mitigadas mediante calentamiento (*warm-up*) y el uso de mediana e IQR sobre 15 repeticiones. Asimismo, `dijkstra` está restringido por invariante matemático a pesos no negativos ($w(u,v) \ge 0$).
* **Conclusión Respaldada:** La auditoría determinista valida la corrección funcional y estructural de ambos algoritmos (`18/18` pruebas aprobadas y `6/6` mutantes detectados). Empíricamente, **Dijkstra** es superior en redes dispersas aleatorias (hasta **3.46x**) y mallas estructuradas (hasta **2.60x**), mientras que **Bellman-Ford** es indispensable cuando existen créditos de balanceo negativos o riesgo de ciclos de absorción negativa, manteniendo además un rendimiento competitivo (**0.51x–0.78x**) cuando la topología permite convergencia temprana en pocas pasadas.
