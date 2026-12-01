# Proyecto: Enrutamiento Óptimo y Agente de Auditoría Algorítmica (Bitácora 2)

Implementación, validación formal, evaluación experimental y **Agente de Auditoría Algorítmica** para los algoritmos de **Dijkstra** y **Bellman-Ford** aplicados al cálculo de rutas de mínima latencia en redes de telecomunicaciones.

---

## Estructura del Repositorio

```text
bitacora2_rutas_minimas_equipo3-main/
├── src/
│   ├── ejercico_rutas_minimas.py       # Algoritmos Dijkstra, Bellman-Ford, selector inteligente y visualización
│   └── agente_auditoria.py             # Validadores/certificados deterministas, banco de 6 mutantes y registro JSONL
├── tests/
│   ├── test_rutas_minimas.py           # Suite de 8 pruebas base (unitarias, Hypothesis y diferencial NetworkX)
│   └── test_auditoria_mutantes.py      # Suite de 10 pruebas de auditoría (certificados +/-, propiedades y mutantes)
├── experiments/
│   ├── benchmark_piloto.py             # Medición piloto inicial en redes sintéticas dispersas
│   ├── visualizar_redes_sinteticas.py  # Generador de vistas topológicas de las redes de prueba
│   ├── experimentos_auditoria.py       # Experimento reproducible multi-familia (15 repeticiones, mediana e IQR)
│   ├── resultados_auditoria.csv        # Datos crudos de tiempos medianos y dispersión (IQR) por familia y tamaño
│   ├── grafica_auditoria_familias.png  # Curvas comparativas por familia: Aleatoria, Estructurada (Malla) y Adversa
│   ├── grafica_piloto.png              # Curva comparativa del experimento piloto
│   ├── grafica_red_telecom.png         # Topología regional con ruta óptima calculada
│   ├── grafica_red_invalida.png        # Detección visual de ciclo de absorción negativa
│   ├── red_sintetica_V50.png           # Topología sintética (|V|=50, |E|=200)
│   ├── red_sintetica_V150.png          # Topología sintética (|V|=150, |E|=600)
│   ├── red_sintetica_V300.png          # Topología sintética (|V|=300, |E|=1200)
│   └── red_sintetica_V600.png          # Topología sintética (|V|=600, |E|=2400)
├── make_all.py                         # Orquestador de reproducibilidad en un solo comando desde clon limpio
├── BITACORA_AUDITORIA.md               # Registro formal de ciclos, mutantes, caso refutado de IA y juicio humano
├── auditoria_log.jsonl                 # Trazabilidad automática en formato JSON Lines de cada corrida de auditoría
├── requirements.txt                    # Dependencias del proyecto (networkx, matplotlib, pytest, hypothesis)
└── README.md                           # Documentación técnica y resultados experimentales
```

---

## Reproducibilidad en Un Solo Comando (`make_all.py`)

### 1. Instalar dependencias
```bash
python -m pip install -r requirements.txt
```

### 2. Ejecutar toda la auditoría, pruebas y experimentos de forma integral
Desde la raíz del repositorio, un único comando reproduce las **18 pruebas automatizadas**, ejecuta el **Agente de Auditoría con los 6 mutantes**, regenera la trazabilidad en **`auditoria_log.jsonl`** y corre el **experimento multi-familia** exportando CSV y gráficas:

```bash
python make_all.py
```

### 3. Comandos individuales (opcionales)
```bash
python src/ejercico_rutas_minimas.py              # Casos de uso regionales y gráficas de topología
python -m pytest -v                              # Suite completa de 18 pruebas (18/18 PASSED)
python src/agente_auditoria.py                   # Ejecución directa de certificados y matriz de 6 mutantes
python experiments/experimentos_auditoria.py     # Benchmark multi-familia (Aleatoria, Malla y Adversa)
```

---

## Módulo de Auditoría Algorítmica (`BITACORA_AUDITORIA.md`)

El **Agente de Auditoría Algorítmica** sigue la arquitectura *Generador → Ejecutor → Evaluador → Registro → Juicio Humano* sobre el núcleo profundo (**Bellman-Ford**) y el algoritmo de contraste (**Dijkstra**):

* **Suite de 18 Pruebas Automatizadas (`18/18 PASSED` en 4.97 s):**
  * **Validadores / Certificados Deterministas:** Pruebas positivas y 5 pruebas negativas que rechazan salidas alteradas (violación de cota de relajación, suma de pesos falsa, camino roto, origen $\neq 0$ y ciclo negativo falso).
  * **Pruebas Basadas en Propiedades (Hypothesis) y Diferenciales (NetworkX):** Contrastan Dijkstra y Bellman-Ford (incluyendo aristas con créditos negativos sin ciclos) frente a `networkx`.
* **Detección del Banco de 6 Mutantes (`6/6` Verdaderos Positivos - 100 %):**
  * `M1_BF_SUTIL_BUCLE_V_MENOS_2` *(Mutante sutil de frontera)*: Ejecuta $V-2$ pasadas en lugar de $V-1$.
  * `M2_BF_SIN_DETECCION_CICLO`: Omite la pasada $V$ de detección de ciclos negativos.
  * `M3_BF_RELAJACION_INVERSA`: Invierte el operador de relajación (`>` en lugar de `<`).
  * `M4_BF_SIN_PREDECESORES`: Omite la actualización del árbol de predecesores.
  * `M5_DIJKSTRA_SIN_GUARDA_NEGATIVA`: Elimina la validación `peso < 0` en Dijkstra.
  * `M6_DIJKSTRA_ORIGEN_ERRONEO`: Inicializa la distancia del nodo origen en `1.0`.
* **Documentación y Juicio Humano:** Todos los detalles de las iteraciones, la declaración de nivel de IA, el semáforo de uso y el caso documentado donde una hipótesis falsa del generador fue refutada por el evaluador se encuentran en [`BITACORA_AUDITORIA.md`](BITACORA_AUDITORIA.md).

---

## Resultados Experimentales Multi-Familia (15 Repeticiones)

### Ambiente de Ejecución
* **Sistema Operativo:** Windows 11 (`win32`)
* **Intérprete:** Python 3.15.1 | `pytest 9.2.0` | `hypothesis 6.170.24`
* **Procesador:** Intel64 Family 6 Model 140 Stepping 1, GenuineIntel (4 núcleos) | **RAM:** 15.8 GB

### Mediana y Dispersión (IQR) por Familia Topológica

| Familia | Vértices ($|V|$) | Aristas ($|E|$) | Dijkstra Med (ms) | Dijkstra IQR (ms) | Bellman-Ford Med (ms) | Bellman-Ford IQR (ms) | Ratio (BF / Dijk) |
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

> **Hallazgo Experimental:** En topologías **Aleatorias** y **Estructuradas (Malla)**, **Dijkstra** supera consistentemente a **Bellman-Ford** (hasta **3.46x** más rápido en $|V|=600$). En la familia **Adversa (Cascada)**, Bellman-Ford logra una ligera ventaja constante (**0.51x–0.78x**) debido a la ausencia de operaciones de reordenamiento en cola de prioridad (`heapq`) sobre cadenas lineales de relajación, aunque sigue acotado por $O(V \cdot E)$ cuando las aristas se ordenan en sentido inverso.

---

## Visualizaciones Generadas

### 1. Auditoría Experimental Multi-Familia (`Aleatoria`, `Malla` y `Adversa`)
![Auditoría Multi-Familia](experiments/grafica_auditoria_familias.png)

### 2. Enrutamiento Óptimo con Créditos de Balanceo (`Red Telecom`)
Bellman-Ford selecciona la ruta `Caracas -> Valencia -> Barquisimeto -> Maturin -> Maracaibo` con un costo total de **32.0 ms**, aprovechando el enlace de crédito negativo (`-10.0 ms`).

![Red Telecom](experiments/grafica_red_telecom.png)

### 3. Detección de Ciclo de Absorción Negativa (`Red Inválida`)
El sistema intercepta el bucle infinito entre `NodoB` y `NodoC` (`-4.0 ms` y `-2.0 ms`) lanzando `NegativeCycleError`.

![Red Inválida](experiments/grafica_red_invalida.png)

### 4. Escalabilidad en Redes Sintéticas y Benchmark Piloto
![Benchmark Piloto](experiments/grafica_piloto.png)

| Topología $|V|=50$ | Topología $|V|=150$ |
| :---: | :---: |
| ![V50](experiments/red_sintetica_V50.png) | ![V150](experiments/red_sintetica_V150.png) |

| Topología $|V|=300$ | Topología $|V|=600$ |
| :---: | :---: |
| ![V300](experiments/red_sintetica_V300.png) | ![V600](experiments/red_sintetica_V600.png) |
